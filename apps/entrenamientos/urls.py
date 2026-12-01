"""
Archivo: apps/entrenamientos/urls.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Rutas URL del módulo de entrenamientos y seguimiento físico.
"""

from django.urls import path
from . import views

urlpatterns = [
    path("entrenamientos/", views.vista_rutinas_entrenamiento, name="rutinas_entrenamiento"),
    path("entrenamientos/rutina/<int:id_rutina>/eliminar/", views.vista_eliminar_rutina, name="eliminar_rutina"),
    path("entrenamientos/progreso/registrar/", views.vista_registrar_progreso, name="registrar_progreso"),
    path("entrenamientos/progreso/<int:id_progreso>/eliminar/", views.vista_eliminar_progreso, name="eliminar_progreso"),
]
