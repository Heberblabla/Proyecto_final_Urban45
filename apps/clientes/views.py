"""
Archivo: apps/clientes/views.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Vistas reales de autenticación (Django Auth), panel principal KPI,
             listado con filtros funcionales y CRUD completo de clientes en BD.
"""

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.clientes.models import Cliente
from apps.membresias.models import Membresia, Pago, PlanMembresia
from apps.nucleo.funciones_funcionales import (
    buscar_clientes,
    calcular_promedio_peso,
    calcular_total_pagos,
    filtrar_clientes_por_estado,
    filtrar_clientes_por_plan,
)
from apps.nucleo.reglas_negocio import validar_datos_cliente
from apps.nucleo.servicios_bd import (
    construir_resumen_clientes,
    construir_resumen_pagos,
    construir_resumen_planes,
    construir_resumen_progresos,
    sincronizar_estados_membresias,
    usuario_tiene_rol,
)


def vista_login(request):
    """
    Autenticación real contra auth_user (soporta nombre de usuario o correo).
    """
    if request.user.is_authenticated:
        return redirect("panel_principal")

    mensaje_error = None
    identificador_previo = ""

    if request.method == "POST":
        identificador = request.POST.get("correo", "").strip()
        clave = request.POST.get("clave", "")
        identificador_previo = identificador

        nombre_usuario = identificador
        if "@" in identificador:
            usuario_por_correo = User.objects.filter(email__iexact=identificador).first()
            if usuario_por_correo:
                nombre_usuario = usuario_por_correo.username

        usuario = authenticate(request, username=nombre_usuario, password=clave)
        if usuario is not None:
            login(request, usuario)
            messages.success(
                request,
                f"Bienvenido(a), {usuario.get_full_name() or usuario.username}.",
            )
            destino_next = request.POST.get("next") or request.GET.get("next")
            if destino_next and url_has_allowed_host_and_scheme(
                destino_next,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(destino_next)
            return redirect("panel_principal")

        mensaje_error = "Usuario/correo o contraseña incorrectos. Intenta nuevamente."

    return render(
        request,
        "login.html",
        {
            "mensaje_error": mensaje_error,
            "identificador_previo": identificador_previo,
            "next": request.GET.get("next", ""),
        },
    )


@require_POST
def vista_logout(request):
    """Cierra la sesión activa de forma segura mediante petición POST."""
    logout(request)
    messages.info(request, "Has cerrado sesión correctamente.")
    return redirect("login")


@login_required
def vista_panel_principal(request):
    """
    Panel Principal conectado a la base de datos: sincroniza vigencias y
    calcula indicadores reales con filter(), map() y reduce().
    """
    sincronizar_estados_membresias()

    lista_clientes = construir_resumen_clientes()
    lista_pagos = construir_resumen_pagos()
    lista_progresos = construir_resumen_progresos()

    clientes_activos = filtrar_clientes_por_estado(lista_clientes, "Activa")
    clientes_por_vencer = filtrar_clientes_por_estado(lista_clientes, "Por Vencer")
    clientes_vencidos = filtrar_clientes_por_estado(lista_clientes, "Vencida")

    ingresos_recaudados = calcular_total_pagos(lista_pagos, estado_filtro="Pagado")
    pagos_pendientes = calcular_total_pagos(lista_pagos, estado_filtro="Pendiente")
    promedio_peso_kg = calcular_promedio_peso(lista_progresos)

    clientes_por_renovar = clientes_por_vencer + clientes_vencidos

    contexto = {
        "pagina_activa": "panel",
        "total_clientes": len(lista_clientes),
        "cantidad_activos": len(clientes_activos),
        "cantidad_por_vencer": len(clientes_por_vencer),
        "cantidad_vencidos": len(clientes_vencidos),
        "ingresos_recaudados": ingresos_recaudados,
        "pagos_pendientes": pagos_pendientes,
        "promedio_peso_kg": promedio_peso_kg,
        "ultimos_pagos": lista_pagos[:5],
        "clientes_por_renovar": clientes_por_renovar[:6],
    }
    return render(request, "panel_principal.html", contexto)


@login_required
def vista_lista_clientes(request):
    """
    Listado real de socios en BD con buscador y filtros funcionales, más
    evaluación lógica diaria de acceso permitido/denegado.
    """
    sincronizar_estados_membresias()
    lista_clientes = construir_resumen_clientes()

    texto_busqueda = request.GET.get("buscar", "").strip()
    plan_filtro = request.GET.get("plan", "Todos")
    estado_filtro = request.GET.get("estado", "Todos")

    clientes_filtrados = buscar_clientes(lista_clientes, texto_busqueda)
    clientes_filtrados = filtrar_clientes_por_plan(clientes_filtrados, plan_filtro)
    clientes_filtrados = filtrar_clientes_por_estado(clientes_filtrados, estado_filtro)

    contexto = {
        "pagina_activa": "clientes",
        "lista_clientes": clientes_filtrados,
        "total_encontrados": len(clientes_filtrados),
        "texto_busqueda": texto_busqueda,
        "plan_filtro": plan_filtro,
        "estado_filtro": estado_filtro,
    }
    return render(request, "lista_clientes.html", contexto)


@login_required
def vista_registrar_cliente(request):
    """
    Registra un nuevo cliente en la base de datos junto con su membresía
    inicial y su comprobante de inscripción dentro de una transacción atómica.
    """
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "RECEPCIONISTA")):
        messages.error(request, "Solo Administrador o Recepcionista pueden registrar socios.")
        return redirect("lista_clientes")

    planes = construir_resumen_planes()
    errores_validacion = []
    nombre_plan_defecto = planes[0]["nombre"] if planes else "Premium"
    for p in planes:
        if p["nombre"] == "Premium":
            nombre_plan_defecto = "Premium"
            break

    datos_formulario = {
        "nombre": "",
        "apellidos": "",
        "dni": "",
        "telefono": "",
        "correo": "",
        "tipo_membresia": nombre_plan_defecto,
        "objetivo": "Aumento de masa muscular",
    }

    if request.method == "POST":
        datos_formulario = {
            "nombre": request.POST.get("nombre", "").strip(),
            "apellidos": request.POST.get("apellidos", "").strip(),
            "dni": request.POST.get("dni", "").strip(),
            "telefono": request.POST.get("telefono", "").strip(),
            "correo": request.POST.get("correo", "").strip(),
            "tipo_membresia": request.POST.get("tipo_membresia", nombre_plan_defecto),
            "objetivo": request.POST.get("objetivo", "Aumento de masa muscular"),
        }

        clientes_actuales = construir_resumen_clientes()
        errores_validacion = validar_datos_cliente(datos_formulario, clientes_actuales)

        plan_elegido = PlanMembresia.objects.filter(
            nombre_plan=datos_formulario["tipo_membresia"]
        ).first()
        if not plan_elegido:
            errores_validacion.append("El plan de membresía seleccionado no existe en el catálogo.")

        if not errores_validacion:
            hoy = timezone.localdate()
            with transaction.atomic():
                cliente_nuevo = Cliente.objects.create(
                    nombre=datos_formulario["nombre"],
                    apellidos=datos_formulario["apellidos"],
                    dni=datos_formulario["dni"],
                    telefono=datos_formulario["telefono"],
                    correo=datos_formulario["correo"],
                    objetivo=datos_formulario["objetivo"],
                    fecha_registro=hoy,
                )
                membresia_nueva = Membresia.objects.create(
                    cliente=cliente_nuevo,
                    plan=plan_elegido,
                    fecha_inicio=hoy,
                    fecha_fin=hoy + timedelta(days=plan_elegido.duracion_dias),
                    estado="Activa",
                )
                Pago.objects.create(
                    cliente=cliente_nuevo,
                    membresia=membresia_nueva,
                    concepto=f"Inscripción Plan {plan_elegido.nombre_plan}",
                    monto=plan_elegido.precio_mensual,
                    fecha_pago=hoy,
                    estado_pago="Pagado",
                )

            messages.success(
                request,
                f"Socio {cliente_nuevo.obtener_nombre_completo()} registrado correctamente con Plan {plan_elegido.nombre_plan}.",
            )
            return redirect("lista_clientes")

    return render(
        request,
        "registrar_cliente.html",
        {
            "pagina_activa": "registrar_cliente",
            "modo_edicion": False,
            "planes": planes,
            "datos_formulario": datos_formulario,
            "errores_validacion": errores_validacion,
        },
    )


