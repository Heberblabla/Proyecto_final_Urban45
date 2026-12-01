"""
Archivo: apps/entrenamientos/tests.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Pruebas para el motor de reglas lógicas de rutinas, control de
             permisos de entrenador y registro/eliminación de progreso físico.
"""

from io import StringIO

from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.clientes.models import Cliente
from apps.entrenamientos.models import ProgresoCliente, RutinaEntrenamiento
from apps.nucleo.reglas_negocio import evaluar_rutina_recomendada, verificar_acceso_gimnasio


class EntrenamientosReglasTests(TestCase):
    """Verifica las reglas lógicas de negocio y la persistencia de rutinas/progreso."""

    def setUp(self):
        self.client = Client(HTTP_HOST="127.0.0.1")
        call_command("cargar_datos_iniciales", stdout=StringIO())

    def test_reglas_logicas_rutinas_y_acceso(self):
        # Si hay lesión se prioriza movilidad articular sobre masa muscular
        rec_lesion = evaluar_rutina_recomendada("masa_muscular", "buena", "si")
        self.assertIn("Movilidad", rec_lesion["rutina"])

        rec_hipertrofia = evaluar_rutina_recomendada("masa_muscular", "buena", "no")
        self.assertIn("Hipertrofia", rec_hipertrofia["rutina"])

        rec_cardio = evaluar_rutina_recomendada("perdida_peso", "intermedia", "no")
        self.assertIn("Funcional", rec_cardio["rutina"])

        acceso_cancelada = verificar_acceso_gimnasio({
            "estado_membresia": "Cancelada",
            "dias_restantes": 0,
            "pago_al_dia": True,
        })
        self.assertFalse(acceso_cancelada["permitido"])
        self.assertEqual(acceso_cancelada["mensaje"], "Membresía cancelada")

    def test_guardar_y_eliminar_rutina_y_progreso_como_entrenador(self):
        self.client.post(
            reverse("login"),
            {"correo": "ClaudioTorres32@gmail.com", "clave": "urban45coach"},
        )
        socio = Cliente.objects.get(dni="71234505")

        # Recomendar y guardar rutina
        resp_rutina = self.client.post(
            reverse("rutinas_entrenamiento"),
            {
                "id_cliente": socio.id_cliente,
                "objetivo": "masa_muscular",
                "condicion_fisica": "inicial",
                "tiene_lesion": "no",
            },
        )
        self.assertEqual(resp_rutina.status_code, 200)
        rutina_nueva = RutinaEntrenamiento.objects.filter(cliente=socio).first()
        self.assertIsNotNone(rutina_nueva)
        self.assertIn("Acondicionamiento Inicial", rutina_nueva.nombre_rutina)

        # Registrar progreso válido
        self.client.post(
            reverse("registrar_progreso"),
            {
                "id_cliente": socio.id_cliente,
                "fecha": timezone.localdate().strftime("%Y-%m-%d"),
                "peso_levantado_kg": "65.5",
                "repeticiones": "12",
                "comentario": "Prueba automatizada de progreso",
            },
            follow=True,
        )
        progreso = ProgresoCliente.objects.filter(cliente=socio).first()
        self.assertIsNotNone(progreso)
        self.assertEqual(float(progreso.peso_levantado_kg), 65.5)

        # Eliminar progreso y rutina
        self.client.post(reverse("eliminar_progreso", args=[progreso.id_progreso]))
        self.assertFalse(ProgresoCliente.objects.filter(pk=progreso.id_progreso).exists())

        self.client.post(reverse("eliminar_rutina", args=[rutina_nueva.id_rutina]))
        self.assertFalse(RutinaEntrenamiento.objects.filter(pk=rutina_nueva.id_rutina).exists())
