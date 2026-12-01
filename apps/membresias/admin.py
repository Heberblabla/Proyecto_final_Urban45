"""
Archivo: apps/membresias/admin.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Registro de modelos del módulo de membresías y pagos.
"""

from django.contrib import admin
from .models import Membresia, Pago, PlanMembresia


@admin.register(PlanMembresia)
class PlanMembresiaAdmin(admin.ModelAdmin):
    list_display = ("id_plan", "codigo", "nombre_plan", "precio_mensual", "duracion_dias", "color_etiqueta")


@admin.register(Membresia)
class MembresiaAdmin(admin.ModelAdmin):
    list_display = ("id_membresia", "cliente", "plan", "fecha_inicio", "fecha_fin", "estado")
    list_filter = ("estado", "plan")


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ("id_pago", "cliente", "concepto", "monto", "fecha_pago", "estado_pago")
    list_filter = ("estado_pago",)
