"""
Archivo: apps/membresias/models.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Modelos PlanMembresia, Membresia y Pago mapeados exactamente a
             las tablas PostgreSQL correspondientes.
"""

from django.db import models
from django.utils import timezone


class PlanMembresia(models.Model):
    """Representa un tipo de plan ofrecido por el gimnasio (Básico, Standard o Premium)."""

    id_plan = models.AutoField(primary_key=True)
    codigo = models.CharField(max_length=20, unique=True)
    nombre_plan = models.CharField(max_length=50, unique=True)
    precio_mensual = models.DecimalField(max_digits=8, decimal_places=2)
    duracion_dias = models.PositiveIntegerField(default=30)
    descripcion = models.TextField(blank=True)
    color_etiqueta = models.CharField(max_length=20, default="primary")

    class Meta:
        db_table = "plan_membresia"
        ordering = ["precio_mensual"]
        verbose_name = "Plan de Membresía"
        verbose_name_plural = "Planes de Membresía"

    def calcular_precio_con_descuento(self, porcentaje_descuento):
        """Calcula el precio mensual aplicando un porcentaje de descuento."""
        descuento = float(self.precio_mensual) * (porcentaje_descuento / 100)
        return round(float(self.precio_mensual) - descuento, 2)

    def __str__(self):
        return f"Plan {self.nombre_plan} (S/. {self.precio_mensual})"


class Membresia(models.Model):
    """Representa la suscripción contratada por un cliente en un plan específico."""

    ESTADOS = [
        ("Activa", "Activa"),
        ("Por Vencer", "Por Vencer"),
        ("Vencida", "Vencida"),
        ("Cancelada", "Cancelada"),
    ]

    id_membresia = models.AutoField(primary_key=True)
    cliente = models.ForeignKey(
        "clientes.Cliente",
        on_delete=models.CASCADE,
        related_name="membresias",
        db_column="id_cliente",
    )
    plan = models.ForeignKey(
        PlanMembresia,
        on_delete=models.PROTECT,
        related_name="membresias",
        db_column="id_plan",
    )
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default="Activa")

    class Meta:
        db_table = "membresia"
        ordering = ["-id_membresia"]
        verbose_name = "Membresía"
        verbose_name_plural = "Membresías"

    def dias_restantes(self):
        """Calcula los días vigentes desde hoy hasta fecha_fin (0 si vencida o cancelada)."""
        if self.estado == "Cancelada":
            return 0
        diferencia = (self.fecha_fin - timezone.localdate()).days
        return max(diferencia, 0)

    def estado_calculado(self):
        """Determina el estado operativo real según fechas y cancelación manual."""
        if self.estado == "Cancelada":
            return "Cancelada"
        diferencia = (self.fecha_fin - timezone.localdate()).days
        if diferencia <= 0:
            return "Vencida"
        if diferencia <= 5:
            return "Por Vencer"
        return "Activa"

    def esta_activa(self):
        """Devuelve True si la membresía permite el ingreso al gimnasio hoy."""
        return self.estado_calculado() in ("Activa", "Por Vencer")

    def __str__(self):
        return f"{self.cliente.obtener_nombre_completo()} - {self.plan.nombre_plan} ({self.estado_calculado()})"


class Pago(models.Model):
    """Representa un comprobante o recibo de pago emitido a un socio."""

    ESTADOS_PAGO = [
        ("Pagado", "Pagado"),
        ("Pendiente", "Pendiente"),
    ]

    id_pago = models.AutoField(primary_key=True)
    cliente = models.ForeignKey(
        "clientes.Cliente",
        on_delete=models.CASCADE,
        related_name="pagos",
        db_column="id_cliente",
    )
    membresia = models.ForeignKey(
        Membresia,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos",
        db_column="id_membresia",
    )
    concepto = models.CharField(max_length=120)
    monto = models.DecimalField(max_digits=8, decimal_places=2)
    fecha_pago = models.DateField(default=timezone.localdate)
    estado_pago = models.CharField(max_length=20, choices=ESTADOS_PAGO, default="Pagado")

    class Meta:
        db_table = "pago"
        ordering = ["-fecha_pago", "-id_pago"]
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"

    def __str__(self):
        return f"Recibo #{self.id_pago} - {self.cliente.obtener_nombre_completo()} (S/. {self.monto})"
