"""
Archivo: apps/membresias/urls.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Rutas URL del módulo de membresías, renovaciones, pagos y reportes.
"""

from django.urls import path
from . import views

urlpatterns = [
    path("membresias/", views.vista_gestion_membresias, name="gestion_membresias"),
    path("membresias/asignar/", views.vista_asignar_membresia, name="asignar_membresia"),
    path("membresias/<int:id_membresia>/renovar/", views.vista_renovar_membresia, name="renovar_membresia"),
    path("membresias/<int:id_membresia>/cancelar/", views.vista_cancelar_membresia, name="cancelar_membresia"),
    path("pagos/", views.vista_gestion_pagos, name="gestion_pagos"),
    path("pagos/<int:id_pago>/confirmar/", views.vista_confirmar_pago, name="confirmar_pago"),
    path("pagos/<int:id_pago>/eliminar/", views.vista_eliminar_pago, name="eliminar_pago"),
    path("pagos/<int:id_pago>/comprobante/", views.vista_comprobante_pago, name="comprobante_pago"),
    path("pagos/reporte-csv/", views.vista_reporte_pagos_csv, name="reporte_pagos_csv"),
]
