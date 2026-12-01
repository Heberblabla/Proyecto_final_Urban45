"""
Archivo: apps/entrenamientos/views.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Vistas conectadas a BD para recomendar y guardar rutinas mediante
             reglas de programación lógica, y registrar/eliminar progreso físico.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.clientes.models import Cliente
from apps.entrenamientos.models import ProgresoCliente, RutinaEntrenamiento
from apps.nucleo.funciones_funcionales import calcular_promedio_peso
from apps.nucleo.reglas_negocio import evaluar_rutina_recomendada, obtener_rutinas
from apps.nucleo.servicios_bd import construir_resumen_progresos, usuario_tiene_rol


@login_required
def vista_rutinas_entrenamiento(request):
    """
    Evalúa hechos mediante REGLAS_RUTINAS, guarda la rutina asignada en BD
    y muestra el historial real de rutinas y progreso físico en kilogramos.
    """
    clientes_bd = Cliente.objects.all()
    catalogo_rutinas = obtener_rutinas()
    progresos = construir_resumen_progresos()
    promedio_peso = calcular_promedio_peso(progresos)

    resultado_recomendacion = None
    cliente_evaluado_nombre = None
    primer_id = str(clientes_bd.first().id_cliente) if clientes_bd.exists() else ""

    datos_evaluacion = {
        "id_cliente": primer_id,
        "objetivo": "masa_muscular",
        "condicion_fisica": "buena",
        "tiene_lesion": "no",
    }

    if request.method == "POST":
        if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "ENTRENADOR")):
            messages.error(request, "Solo Administrador o Entrenador pueden asignar rutinas.")
            return redirect("rutinas_entrenamiento")

        datos_evaluacion = {
            "id_cliente": request.POST.get("id_cliente", primer_id),
            "objetivo": request.POST.get("objetivo", "masa_muscular"),
            "condicion_fisica": request.POST.get("condicion_fisica", "buena"),
            "tiene_lesion": request.POST.get("tiene_lesion", "no"),
        }
        cliente_obj = get_object_or_404(Cliente, pk=datos_evaluacion["id_cliente"])
        cliente_evaluado_nombre = cliente_obj.obtener_nombre_completo()

        resultado_recomendacion = evaluar_rutina_recomendada(
            datos_evaluacion["objetivo"],
            datos_evaluacion["condicion_fisica"],
            datos_evaluacion["tiene_lesion"],
        )

        RutinaEntrenamiento.objects.create(
            cliente=cliente_obj,
            nombre_rutina=resultado_recomendacion["rutina"],
            objetivo_cliente=datos_evaluacion["objetivo"],
            condicion_fisica=datos_evaluacion["condicion_fisica"],
            tiene_lesion=(datos_evaluacion["tiene_lesion"] == "si"),
            frecuencia=resultado_recomendacion["frecuencia"],
            entrenador_asignado=resultado_recomendacion["entrenador"],
            explicacion=resultado_recomendacion["explicacion"],
            fecha_asignacion=timezone.localdate(),
        )
        messages.success(
            request,
            f"Rutina '{resultado_recomendacion['rutina']}' guardada para {cliente_evaluado_nombre}.",
        )

    rutinas_asignadas = RutinaEntrenamiento.objects.select_related("cliente").all()

    contexto = {
        "pagina_activa": "entrenamientos",
        "clientes_bd": clientes_bd,
        "catalogo_rutinas": catalogo_rutinas,
        "rutinas_asignadas": rutinas_asignadas,
        "progresos": progresos,
        "promedio_peso": promedio_peso,
        "datos_evaluacion": datos_evaluacion,
        "resultado_recomendacion": resultado_recomendacion,
        "cliente_evaluado_nombre": cliente_evaluado_nombre,
        "fecha_hoy": timezone.localdate().strftime("%Y-%m-%d"),
    }
    return render(request, "rutinas_entrenamiento.html", contexto)


@login_required
@require_POST
def vista_eliminar_rutina(request, id_rutina):
    """Elimina una rutina asignada de la base de datos."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "ENTRENADOR")):
        messages.error(request, "Solo Administrador o Entrenador pueden eliminar rutinas.")
        return redirect("rutinas_entrenamiento")

    rutina = get_object_or_404(RutinaEntrenamiento, pk=id_rutina)
    nombre_rutina = rutina.nombre_rutina
    rutina.delete()
    messages.success(request, f"Rutina '{nombre_rutina}' eliminada.")
    return redirect("rutinas_entrenamiento")


@login_required
@require_POST
def vista_registrar_progreso(request):
    """Guarda en BD una sesión de progreso físico (peso y repeticiones)."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "ENTRENADOR")):
        messages.error(request, "Solo Administrador o Entrenador pueden registrar progreso.")
        return redirect("rutinas_entrenamiento")

    id_cliente = request.POST.get("id_cliente", "").strip()
    fecha = request.POST.get("fecha", "").strip() or timezone.localdate().strftime("%Y-%m-%d")
    peso_raw = request.POST.get("peso_levantado_kg", "").strip()
    rep_raw = request.POST.get("repeticiones", "").strip()
    comentario = request.POST.get("comentario", "").strip()

    cliente_obj = get_object_or_404(Cliente, pk=id_cliente)

    try:
        peso = float(peso_raw)
        reps = int(rep_raw)
        if peso < 0 or reps <= 0:
            raise ValueError
    except ValueError:
        messages.error(request, "Ingresa valores válidos: peso >= 0 kg y repeticiones mayores a 0.")
        return redirect("rutinas_entrenamiento")

    ProgresoCliente.objects.create(
        cliente=cliente_obj,
        fecha=fecha,
        peso_levantado_kg=round(peso, 2),
        repeticiones=reps,
        comentario=comentario or "Sesión registrada en sistema",
    )
    messages.success(
        request,
        f"Progreso de {cliente_obj.obtener_nombre_completo()} ({peso} kg x {reps} reps) guardado correctamente.",
    )
    return redirect("rutinas_entrenamiento")


@login_required
@require_POST
def vista_eliminar_progreso(request, id_progreso):
    """Elimina un registro de progreso físico."""
    if not usuario_tiene_rol(request.user, ("ADMINISTRADOR", "ENTRENADOR")):
        messages.error(request, "Solo Administrador o Entrenador pueden eliminar progresos.")
        return redirect("rutinas_entrenamiento")

    progreso = get_object_or_404(ProgresoCliente, pk=id_progreso)
    progreso.delete()
    messages.success(request, "Registro de progreso eliminado.")
    return redirect("rutinas_entrenamiento")
