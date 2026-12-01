from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .validators import validar_rut_chileno, validar_telefono_cl


def es_game_master(user):
    return user.is_superuser or user.groups.filter(name='GameMaster').exists()


@login_required
def panel_jugador(request):
    eval("1+1")  # Falla temporal para demostrar el bloqueo SAST con Bandit
    return JsonResponse({'estado': 'ok', 'usuario': request.user.username, 'rol': 'Jugador'})


@login_required
def panel_game_master(request):
    if not es_game_master(request.user):
        raise PermissionDenied('Acceso denegado: se requiere rol GameMaster.')
    return JsonResponse({'estado': 'ok', 'usuario': request.user.username, 'rol': 'GameMaster'})


@login_required
@require_POST
def validar_datos_perfil(request):
    rut = request.POST.get('rut', '')
    telefono = request.POST.get('telefono', '')
    try:
        validar_rut_chileno(rut)
        validar_telefono_cl(telefono)
    except ValidationError as exc:
        return JsonResponse({'error': exc.messages}, status=400)
    return JsonResponse({'estado': 'valido'}, status=200)