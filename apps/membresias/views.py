"""
Archivo: apps/membresias/views.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Vistas conectadas a BD para planes, asignación/renovación/cancelación
             de membresías, registro y confirmación de pagos, comprobantes y CSV.
"""

import csv
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.clientes.models import Cliente
from apps.membresias.models import Membresia, Pago, PlanMembresia
from apps.nucleo.funciones_funcionales import (
    aplicar_descuento_a_planes,
    calcular_pago_acumulado_recursivo,
    calcular_total_pagos,
    filtrar_pagos_por_estado,
)
from apps.nucleo.servicios_bd import (
    construir_resumen_pagos,
    construir_resumen_planes,
    sincronizar_estados_membresias,
    usuario_tiene_rol,
)


@login_required
def vista_gestion_membresias(request):
    """
    Catálogo real de planes, calculadora funcional de promociones con map(),
    simulador recursivo y tabla real de membresías activas/por vencer/vencidas.
    """
    sincronizar_estados_membresias()
    planes_base = construir_resumen_planes()

    try:
        porcentaje_descuento = int(request.GET.get("descuento", 0))
        if porcentaje_descuento not in (0, 10, 15, 20):
            porcentaje_descuento = 0
    except ValueError:
        porcentaje_descuento = 0

    planes_mostrados = aplicar_descuento_a_planes(planes_base, porcentaje_descuento)

    plan_simulado_nombre = request.GET.get("plan_simulado", "Premium")
    try:
        meses_simulados = int(request.GET.get("meses", 3))
        if meses_simulados < 1 or meses_simulados > 12:
            meses_simulados = 3
    except ValueError:
        meses_simulados = 3

    precio_base_elegido = 200.00
    for plan in planes_base:
        if plan["nombre"] == plan_simulado_nombre:
            precio_base_elegido = plan["precio"]
            break

    costo_recursivo_total = calcular_pago_acumulado_recursivo(meses_simulados, precio_base_elegido)
    costo_sin_beneficio = round(precio_base_elegido * meses_simulados, 2)
    ahorro_fidelidad = round(costo_sin_beneficio - costo_recursivo_total, 2)

    clientes_bd = Cliente.objects.all()
    planes_bd = PlanMembresia.objects.all()
    membresias_bd = Membresia.objects.select_related("cliente", "plan").all()

    contexto = {
        "pagina_activa": "membresias",
        "planes": planes_mostrados,
        "porcentaje_descuento": porcentaje_descuento,
        "plan_simulado_nombre": plan_simulado_nombre,
        "meses_simulados": meses_simulados,
        "precio_base_elegido": precio_base_elegido,
        "costo_recursivo_total": costo_recursivo_total,
        "costo_sin_beneficio": costo_sin_beneficio,
        "ahorro_fidelidad": ahorro_fidelidad,
        "clientes_bd": clientes_bd,
        "planes_bd": planes_bd,
        "membresias_bd": membresias_bd,
    }
    return render(request, "gestion_membresias.html", contexto)


