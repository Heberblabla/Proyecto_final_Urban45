"""
Archivo: apps/nucleo/management/commands/cargar_datos_iniciales.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Comando idempotente para poblar la base de datos con usuarios
             reales (contraseñas cifradas), planes, clientes, membresías,
             rutinas, progresos y pagos iniciales.
"""

from datetime import timedelta
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.clientes.models import Cliente, PerfilUsuario
from apps.entrenamientos.models import ProgresoCliente, RutinaEntrenamiento
from apps.membresias.models import Membresia, Pago, PlanMembresia


class Command(BaseCommand):
    help = "Carga de forma idempotente los datos iniciales del gimnasio Urban 45."

    @transaction.atomic
    def handle(self, *args, **options):
        hoy = timezone.localdate()

        # 1. Usuarios reales del sistema con contraseñas cifradas y rol en PerfilUsuario
        usuarios_semilla = [
            {
                "username": "admin",
                "email": "cesarviera@gmail.com",
                "first_name": "César",
                "last_name": "Viera",
                "password": "urban45admin",
                "rol": "ADMINISTRADOR",
                "is_staff": True,
                "is_superuser": True,
            },
            {
                "username": "entrenador",
                "email": "ClaudioTorres32@gmail.com",
                "first_name": "Claudio",
                "last_name": "Torres",
                "password": "urban45coach",
                "rol": "ENTRENADOR",
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "username": "recepcion",
                "email": "recepcion@urban45.com",
                "first_name": "Ana",
                "last_name": "Morales",
                "password": "urban45recep",
                "rol": "RECEPCIONISTA",
                "is_staff": False,
                "is_superuser": False,
            },
        ]

        for info in usuarios_semilla:
            usuario, creado = User.objects.get_or_create(
                username=info["username"],
                defaults={
                    "email": info["email"],
                    "first_name": info["first_name"],
                    "last_name": info["last_name"],
                    "is_staff": info["is_staff"],
                    "is_superuser": info["is_superuser"],
                },
            )
            if creado or not usuario.has_usable_password():
                usuario.set_password(info["password"])
                usuario.email = info["email"]
                usuario.first_name = info["first_name"]
                usuario.last_name = info["last_name"]
                usuario.is_staff = info["is_staff"]
                usuario.is_superuser = info["is_superuser"]
                usuario.save()

            PerfilUsuario.objects.update_or_create(
                usuario=usuario,
                defaults={"rol": info["rol"]},
            )

        # 2. Planes de membresía
        planes_semilla = [
            ("BASICO", "Básico", 90.00, 30, "Acceso al área de musculación y cardio en horario regular.", "secondary"),
            ("STANDARD", "Standard", 140.00, 30, "Musculación, zona de cardio y acceso a clases grupales.", "primary"),
            ("PREMIUM", "Premium", 200.00, 30, "Acceso total, área funcional, seguimiento de progreso y entrenador.", "warning"),
        ]
        planes_por_nombre = {}
        for codigo, nombre_plan, precio, dias, desc, color in planes_semilla:
            plan_obj, _ = PlanMembresia.objects.get_or_create(
                codigo=codigo,
                defaults={
                    "nombre_plan": nombre_plan,
                    "precio_mensual": precio,
                    "duracion_dias": dias,
                    "descripcion": desc,
                    "color_etiqueta": color,
                },
            )
            planes_por_nombre[nombre_plan] = plan_obj

        # 3. Clientes + Membresías con vigencias dinámicas respecto a hoy
        clientes_semilla = [
            # (nombre, apellidos, dni, telefono, correo, objetivo, plan, dias_inicio_atras, dias_restantes, estado_pago)
            ("David", "Lachira", "71234501", "987654321", "da.lachira@email.com", "Aumento de masa muscular", "Premium", 8, 22, "Pagado"),
            ("Odalis", "Domínguez", "71234502", "912345678", "odalis@email.com", "Resistencia y tonificación", "Básico", 15, 15, "Pagado"),
            ("Jorge", "Suárez", "71234503", "961234567", "jorge.suarez@email.com", "Fuerza máxima", "Premium", 26, 4, "Pagado"),
            ("Yarlequé", "Timaná", "71234504", "930123456", "yarleque@email.com", "Pérdida de peso", "Básico", 35, -5, "Pendiente"),
            ("María", "López", "71234505", "915678234", "maria.lopez@email.com", "Clases funcionales y cardio", "Standard", 12, 18, "Pagado"),
            ("Carlos", "Fernández", "71234506", "987123654", "carlos.fernandez@email.com", "Aumento de masa muscular", "Premium", 3, 27, "Pagado"),
            ("Lucía", "Martínez", "71234507", "951234789", "lucia.martinez@email.com", "Salud general", "Básico", 27, 3, None),
            ("Pedro", "García", "71234508", "921345678", "pedro.garcia@email.com", "Pérdida de peso", "Standard", 38, -8, "Pendiente"),
            ("Elena", "Torres", "71234509", "912345987", "elena.torres@email.com", "Fuerza y resistencia", "Premium", 5, 25, "Pagado"),
        ]

        clientes_por_dni = {}
        for nombre, apellidos, dni, tel, correo, objetivo, nombre_plan, dias_atras, dias_restantes, est_pago in clientes_semilla:
            cliente_obj, _ = Cliente.objects.get_or_create(
                dni=dni,
                defaults={
                    "nombre": nombre,
                    "apellidos": apellidos,
                    "telefono": tel,
                    "correo": correo,
                    "objetivo": objetivo,
                    "fecha_registro": hoy - timedelta(days=dias_atras + 5),
                },
            )
            clientes_por_dni[dni] = cliente_obj

            if not Membresia.objects.filter(cliente=cliente_obj).exists():
                plan_obj = planes_por_nombre[nombre_plan]
                membresia = Membresia.objects.create(
                    cliente=cliente_obj,
                    plan=plan_obj,
                    fecha_inicio=hoy - timedelta(days=dias_atras),
                    fecha_fin=hoy + timedelta(days=dias_restantes),
                    estado="Activa",
                )
                membresia.estado = membresia.estado_calculado()
                membresia.save(update_fields=["estado"])

                if est_pago and not Pago.objects.filter(cliente=cliente_obj).exists():
                    concepto = (
                        f"Membresía {nombre_plan}"
                        if est_pago == "Pagado"
                        else f"Renovación Plan {nombre_plan}"
                    )
                    Pago.objects.create(
                        cliente=cliente_obj,
                        membresia=membresia,
                        concepto=concepto,
                        monto=plan_obj.precio_mensual,
                        fecha_pago=hoy - timedelta(days=dias_atras if est_pago == "Pagado" else 1),
                        estado_pago=est_pago,
                    )

        # 4. Rutinas iniciales (4 registros representativos)
        rutinas_semilla = [
            ("71234501", "Programa de Fuerza e Hipertrofia", "masa_muscular", "buena", False, "4 a 5 días por semana", "Claudio Torres", "Base física sólida para trabajar cargas progresivas.", 8),
            ("71234502", "Circuito Funcional Quema Grasa (Urban 45)", "resistencia", "intermedia", False, "4 días por semana", "Elena Gómez", "Combina trabajo funcional y resistencia cardiovascular.", 15),
            ("71234506", "Programa de Fuerza e Hipertrofia", "masa_muscular", "buena", False, "4 a 5 días por semana", "Claudio Torres", "Sobrecarga progresiva enfocada en masa muscular.", 3),
            ("71234509", "Circuito Funcional Quema Grasa (Urban 45)", "resistencia", "buena", False, "4 días por semana", "Elena Gómez", "Sesiones metabólicas de alta intensidad controlada.", 5),
        ]
        for dni, nom_rutina, obj, cond, lesion, freq, coach, expl, dias_atras in rutinas_semilla:
            c_obj = clientes_por_dni[dni]
            if not RutinaEntrenamiento.objects.filter(cliente=c_obj).exists():
                RutinaEntrenamiento.objects.create(
                    cliente=c_obj,
                    nombre_rutina=nom_rutina,
                    objetivo_cliente=obj,
                    condicion_fisica=cond,
                    tiene_lesion=lesion,
                    frecuencia=freq,
                    entrenador_asignado=coach,
                    explicacion=expl,
                    fecha_asignacion=hoy - timedelta(days=dias_atras),
                )

        # 5. Progreso físico inicial (4 registros)
        progresos_semilla = [
            ("71234502", 10, 50.00, 12, "Buen progreso esta semana"),
            ("71234506", 8, 70.00, 10, "Mejorar técnica en press de banca"),
            ("71234509", 6, 30.00, 15, "Incrementar peso la próxima sesión"),
            ("71234501", 2, 80.00, 8, "Excelente control de carga en sentadilla"),
        ]
        for dni, dias_atras, peso, reps, comentario in progresos_semilla:
            c_obj = clientes_por_dni[dni]
            if not ProgresoCliente.objects.filter(cliente=c_obj).exists():
                ProgresoCliente.objects.create(
                    cliente=c_obj,
                    fecha=hoy - timedelta(days=dias_atras),
                    peso_levantado_kg=peso,
                    repeticiones=reps,
                    comentario=comentario,
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Datos iniciales de Urban 45 cargados: "
                f"{User.objects.count()} usuarios, {PlanMembresia.objects.count()} planes, "
                f"{Cliente.objects.count()} clientes, {Membresia.objects.count()} membresías, "
                f"{RutinaEntrenamiento.objects.count()} rutinas, {ProgresoCliente.objects.count()} progresos y "
                f"{Pago.objects.count()} pagos."
            )
        )
