"""
Archivo: apps/nucleo/funciones_funcionales.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Aplicación práctica de Programación Funcional (funciones puras,
             map, filter y reduce) y Recursividad para procesar los datos
             de clientes, planes, pagos y entrenamientos del gimnasio.
"""

from functools import reduce


# ==============================================================================
# 1. FUNCIONES PURAS Y TRANSFORMACIÓN DE DATOS (PROGRAMACIÓN FUNCIONAL)
# ==============================================================================

def calcular_descuento(precio, porcentaje):
    """
    Función pura: recibe un precio y un porcentaje de descuento,
    y devuelve el precio final sin modificar ninguna variable externa.
    """
    descuento = float(precio) * porcentaje / 100
    return round(float(precio) - descuento, 2)


def filtrar_clientes_por_estado(lista_clientes, estado_buscado):
    """
    Utiliza filter() para obtener únicamente los clientes que tienen
    el estado de membresía indicado ('Activa', 'Por Vencer', 'Vencida' o 'Cancelada').
    """
    if not estado_buscado or estado_buscado == "Todos":
        return list(lista_clientes)

    clientes_filtrados = filter(
        lambda cliente: cliente["estado_membresia"] == estado_buscado,
        lista_clientes,
    )
    return list(clientes_filtrados)


def filtrar_clientes_por_plan(lista_clientes, nombre_plan):
    """
    Utiliza filter() para obtener los clientes inscritos en un plan
    específico ('Básico', 'Standard' o 'Premium').
    """
    if not nombre_plan or nombre_plan == "Todos":
        return list(lista_clientes)

    clientes_filtrados = filter(
        lambda cliente: cliente["tipo_membresia"] == nombre_plan,
        lista_clientes,
    )
    return list(clientes_filtrados)


def buscar_clientes(lista_clientes, texto_busqueda):
    """
    Utiliza filter() para buscar clientes cuyo nombre, apellido, DNI o correo
    coincida con el texto escrito en el buscador.
    """
    if not texto_busqueda:
        return list(lista_clientes)

    texto = texto_busqueda.strip().lower()

    def coincide_busqueda(cliente):
        nombre_completo = f"{cliente['nombre']} {cliente['apellidos']}".lower()
        correo = cliente.get("correo", "").lower()
        return texto in nombre_completo or texto in cliente["dni"] or texto in correo

    return list(filter(coincide_busqueda, lista_clientes))


def aplicar_descuento_a_planes(lista_planes, porcentaje):
    """
    Utiliza map() para crear una nueva lista de planes con el precio
    promocional calculado, sin alterar los planes originales.
    """
    def transformar_plan(plan):
        nuevo_plan = dict(plan)
        nuevo_plan["precio_con_descuento"] = calcular_descuento(plan["precio"], porcentaje)
        nuevo_plan["ahorro"] = round(float(plan["precio"]) - nuevo_plan["precio_con_descuento"], 2)
        return nuevo_plan

    return list(map(transformar_plan, lista_planes))


def filtrar_pagos_por_estado(lista_pagos, estado_buscado):
    """
    Utiliza filter() para obtener únicamente los comprobantes con el estado
    solicitado ('Pagado' o 'Pendiente'). Si es 'Todos' o vacío, retorna todos.
    """
    if not estado_buscado or estado_buscado == "Todos":
        return list(lista_pagos)

    return list(filter(lambda pago: pago["estado"] == estado_buscado, lista_pagos))


def calcular_total_pagos(lista_pagos, estado_filtro="Pagado"):
    """
    Combina filter(), map() y reduce() para sumar el dinero de los pagos
    que cumplen con el estado indicado (si es 'Todos' o None, suma todos).
    """
    pagos_validos = filtrar_pagos_por_estado(lista_pagos, estado_filtro)

    if not pagos_validos:
        return 0.0

    # Extraemos únicamente los montos numéricos con map()
    lista_montos = list(map(lambda p: float(p["monto"]), pagos_validos))

    # Sumamos todos los montos usando reduce()
    suma_total = reduce(lambda acumulado, monto: acumulado + monto, lista_montos, 0.0)
    return round(suma_total, 2)


def calcular_promedio_peso(lista_progresos):
    """
    Utiliza map() y reduce() para calcular el promedio de peso levantado (kg)
    en las sesiones de entrenamiento registradas.
    """
    if not lista_progresos:
        return 0.0

    pesos = list(map(lambda reg: float(reg["peso_levantado_kg"]), lista_progresos))
    suma_pesos = reduce(lambda a, b: a + b, pesos, 0.0)
    return round(suma_pesos / len(pesos), 1)


# ==============================================================================
# 2. APLICACIÓN DE RECURSIVIDAD
# ==============================================================================

def calcular_pago_acumulado_recursivo(meses, precio_mensual):
    """
    Calcula el costo total acumulado al contratar varios meses seguidos,
    aplicando un beneficio por fidelidad: a partir del segundo mes,
    cada mes adicional tiene S/. 5.00 de descuento respecto al precio base.
    """
    precio_mensual = float(precio_mensual)

    # Caso base: 1 mes (o menos) paga el precio mensual estándar.
    if meses <= 1:
        return round(precio_mensual, 2)

    # Caso recursivo: suma el mes con descuento al acumulado de (meses - 1).
    costo_mes_actual = max(precio_mensual - 5.0, 0.0)
    return round(costo_mes_actual + calcular_pago_acumulado_recursivo(meses - 1, precio_mensual), 2)
