"""
Archivo: apps/nucleo/servicios_bd.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Capa de servicio que conecta los modelos ORM (PostgreSQL/SQLite)
             con nuestras funciones puras, programación funcional y motor lógico.
"""

from apps.clientes.models import Cliente
from apps.entrenamientos.models import ProgresoCliente, RutinaEntrenamiento
from apps.membresias.models import Membresia, Pago, PlanMembresia
from apps.nucleo.reglas_negocio import verificar_acceso_gimnasio


def obtener_rol_usuario(usuario):
    """Devuelve el rol institucional del usuario autenticado."""
    if not usuario or not usuario.is_authenticated:
        return "INVITADO"
    perfil = getattr(usuario, "perfil", None)
    if perfil:
        return perfil.rol
    if usuario.is_superuser:
        return "ADMINISTRADOR"
    return "RECEPCIONISTA"


def usuario_tiene_rol(usuario, roles_permitidos):
    """Verifica si el rol del usuario pertenece al conjunto permitido."""
    return obtener_rol_usuario(usuario) in roles_permitidos


def sincronizar_estados_membresias():
    """
    Recalcula en base de datos el estado real ('Activa', 'Por Vencer', 'Vencida')
    de todas las membresías no canceladas según su fecha_fin respecto a hoy.
    """
    membresias = Membresia.objects.exclude(estado="Cancelada")
    for membresia in membresias:
        nuevo_estado = membresia.estado_calculado()
        if membresia.estado != nuevo_estado:
            membresia.estado = nuevo_estado
            membresia.save(update_fields=["estado"])


def construir_resumen_clientes(clientes_qs=None):
    """
    Convierte los registros reales de Cliente (y su última Membresia y Pagos)
    al formato de diccionario utilizado por las funciones funcionales y reglas.
    """
    if clientes_qs is None:
        clientes_qs = Cliente.objects.prefetch_related("membresias__plan", "pagos").all()

    resumen = []
    for cliente in clientes_qs:
        lista_membresias = list(cliente.membresias.all())
        membresia_actual = lista_membresias[0] if lista_membresias else None

        if membresia_actual:
            tipo_membresia = membresia_actual.plan.nombre_plan
            estado_membresia = membresia_actual.estado_calculado()
            dias_restantes = membresia_actual.dias_restantes()
        else:
            tipo_membresia = "Sin Plan"
            estado_membresia = "Vencida"
            dias_restantes = 0

        pagos_cliente = list(cliente.pagos.all())
        pago_al_dia = not any(p.estado_pago == "Pendiente" for p in pagos_cliente)

        item = {
            "id": cliente.id_cliente,
            "id_cliente": cliente.id_cliente,
            "dni": cliente.dni,
            "nombre": cliente.nombre,
            "apellidos": cliente.apellidos,
            "telefono": cliente.telefono,
            "correo": cliente.correo,
            "objetivo": cliente.objetivo,
            "fecha_registro": cliente.fecha_registro,
            "tipo_membresia": tipo_membresia,
            "estado_membresia": estado_membresia,
            "dias_restantes": dias_restantes,
            "pago_al_dia": pago_al_dia,
            "membresia_actual": membresia_actual,
        }
        item["evaluacion_acceso"] = verificar_acceso_gimnasio(item)
        resumen.append(item)

    return resumen


def construir_resumen_planes(planes_qs=None):
    """Convierte los objetos PlanMembresia de BD al formato esperado por map()."""
    if planes_qs is None:
        planes_qs = PlanMembresia.objects.all()

    planes = []
    for plan in planes_qs:
        planes.append({
            "id_plan": plan.id_plan,
            "codigo": plan.codigo,
            "nombre": plan.nombre_plan,
            "precio": float(plan.precio_mensual),
            "duracion_dias": plan.duracion_dias,
            "beneficios": plan.descripcion,
            "color_etiqueta": plan.color_etiqueta,
        })
    return planes


def construir_resumen_pagos(pagos_qs=None):
    """Convierte los registros reales de Pago a diccionarios para filter/reduce."""
    if pagos_qs is None:
        pagos_qs = Pago.objects.select_related("cliente", "membresia__plan").all()

    pagos = []
    for pago in pagos_qs:
        nombre_plan = (
            pago.membresia.plan.nombre_plan
            if pago.membresia and pago.membresia.plan
            else pago.concepto
        )
        pagos.append({
            "id_pago": pago.id_pago,
            "id_factura": str(pago.id_pago),
            "id_cliente": pago.cliente.id_cliente,
            "cliente": pago.cliente.obtener_nombre_completo(),
            "plan": nombre_plan,
            "concepto": pago.concepto,
            "monto": float(pago.monto),
            "fecha": pago.fecha_pago.strftime("%Y-%m-%d"),
            "estado": pago.estado_pago,
        })
    return pagos


def construir_resumen_progresos(progresos_qs=None):
    """Convierte ProgresoCliente de BD al formato usado por calcular_promedio_peso()."""
    if progresos_qs is None:
        progresos_qs = ProgresoCliente.objects.select_related("cliente").all()

    progresos = []
    for reg in progresos_qs:
        progresos.append({
            "id_progreso": reg.id_progreso,
            "id_cliente": reg.cliente.id_cliente,
            "cliente": reg.cliente.obtener_nombre_completo(),
            "fecha": reg.fecha.strftime("%Y-%m-%d"),
            "peso_levantado_kg": float(reg.peso_levantado_kg),
            "repeticiones": reg.repeticiones,
            "comentario": reg.comentario,
        })
    return progresos
