import os
from cryptography.fernet import Fernet
from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ImproperlyConfigured
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .validators import validar_rut_chileno, validar_telefono_cl


def _get_fernet():
    key = getattr(settings, "FERNET_KEY", None) or os.environ.get("FERNET_KEY")
    if not key:
        raise ImproperlyConfigured(
            "Falta definir la variable de entorno FERNET_KEY."
        )
    if isinstance(key, str):
        key = key.encode("utf-8")
    return Fernet(key)


class CampoCifrado(models.CharField):
    """Cifra con Fernet al escribir en la BD y descifra al leer con el ORM."""

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if value is None or value == "":
            return value
        if isinstance(value, str) and value.startswith("gAAAAA"):
            return value
        return _get_fernet().encrypt(str(value).encode("utf-8")).decode("utf-8")

    def from_db_value(self, value, expression, connection):
        if value is None or value == "":
            return value
        return _get_fernet().decrypt(value.encode("utf-8")).decode("utf-8")


# --- ESTADO SEGURO: Datos protegidos ---
class PerfilJugador(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    rut = CampoCifrado(
        max_length=255,
        validators=[validar_rut_chileno],
        help_text="Formato: 12.345.678-9",
    )
    telefono = CampoCifrado(
        max_length=255,
        validators=[validar_telefono_cl],
        help_text="Formato: +56912345678",
    )

    def __str__(self):
        return f"Perfil de {self.usuario.username}"


# --- CATÁLOGOS Y ENTIDADES DEL RPG ---
class Raza(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    bono_fuerza = models.IntegerField(default=0)
    bono_agilidad = models.IntegerField(default=0)
    bono_inteligencia = models.IntegerField(default=0)

    def __str__(self):
        return self.nombre


class Equipamiento(models.Model):
    TIPO_CHOICES = [('arma', 'Arma'), ('armadura', 'Armadura'), ('consumible', 'Consumible')]
    nombre = models.CharField(max_length=100, unique=True)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    puntos_ataque = models.IntegerField(default=0)
    puntos_defensa = models.IntegerField(default=0)

    def __str__(self):
        return self.nombre


class Personaje(models.Model):
    ESTADOS_PERMITIDOS = [('vivo', 'Vivo'), ('muerto', 'Muerto')]
    jugador = models.ForeignKey(User, on_delete=models.CASCADE)
    raza = models.ForeignKey(Raza, on_delete=models.RESTRICT, null=True)
    nombre = models.CharField(max_length=60, unique=True)
    nivel = models.IntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(100)])
    estado_vital = models.CharField(max_length=20, choices=ESTADOS_PERMITIDOS, default='vivo')

    def __str__(self):
        return self.nombre


class Inventario(models.Model):
    personaje = models.ForeignKey(Personaje, on_delete=models.CASCADE)
    equipamiento = models.ForeignKey(Equipamiento, on_delete=models.CASCADE)
    cantidad = models.IntegerField(default=1)


class AuditoriaLog(models.Model):
    fecha_hora = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(User, on_delete=models.DO_NOTHING, null=True)
    accion = models.CharField(max_length=100)
    recurso_afectado = models.CharField(max_length=100)