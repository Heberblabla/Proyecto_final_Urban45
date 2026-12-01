"""
Archivo: apps/membresias/tests.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Pruebas unitarias de programación funcional/recursiva y pruebas
             de integración para asignación, renovación, cancelación y pagos.
"""

from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.clientes.models import Cliente
from apps.membresias.models import Membresia, Pago, PlanMembresia
from apps.nucleo.funciones_funcionales import (
    aplicar_descuento_a_planes,
    calcular_descuento,
    calcular_pago_acumulado_recursivo,
    calcular_total_pagos,
    filtrar_pagos_por_estado,
)
from apps.nucleo.servicios_bd import construir_resumen_pagos


class MembresiasPagosTests(TestCase):
    """Verifica paradigmas funcionales/recursivos y operaciones BD en membresías/pagos."""

    def setUp(self):
        self.client = Client(HTTP_HOST="127.0.0.1")
        call_command("cargar_datos_iniciales", stdout=StringIO())
        self.client.post(
            reverse("login"),
            {"correo": "admin", "clave": "urban45admin"},
        )

    def test_funciones_funcionales_y_recursividad(self):
        self.assertEqual(calcular_descuento(200, 15), 170.0)
        planes_desc = aplicar_descuento_a_planes([{"nombre": "Premium", "precio": 200.0}], 10)
        self.assertEqual(planes_desc[0]["precio_con_descuento"], 180.0)

        pagos = construir_resumen_pagos()
        self.assertEqual(len(filtrar_pagos_por_estado(pagos, "Pagado")), 6)
        self.assertEqual(len(filtrar_pagos_por_estado(pagos, "Pendiente")), 2)
        self.assertEqual(calcular_total_pagos(pagos, "Pagado"), 1030.0)
        self.assertEqual(calcular_total_pagos(pagos, "Pendiente"), 230.0)
        self.assertEqual(calcular_total_pagos(pagos, "Todos"), 1260.0)

        self.assertEqual(calcular_pago_acumulado_recursivo(1, 200.0), 200.0)
        self.assertEqual(calcular_pago_acumulado_recursivo(3, 200.0), 590.0)

    def test_asignar_renovar_y_cancelar_membresia(self):
        socio = Cliente.objects.get(dni="71234504")
        plan_premium = PlanMembresia.objects.get(codigo="PREMIUM")

        # Simulador GET
        resp_get = self.client.get(reverse("gestion_membresias") + "?descuento=20&plan_simulado=Premium&meses=6")
        self.assertEqual(resp_get.status_code, 200)

        # Asignar nueva membresía de 3 meses -> monto recursivo 590.00
        self.client.post(
            reverse("asignar_membresia"),
            {
                "id_cliente": socio.id_cliente,
                "id_plan": plan_premium.id_plan,
                "meses": 3,
                "estado_pago": "Pagado",
            },
        )
        membresia_nueva = Membresia.objects.filter(cliente=socio).first()
        self.assertEqual(membresia_nueva.estado_calculado(), "Activa")
        pago_asociado = Pago.objects.filter(membresia=membresia_nueva).first()
        self.assertEqual(float(pago_asociado.monto), 590.0)

        # Renovar extiende fecha_fin
        fecha_fin_anterior = membresia_nueva.fecha_fin
        self.client.post(reverse("renovar_membresia", args=[membresia_nueva.id_membresia]))
        membresia_nueva.refresh_from_db()
        self.assertEqual(membresia_nueva.fecha_fin, fecha_fin_anterior + timedelta(days=30))

        # Cancelar marca estado Cancelada
        self.client.post(reverse("cancelar_membresia", args=[membresia_nueva.id_membresia]))
        membresia_nueva.refresh_from_db()
        self.assertEqual(membresia_nueva.estado, "Cancelada")

    def test_gestion_pagos_confirmacion_comprobante_y_csv(self):
        socio = Cliente.objects.get(dni="71234501")

        # Registrar nuevo pago Pendiente
        self.client.post(
            reverse("gestion_pagos"),
            {
                "accion": "registrar_pago",
                "id_cliente": socio.id_cliente,
                "concepto": "Sesión Personalizada Extra",
                "monto": "85.00",
                "fecha": timezone.localdate().strftime("%Y-%m-%d"),
                "estado_pago": "Pendiente",
            },
        )
        pago = Pago.objects.get(concepto="Sesión Personalizada Extra")
        self.assertEqual(pago.estado_pago, "Pendiente")

        # Confirmar pago -> pasa a Pagado
        self.client.post(reverse("confirmar_pago", args=[pago.id_pago]))
        pago.refresh_from_db()
        self.assertEqual(pago.estado_pago, "Pagado")

        # Reporte en pantalla, comprobante imprimible y descarga CSV
        resp_rep = self.client.post(reverse("gestion_pagos"), {"accion": "generar_reporte"})
        self.assertContains(resp_rep, "Resumen de Facturación")

        resp_comp = self.client.get(reverse("comprobante_pago", args=[pago.id_pago]))
        self.assertEqual(resp_comp.status_code, 200)
        self.assertContains(resp_comp, "Sesión Personalizada Extra")

        resp_csv = self.client.get(reverse("reporte_pagos_csv") + "?estado=Pagado")
        self.assertEqual(resp_csv.status_code, 200)
        self.assertIn("text/csv", resp_csv["Content-Type"])
        self.assertIn("Sesión Personalizada Extra", resp_csv.content.decode("utf-8-sig"))

        # Eliminar comprobante como administrador
        self.client.post(reverse("eliminar_pago", args=[pago.id_pago]))
        self.assertFalse(Pago.objects.filter(pk=pago.id_pago).exists())
