"""
Archivo: apps/nucleo/context_processors.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Procesador de contexto global para inyectar en todas las plantillas
             el rol del usuario autenticado y el motor de base de datos activo.
"""

from django.conf import settings
from apps.nucleo.servicios_bd import obtener_rol_usuario


def datos_globales_urban45(request):
    """Expone el rol del usuario actual y el motor BD hacia todas las plantillas."""
    motor_engine = settings.DATABASES["default"]["ENGINE"]
    etiqueta_bd = "PostgreSQL 18" if "postgresql" in motor_engine else "SQLite Local"
    return {
        "rol_usuario": obtener_rol_usuario(getattr(request, "user", None)),
        "motor_bd_activo": etiqueta_bd,
    }
