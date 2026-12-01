"""
Archivo: apps/clientes/tests.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Pruebas automatizadas para el comando de semilla idempotente,
             autenticación real, control de roles y CRUD de clientes.
"""

from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from apps.clientes.models import Cliente
from apps.entrenamientos.models import ProgresoCliente, RutinaEntrenamiento
from apps.membresias.models import Membresia, Pago, PlanMembresia


class ClientesAuthCrudTests(TestCase):
    """Verifica carga inicial, login/logout, permisos por rol y CRUD de clientes."""

    def setUp(self):
        self.client = Client(HTTP_HOST="127.0.0.1")
        call_command("cargar_datos_iniciales", stdout=StringIO())

    def test_cargar_datos_iniciales_es_idempotente(self):
        call_command("cargar_datos_iniciales", stdout=StringIO())
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(PlanMembresia.objects.count(), 3)
        self.assertEqual(Cliente.objects.count(), 9)
        self.assertEqual(Membresia.objects.count(), 9)
        self.assertEqual(RutinaEntrenamiento.objects.count(), 4)
        self.assertEqual(ProgresoCliente.objects.count(), 4)
        self.assertEqual(Pago.objects.count(), 8)

    def test_proteccion_login_required_y_autenticacion_real(self):
        # Sin sesión debe redirigir al login
        resp_anon = self.client.get(reverse("panel_principal"))
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn(reverse("login"), resp_anon["Location"])

        # Clave incorrecta muestra error
        resp_mal = self.client.post(
            reverse("login"),
            {"correo": "cesarviera@gmail.com", "clave": "incorrecta"},
        )
        self.assertEqual(resp_mal.status_code, 200)
        self.assertContains(resp_mal, "incorrectos")

        # Acceso real usando correo y contraseña
        resp_ok = self.client.post(
            reverse("login"),
            {"correo": "cesarviera@gmail.com", "clave": "urban45admin"},
            follow=True,
        )
        self.assertEqual(resp_ok.status_code, 200)
        self.assertContains(resp_ok, "César Viera")
        self.assertContains(resp_ok, "ADMINISTRADOR")

        # Logout por POST cierra sesión
        resp_out = self.client.post(reverse("logout"), follow=True)
        self.assertEqual(resp_out.status_code, 200)
        self.assertContains(resp_out, "cerrado sesión")

    def test_crud_completo_cliente_y_reglas_rol(self):
        # Entrar como Recepcionista
        self.client.post(
            reverse("login"),
            {"correo": "recepcion@urban45.com", "clave": "urban45recep"},
        )

        # Panel y listado con filtros
        self.assertEqual(self.client.get(reverse("panel_principal")).status_code, 200)
        resp_filtro = self.client.get(reverse("lista_clientes") + "?buscar=David&plan=Premium")
        self.assertEqual(resp_filtro.status_code, 200)
        self.assertContains(resp_filtro, "Lachira")

        # Intentar registrar DNI duplicado falla validación
        resp_dup = self.client.post(
            reverse("registrar_cliente"),
            {
                "nombre": "Valeria",
                "apellidos": "Rojas",
                "dni": "71234501",
                "telefono": "999888777",
                "correo": "valeria.rojas@email.com",
                "tipo_membresia": "Standard",
                "objetivo": "Salud general",
            },
        )
        self.assertEqual(resp_dup.status_code, 200)
        self.assertContains(resp_dup, "Ya existe un cliente registrado con el DNI 71234501")

        # Registrar nuevo cliente válido crea Cliente + Membresia + Pago
        resp_reg = self.client.post(
            reverse("registrar_cliente"),
            {
                "nombre": "Valeria",
                "apellidos": "Rojas",
                "dni": "78889999",
                "telefono": "999888777",
                "correo": "valeria.rojas@email.com",
                "tipo_membresia": "Standard",
                "objetivo": "Salud general",
            },
            follow=True,
        )
        self.assertEqual(resp_reg.status_code, 200)
        self.assertEqual(Cliente.objects.count(), 10)
        self.assertEqual(Membresia.objects.count(), 10)
        self.assertEqual(Pago.objects.count(), 9)

        socio = Cliente.objects.get(dni="78889999")

        # Ver ficha y editar datos
        self.assertEqual(self.client.get(reverse("detalle_cliente", args=[socio.id_cliente])).status_code, 200)
        resp_edit = self.client.post(
            reverse("editar_cliente", args=[socio.id_cliente]),
            {
                "nombre": "Valeria Lucia",
                "apellidos": "Rojas Paredes",
                "dni": "78889999",
                "telefono": "988777666",
                "correo": "valeria.rojas@email.com",
                "objetivo": "Fuerza y resistencia",
            },
            follow=True,
        )
        self.assertEqual(resp_edit.status_code, 200)
        socio.refresh_from_db()
        self.assertEqual(socio.nombre, "Valeria Lucia")

        # Recepcionista NO puede eliminar clientes
        self.client.post(reverse("eliminar_cliente", args=[socio.id_cliente]))
        self.assertTrue(Cliente.objects.filter(pk=socio.id_cliente).exists())

        # Administrador SÍ puede eliminar clientes
        self.client.post(reverse("logout"))
        self.client.post(
            reverse("login"),
            {"correo": "admin", "clave": "urban45admin"},
        )
        self.client.post(reverse("eliminar_cliente", args=[socio.id_cliente]))
        self.assertFalse(Cliente.objects.filter(pk=socio.id_cliente).exists())
