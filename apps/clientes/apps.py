"""
Archivo: apps/clientes/apps.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Configuración de la aplicación clientes.
"""

from django.apps import AppConfig


class ClientesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.clientes"
    verbose_name = "Gestión de Clientes y Panel"
