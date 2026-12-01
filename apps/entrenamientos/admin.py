"""
Archivo: apps/entrenamientos/admin.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Registro de RutinaEntrenamiento y ProgresoCliente en el admin.
"""

from django.contrib import admin
from .models import ProgresoCliente, RutinaEntrenamiento


@admin.register(RutinaEntrenamiento)
class RutinaEntrenamientoAdmin(admin.ModelAdmin):
    list_display = (
        "id_rutina",
        "nombre_rutina",
        "cliente",
        "objetivo_cliente",
        "condicion_fisica",
        "tiene_lesion",
        "fecha_asignacion",
    )


@admin.register(ProgresoCliente)
class ProgresoClienteAdmin(admin.ModelAdmin):
    list_display = ("id_progreso", "cliente", "fecha", "peso_levantado_kg", "repeticiones")