@login_required
def vista_editar_cliente(request, id_cliente):
    """Edita los datos personales y objetivo de un socio existente en BD."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "RECEPCIONISTA")):
        messages.error(request, "Solo Administrador o Recepcionista pueden modificar clientes.")
        return redirect("lista_clientes")

    cliente_obj = get_object_or_404(Cliente, pk=id_cliente)
    errores_validacion = []
    datos_formulario = {
        "nombre": cliente_obj.nombre,
        "apellidos": cliente_obj.apellidos,
        "dni": cliente_obj.dni,
        "telefono": cliente_obj.telefono,
        "correo": cliente_obj.correo,
        "objetivo": cliente_obj.objetivo,
    }

    if request.method == "POST":
        datos_formulario = {
            "nombre": request.POST.get("nombre", "").strip(),
            "apellidos": request.POST.get("apellidos", "").strip(),
            "dni": request.POST.get("dni", "").strip(),
            "telefono": request.POST.get("telefono", "").strip(),
            "correo": request.POST.get("correo", "").strip(),
            "objetivo": request.POST.get("objetivo", cliente_obj.objetivo),
        }

        clientes_actuales = construir_resumen_clientes()
        errores_validacion = validar_datos_cliente(
            datos_formulario,
            clientes_actuales,
            id_cliente_actual=cliente_obj.id_cliente,
        )

        if not errores_validacion:
            cliente_obj.nombre = datos_formulario["nombre"]
            cliente_obj.apellidos = datos_formulario["apellidos"]
            cliente_obj.dni = datos_formulario["dni"]
            cliente_obj.telefono = datos_formulario["telefono"]
            cliente_obj.correo = datos_formulario["correo"]
            cliente_obj.objetivo = datos_formulario["objetivo"]
            cliente_obj.save()
            messages.success(
                request,
                f"Datos de {cliente_obj.obtener_nombre_completo()} actualizados correctamente.",
            )
            return redirect("lista_clientes")

    return render(
        request,
        "registrar_cliente.html",
        {
            "pagina_activa": "clientes",
            "modo_edicion": True,
            "cliente_obj": cliente_obj,
            "datos_formulario": datos_formulario,
            "errores_validacion": errores_validacion,
        },
    )


@login_required
def vista_detalle_cliente(request, id_cliente):
    """Muestra la ficha integral del socio y todo su historial en Urban 45."""
    sincronizar_estados_membresias()
    cliente_obj = get_object_or_404(
        Cliente.objects.prefetch_related("membresias__plan", "pagos__membresia__plan", "rutinas", "progresos"),
        pk=id_cliente,
    )
    resumen = construir_resumen_clientes([cliente_obj])[0]
    promedio_peso = calcular_promedio_peso(construir_resumen_progresos(cliente_obj.progresos.all()))

    return render(
        request,
        "detalle_cliente.html",
        {
            "pagina_activa": "clientes",
            "cliente_obj": cliente_obj,
            "resumen": resumen,
            "membresias": cliente_obj.membresias.all(),
            "pagos": cliente_obj.pagos.all(),
            "rutinas": cliente_obj.rutinas.all(),
            "progresos": cliente_obj.progresos.all(),
            "promedio_peso": promedio_peso,
        },
    )


@login_required
@require_POST
def vista_eliminar_cliente(request, id_cliente):
    """Elimina un cliente y sus registros dependientes (solo Administrador)."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR",)):
        messages.error(request, "Acceso denegado: solo el Administrador puede eliminar socios.")
        return redirect("lista_clientes")

    cliente_obj = get_object_or_404(Cliente, pk=id_cliente)
    nombre_completo = cliente_obj.obtener_nombre_completo()
    cliente_obj.delete()
    messages.success(request, f"El socio {nombre_completo} fue eliminado correctamente.")
    return redirect("lista_clientes")