@login_required
@require_POST
def vista_asignar_membresia(request):
    """Asigna una nueva membresía calculando el monto con la función recursiva."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "RECEPCIONISTA")):
        messages.error(request, "Solo Administrador o Recepcionista pueden asignar membresías.")
        return redirect("gestion_membresias")

    id_cliente = request.POST.get("id_cliente")
    id_plan = request.POST.get("id_plan")
    estado_pago = request.POST.get("estado_pago", "Pagado")
    if estado_pago not in ("Pagado", "Pendiente"):
        estado_pago = "Pagado"

    try:
        meses = int(request.POST.get("meses", 1))
        if meses < 1 or meses > 12:
            meses = 1
    except ValueError:
        meses = 1

    cliente = get_object_or_404(Cliente, pk=id_cliente)
    plan = get_object_or_404(PlanMembresia, pk=id_plan)

    hoy = timezone.localdate()
    monto_total = calcular_pago_acumulado_recursivo(meses, float(plan.precio_mensual))

    with transaction.atomic():
        membresia = Membresia.objects.create(
            cliente=cliente,
            plan=plan,
            fecha_inicio=hoy,
            fecha_fin=hoy + timedelta(days=plan.duracion_dias * meses),
            estado="Activa",
        )
        Pago.objects.create(
            cliente=cliente,
            membresia=membresia,
            concepto=f"Membresía {plan.nombre_plan} ({meses} mes/es)",
            monto=monto_total,
            fecha_pago=hoy,
            estado_pago=estado_pago,
        )

    messages.success(
        request,
        f"Plan {plan.nombre_plan} ({meses} mes/es) asignado a {cliente.obtener_nombre_completo()} por S/. {monto_total:.2f}.",
    )
    return redirect("gestion_membresias")


@login_required
@require_POST
def vista_renovar_membresia(request, id_membresia):
    """Renueva una membresía sumando la duración de su plan y emitiendo el pago."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "RECEPCIONISTA")):
        messages.error(request, "Solo Administrador o Recepcionista pueden renovar membresías.")
        return redirect("gestion_membresias")

    membresia = get_object_or_404(Membresia.objects.select_related("cliente", "plan"), pk=id_membresia)
    hoy = timezone.localdate()
    fecha_base = (
        membresia.fecha_fin
        if (membresia.estado != "Cancelada" and membresia.fecha_fin > hoy)
        else hoy
    )

    with transaction.atomic():
        if membresia.estado == "Cancelada":
            membresia.fecha_inicio = hoy
        membresia.fecha_fin = fecha_base + timedelta(days=membresia.plan.duracion_dias)
        membresia.estado = "Activa"
        membresia.estado = membresia.estado_calculado()
        membresia.save()

        Pago.objects.create(
            cliente=membresia.cliente,
            membresia=membresia,
            concepto=f"Renovación Plan {membresia.plan.nombre_plan}",
            monto=membresia.plan.precio_mensual,
            fecha_pago=hoy,
            estado_pago="Pagado",
        )

    messages.success(
        request,
        f"Membresía de {membresia.cliente.obtener_nombre_completo()} renovada hasta {membresia.fecha_fin}.",
    )
    origen = request.POST.get("origen", "")
    if origen == "panel":
        return redirect("panel_principal")
    if origen == "detalle":
        return redirect("detalle_cliente", id_cliente=membresia.cliente.id_cliente)
    return redirect("gestion_membresias")


@login_required
@require_POST
def vista_cancelar_membresia(request, id_membresia):
    """Marca manualmente una membresía como Cancelada en la base de datos."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "RECEPCIONISTA")):
        messages.error(request, "Solo Administrador o Recepcionista pueden cancelar membresías.")
        return redirect("gestion_membresias")

    membresia = get_object_or_404(Membresia.objects.select_related("cliente", "plan"), pk=id_membresia)
    membresia.estado = "Cancelada"
    membresia.save(update_fields=["estado"])
    messages.warning(
        request,
        f"La membresía {membresia.plan.nombre_plan} de {membresia.cliente.obtener_nombre_completo()} fue cancelada.",
    )
    return redirect("gestion_membresias")


@login_required
def vista_gestion_pagos(request):
    """
    Gestión real de Pagos y Facturación persistida en BD: registra cobros,
    filtra facturas con filter(), suma con reduce() y genera reportes en pantalla o CSV.
    """
    clientes_bd = Cliente.objects.all()
    planes_bd = PlanMembresia.objects.all()
    lista_pagos = construir_resumen_pagos()

    estado_filtro = request.GET.get("estado", "Todos")
    if estado_filtro not in ("Todos", "Pagado", "Pendiente"):
        estado_filtro = "Todos"
    pagos_filtrados = filtrar_pagos_por_estado(lista_pagos, estado_filtro)

    total_recaudado = calcular_total_pagos(lista_pagos, estado_filtro="Pagado")
    total_pendiente = calcular_total_pagos(lista_pagos, estado_filtro="Pendiente")
    total_general = calcular_total_pagos(lista_pagos, estado_filtro="Todos")

    errores_pago = []
    reporte_generado = None
    datos_pago = {
        "id_cliente": str(clientes_bd.first().id_cliente) if clientes_bd.exists() else "",
        "concepto": "Membresía Premium",
        "monto": "200.00",
        "fecha": timezone.localdate().strftime("%Y-%m-%d"),
        "estado_pago": "Pagado",
    }

    if request.method == "POST":
        accion = request.POST.get("accion", "")

        if accion == "registrar_pago":
            if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "RECEPCIONISTA")):
                messages.error(request, "Solo Administrador o Recepcionista pueden registrar pagos.")
                return redirect("gestion_pagos")

            datos_pago = {
                "id_cliente": request.POST.get("id_cliente", "").strip(),
                "concepto": request.POST.get("concepto", "").strip(),
                "monto": request.POST.get("monto", "").strip(),
                "fecha": request.POST.get("fecha", "").strip(),
                "estado_pago": request.POST.get("estado_pago", "Pagado"),
            }

            cliente_obj = Cliente.objects.filter(pk=datos_pago["id_cliente"]).first()
            if not cliente_obj:
                errores_pago.append("Debe seleccionar un cliente válido.")

            if not datos_pago["concepto"]:
                errores_pago.append("Debe indicar el concepto del pago.")

            monto_numero = 0.0
            try:
                monto_numero = float(datos_pago["monto"])
                if monto_numero <= 0:
                    errores_pago.append("El monto del pago debe ser mayor a S/. 0.00.")
            except ValueError:
                errores_pago.append("El monto ingresado debe ser numérico.")

            if not datos_pago["fecha"]:
                errores_pago.append("Debe indicar la fecha del comprobante.")

            if datos_pago["estado_pago"] not in ("Pagado", "Pendiente"):
                datos_pago["estado_pago"] = "Pagado"

            if not errores_pago:
                membresia_reciente = cliente_obj.membresias.first()
                pago_creado = Pago.objects.create(
                    cliente=cliente_obj,
                    membresia=membresia_reciente,
                    concepto=datos_pago["concepto"],
                    monto=round(monto_numero, 2),
                    fecha_pago=datos_pago["fecha"],
                    estado_pago=datos_pago["estado_pago"],
                )
                messages.success(
                    request,
                    f"Comprobante #{pago_creado.id_pago} registrado para {cliente_obj.obtener_nombre_completo()} por S/. {monto_numero:.2f}.",
                )
                return redirect("gestion_pagos")

        elif accion == "generar_reporte":
            reporte_generado = {
                "cantidad_facturas": len(pagos_filtrados),
                "filtro_aplicado": estado_filtro,
                "total_recaudado": total_recaudado,
                "total_pendiente": total_pendiente,
                "total_acumulado": calcular_total_pagos(pagos_filtrados, estado_filtro="Todos"),
            }

    contexto = {
        "pagina_activa": "pagos",
        "clientes_bd": clientes_bd,
        "planes_bd": planes_bd,
        "pagos_filtrados": pagos_filtrados,
        "estado_filtro": estado_filtro,
        "total_recaudado": total_recaudado,
        "total_pendiente": total_pendiente,
        "total_general": total_general,
        "datos_pago": datos_pago,
        "errores_pago": errores_pago,
        "reporte_generado": reporte_generado,
    }
    return render(request, "gestion_pagos.html", contexto)


@login_required
@require_POST
def vista_confirmar_pago(request, id_pago):
    """Marca un comprobante pendiente como Pagado en la base de datos."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "RECEPCIONISTA")):
        messages.error(request, "Solo Administrador o Recepcionista pueden confirmar pagos.")
        return redirect("gestion_pagos")

    pago = get_object_or_404(Pago.objects.select_related("cliente"), pk=id_pago)
    pago.estado_pago = "Pagado"
    pago.save(update_fields=["estado_pago"])
    messages.success(request, f"Comprobante #{pago.id_pago} de {pago.cliente.obtener_nombre_completo()} confirmado como Pagado.")
    return redirect("gestion_pagos")


