"""
Archivo: apps/entrenamientos/models.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Modelos RutinaEntrenamiento y ProgresoCliente mapeados a PostgreSQL
             para asignar pautas personalizadas y registrar cargas físicas.
"""

from django.db import models
from django.utils import timezone


class RutinaEntrenamiento(models.Model):
    """Representa una rutina de ejercicios asignada a un cliente según reglas."""

    id_rutina = models.AutoField(primary_key=True)
    cliente = models.ForeignKey(
        "clientes.Cliente",
        on_delete=models.CASCADE,
        related_name="rutinas",
        db_column="id_cliente",
    )
    nombre_rutina = models.CharField(max_length=100)
    objetivo_cliente = models.CharField(max_length=80)
    condicion_fisica = models.CharField(max_length=50)
    tiene_lesion = models.BooleanField(default=False)
    frecuencia = models.CharField(max_length=60, default="3 días por semana")
    entrenador_asignado = models.CharField(max_length=80, default="Claudio Torres")
    explicacion = models.TextField(blank=True)
    fecha_asignacion = models.DateField(default=timezone.localdate)

    class Meta:
        db_table = "rutina_entrenamiento"
        ordering = ["-fecha_asignacion", "-id_rutina"]
        verbose_name = "Rutina de Entrenamiento"
        verbose_name_plural = "Rutinas de Entrenamiento"

    def __str__(self):
        return f"{self.nombre_rutina} -> {self.cliente.obtener_nombre_completo()}"


class ProgresoCliente(models.Model):
    """Registra una sesión de avance físico (peso levantado y repeticiones)."""

    id_progreso = models.AutoField(primary_key=True)
    cliente = models.ForeignKey(
        "clientes.Cliente",
        on_delete=models.CASCADE,
        related_name="progresos",
        db_column="id_cliente",
    )
    fecha = models.DateField(default=timezone.localdate)
    peso_levantado_kg = models.DecimalField(max_digits=6, decimal_places=2)
    repeticiones = models.PositiveIntegerField()
    comentario = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = "progreso_cliente"
        ordering = ["-fecha", "-id_progreso"]
        verbose_name = "Progreso de Cliente"
        verbose_name_plural = "Progresos de Clientes"

    def __str__(self):
        return f"{self.cliente.obtener_nombre_completo()} ({self.fecha}: {self.peso_levantado_kg} kg)"
