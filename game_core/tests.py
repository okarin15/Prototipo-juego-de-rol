from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.contrib.auth.models import Group, User
from django.db import connection
from django.test import Client, TestCase
from django.urls import reverse

from .models import PerfilJugador


class CabecerasSeguridadTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_csp_no_permite_scripts_en_linea(self):
        resp = self.client.get('/admin/login/')
        csp = resp.headers.get('Content-Security-Policy', '')
        self.assertIn("default-src 'self'", csp)
        self.assertNotIn('unsafe-inline', csp)

    def test_login_incluye_cabeceras(self):
        resp = self.client.get('/admin/login/')
        self.assertEqual(resp.headers.get('X-Frame-Options'), 'DENY')
        self.assertEqual(resp.headers.get('X-Content-Type-Options'), 'nosniff')

    def test_pagina_404_incluye_csp(self):
        resp = self.client.get('/ruta-que-no-existe/')
        self.assertEqual(resp.status_code, 404)
        self.assertIn('Content-Security-Policy', resp.headers)


class CifradoPerfilTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='okarin', password='PasswordSegura123!')
        self.perfil = PerfilJugador.objects.create(
            usuario=self.user,
            rut='19.876.543-2',
            telefono='+56912345678',
        )

    def _leer_fila_cruda(self):
        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT rut, telefono FROM game_core_perfiljugador WHERE id = %s',
                [self.perfil.id],
            )
            return cursor.fetchone()

    def test_datos_innecesarios_eliminados(self):
        campos = {f.name for f in PerfilJugador._meta.get_fields()}
        self.assertNotIn('direccion', campos)
        self.assertNotIn('fecha_nacimiento', campos)

    def test_la_bd_no_guarda_texto_plano(self):
        rut_bd, tel_bd = self._leer_fila_cruda()
        self.assertNotEqual(rut_bd, '19.876.543-2')
        self.assertNotEqual(tel_bd, '+56912345678')
        self.assertTrue(rut_bd.startswith('gAAAAA'))
        self.assertTrue(tel_bd.startswith('gAAAAA'))

    def test_el_orm_entrega_el_dato_descifrado(self):
        recuperado = PerfilJugador.objects.get(pk=self.perfil.pk)
        self.assertEqual(recuperado.rut, '19.876.543-2')
        self.assertEqual(recuperado.telefono, '+56912345678')

    def test_la_clave_configurada_descifra_el_dato(self):
        rut_bd, _ = self._leer_fila_cruda()
        fernet = Fernet(settings.FERNET_KEY.encode('utf-8'))
        self.assertEqual(fernet.decrypt(rut_bd.encode('utf-8')).decode('utf-8'), '19.876.543-2')

    def test_otra_clave_no_puede_descifrar(self):
        rut_bd, _ = self._leer_fila_cruda()
        otra_clave = Fernet(Fernet.generate_key())
        with self.assertRaises(InvalidToken):
            otra_clave.decrypt(rut_bd.encode('utf-8'))


class ControlesSeguridadES4Tests(TestCase):
    def setUp(self):
        self.client = Client()
        self.gm_group, _ = Group.objects.get_or_create(name='GameMaster')

        self.jugador = User.objects.create_user(
            username='jugador_test', password='PasswordSegura123!'
        )
        self.gm = User.objects.create_user(
            username='gm_test', password='PasswordSegura456!'
        )
        self.gm.groups.add(self.gm_group)

    def test_acceso_invalido_bloqueado(self):
        resp = self.client.get(reverse('panel_jugador'))
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(self.client.login(username='jugador_test', password='Incorrecta'))

    def test_acceso_valido_permitido(self):
        self.client.force_login(self.jugador)
        resp = self.client.get(reverse('panel_jugador'))
        self.assertEqual(resp.status_code, 200)

    def test_restriccion_por_rol_game_master(self):
        self.client.force_login(self.jugador)
        self.assertEqual(self.client.get(reverse('panel_gm')).status_code, 403)

        self.client.force_login(self.gm)
        self.assertEqual(self.client.get(reverse('panel_gm')).status_code, 200)

    def test_rechazo_entradas_maliciosas(self):
        self.client.force_login(self.jugador)
        payloads_invalidos = [
            {'rut': '<script>alert(1)</script>', 'telefono': '+56912345678'},
            {'rut': "19.876.543-2' OR '1'='1", 'telefono': '+56912345678'},
            {'rut': '19.876.543-2', 'telefono': 'no-es-telefono'},
        ]
        for data in payloads_invalidos:
            resp = self.client.post(reverse('validar_perfil'), data)
            self.assertEqual(resp.status_code, 400)

        resp_ok = self.client.post(
            reverse('validar_perfil'),
            {'rut': '19.876.543-2', 'telefono': '+56912345678'},
        )
        self.assertEqual(resp_ok.status_code, 200)

    def test_credenciales_almacenadas_con_hash(self):
        self.jugador.refresh_from_db()
        self.assertNotEqual(self.jugador.password, 'PasswordSegura123!')
        self.assertTrue(self.jugador.password.startswith('pbkdf2_sha256$'))