@login_required
@require_POST
def vista_eliminar_pago(request, id_pago):
    """Elimina un registro de pago (solo Administrador)."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR",)):
        messages.error(request, "Acceso denegado: solo el Administrador puede eliminar comprobantes.")
        return redirect("gestion_pagos")

    pago = get_object_or_404(Pago, pk=id_pago)
    id_eliminado = pago.id_pago
    pago.delete()
    messages.success(request, f"Comprobante #{id_eliminado} eliminado correctamente.")
    return redirect("gestion_pagos")


@login_required
def vista_comprobante_pago(request, id_pago):
    """Muestra el detalle de un comprobante listo para imprimir."""
    pago_obj = get_object_or_404(
        Pago.objects.select_related("cliente", "membresia__plan"),
        pk=id_pago,
    )
    return render(
        request,
        "comprobante_pago.html",
        {
            "pagina_activa": "pagos",
            "pago_obj": pago_obj,
        },
    )


@login_required
def vista_reporte_pagos_csv(request):
    """Exporta los pagos filtrados a un archivo CSV compatible con Excel."""
    estado_filtro = request.GET.get("estado", "Todos")
    pagos = filtrar_pagos_por_estado(construir_resumen_pagos(), estado_filtro)

    respuesta = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    respuesta["Content-Disposition"] = 'attachment; filename="reporte_pagos_urban45.csv"'

    escritor = csv.writer(respuesta)
    escritor.writerow(["ID Factura", "Cliente", "Plan / Concepto", "Monto (S/.)", "Fecha", "Estado"])
    for pago in pagos:
        escritor.writerow([
            pago["id_factura"],
            pago["cliente"],
            pago["concepto"],
            f"{pago['monto']:.2f}",
            pago["fecha"],
            pago["estado"],
        ])
    return respuesta
