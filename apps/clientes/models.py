"""
Archivo: apps/clientes/models.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Modelos PerfilUsuario (control de roles conectado a auth_user) y
             Cliente (Programación Orientada a Objetos) mapeados a PostgreSQL.
"""

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class PerfilUsuario(models.Model):
    """Extiende el usuario estándar de Django para asignar un rol en Urban 45."""

    ROLES = [
        ("ADMINISTRADOR", "Administrador"),
        ("RECEPCIONISTA", "Recepcionista"),
        ("ENTRENADOR", "Entrenador"),
    ]

    id_perfil = models.AutoField(primary_key=True)
    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="perfil",
        db_column="id_usuario",
    )
    rol = models.CharField(max_length=20, choices=ROLES, default="RECEPCIONISTA")

    class Meta:
        db_table = "perfil_usuario"
        verbose_name = "Perfil de Usuario"
        verbose_name_plural = "Perfiles de Usuario"

    def __str__(self):
        nombre = self.usuario.get_full_name() or self.usuario.username
        return f"{nombre} ({self.rol})"


class Cliente(models.Model):
    """Representa a un cliente o socio registrado en el gimnasio Urban 45."""

    id_cliente = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=80)
    apellidos = models.CharField(max_length=100)
    dni = models.CharField(max_length=8, unique=True)
    telefono = models.CharField(max_length=15)
    correo = models.EmailField(max_length=120, unique=True)
    objetivo = models.CharField(max_length=120, default="Aumento de masa muscular")
    fecha_registro = models.DateField(default=timezone.localdate)

    class Meta:
        db_table = "cliente"
        ordering = ["id_cliente"]
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def obtener_nombre_completo(self):
        """Devuelve el nombre y apellidos completos del socio."""
        return f"{self.nombre} {self.apellidos}".strip()

    def __str__(self):
        return f"{self.obtener_nombre_completo()} (DNI: {self.dni})"
