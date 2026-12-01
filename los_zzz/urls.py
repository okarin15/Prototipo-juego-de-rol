from django.contrib import admin
from django.shortcuts import redirect
from django.urls import path

from game_core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', lambda request: redirect('admin/')),
    path('panel/jugador/', views.panel_jugador, name='panel_jugador'),
    path('panel/gm/', views.panel_game_master, name='panel_gm'),
    path('perfil/validar/', views.validar_datos_perfil, name='validar_perfil'),
]