"""
Archivo: apps/clientes/admin.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Registro de Cliente y PerfilUsuario en el administrador de Django.
"""

from django.contrib import admin
from .models import Cliente, PerfilUsuario


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("id_perfil", "usuario", "rol")
    list_filter = ("rol",)
    search_fields = ("usuario__username", "usuario__email", "usuario__first_name")


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("id_cliente", "dni", "nombre", "apellidos", "telefono", "correo", "objetivo", "fecha_registro")
    search_fields = ("dni", "nombre", "apellidos", "correo")
