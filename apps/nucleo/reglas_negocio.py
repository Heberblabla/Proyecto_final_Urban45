"""
Archivo: apps/nucleo/reglas_negocio.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Base de hechos y motor declarativo de reglas de negocio inspirado
             en Programación Lógica (Cláusulas / Predicados evaluados con all())
             para vigencias, acceso al gimnasio, rutinas y validación de socios.
"""


# ==============================================================================
# 1. REGLAS LÓGICAS DE ACCESO AL GIMNASIO
# ==============================================================================

def membresia_esta_vigente(estado_membresia, dias_restantes):
    """
    Evalúa el predicado de vigencia: la membresía está vigente si su estado
    es 'Activa' o 'Por Vencer' y cuenta con más de 0 días restantes.
    """
    return estado_membresia in ("Activa", "Por Vencer") and dias_restantes > 0


def verificar_acceso_gimnasio(cliente):
    """
    Evalúa las condiciones lógicas de ingreso del cliente:
    - Si su membresía fue cancelada, se deniega con estado específico.
    - En caso contrario, requiere vigencia (Activa/Por Vencer y días > 0) AND pago al día.
    """
    estado = cliente.get("estado_membresia", "Vencida")
    if estado == "Cancelada":
        return {
            "permitido": False,
            "mensaje": "Membresía cancelada",
            "color": "secondary",
        }

    tiene_vigencia = membresia_esta_vigente(estado, cliente.get("dias_restantes", 0))
    pago_al_dia = cliente.get("pago_al_dia", False)

    if tiene_vigencia and pago_al_dia:
        return {
            "permitido": True,
            "mensaje": "Acceso permitido",
            "color": "success",
        }

    if not tiene_vigencia:
        return {
            "permitido": False,
            "mensaje": "Membresía vencida",
            "color": "danger",
        }

    return {
        "permitido": False,
        "mensaje": "Pago pendiente",
        "color": "warning",
    }


# ==============================================================================
# 2. BASE DE HECHOS Y MOTOR DE REGLAS PARA RUTINAS (PROGRAMACIÓN LÓGICA)
# ==============================================================================

HECHOS_RUTINAS = {
    "hipertrofia": {
        "nombre": "Programa de Fuerza e Hipertrofia",
        "frecuencia": "4 a 5 días por semana",
        "enfoque": "Pesas libres, máquinas de musculación y sobrecarga progresiva.",
        "entrenador": "Claudio Torres",
    },
    "inicial": {
        "nombre": "Programa de Acondicionamiento Inicial",
        "frecuencia": "3 días por semana",
        "enfoque": "Adaptación muscular, técnica de ejercicios básicos y cardio moderado.",
        "entrenador": "Claudio Torres",
    },
    "funcional": {
        "nombre": "Circuito Funcional Quema Grasa (Urban 45)",
        "frecuencia": "4 días por semana",
        "enfoque": "Circuitos metabólicos, intervalos de intensidad y resistencia.",
        "entrenador": "Elena Gómez",
    },
    "movilidad": {
        "nombre": "Programa de Movilidad y Salud Articular",
        "frecuencia": "2 a 3 días por semana",
        "enfoque": "Ejercicios de bajo impacto, fortalecimiento guiado y flexibilidad.",
        "entrenador": "Elena Gómez",
    },
}

# Reglas declarativas ordenadas por prioridad: (lista_predicados, clave_hecho, explicacion)
REGLAS_RUTINAS = [
    (
        [lambda h: h["tiene_lesion"] == "si"],
        "movilidad",
        "Se prioriza el cuidado articular y ejercicios sin impacto por precaución médica.",
    ),
    (
        [
            lambda h: h["tiene_lesion"] == "no",
            lambda h: h["objetivo"] == "masa_muscular",
            lambda h: h["condicion_fisica"] in ("buena", "intermedia"),
        ],
        "hipertrofia",
        "El cliente cuenta con base física y sin lesiones para trabajar cargas progresivas.",
    ),
    (
        [
            lambda h: h["tiene_lesion"] == "no",
            lambda h: h["objetivo"] == "masa_muscular",
            lambda h: h["condicion_fisica"] == "inicial",
        ],
        "inicial",
        "Antes de levantar cargas altas, requiere dominar la técnica y adaptar tendones.",
    ),
    (
        [
            lambda h: h["tiene_lesion"] == "no",
            lambda h: h["objetivo"] in ("perdida_peso", "resistencia"),
            lambda h: h["condicion_fisica"] in ("buena", "intermedia"),
        ],
        "funcional",
        "Combina trabajo funcional y cardiovascular para maximizar el gasto calórico.",
    ),
    (
        [],
        "inicial",
        "Plan equilibrado ideal para construir hábito y mejorar la capacidad general.",
    ),
]


def obtener_rutinas():
    """Devuelve el catálogo de rutinas definido en la base de hechos HECHOS_RUTINAS."""
    return [
        HECHOS_RUTINAS["hipertrofia"],
        HECHOS_RUTINAS["inicial"],
        HECHOS_RUTINAS["funcional"],
        HECHOS_RUTINAS["movilidad"],
    ]


def evaluar_rutina_recomendada(objetivo, condicion_fisica, tiene_lesion):
    """
    Evalúa los hechos de entrada frente a REGLAS_RUTINAS verificando con all()
    la primera regla cuyas condiciones se cumplan en su totalidad.
    """
    hechos = {
        "objetivo": objetivo,
        "condicion_fisica": condicion_fisica,
        "tiene_lesion": tiene_lesion,
    }

    for condiciones, clave_rutina, explicacion in REGLAS_RUTINAS:
        if all(condicion(hechos) for condicion in condiciones):
            ficha = HECHOS_RUTINAS[clave_rutina]
            return {
                "rutina": ficha["nombre"],
                "frecuencia": ficha["frecuencia"],
                "entrenador": ficha["entrenador"],
                "explicacion": explicacion,
            }

    ficha_defecto = HECHOS_RUTINAS["inicial"]
    return {
        "rutina": ficha_defecto["nombre"],
        "frecuencia": ficha_defecto["frecuencia"],
        "entrenador": ficha_defecto["entrenador"],
        "explicacion": "Plan equilibrado inicial.",
    }


# ==============================================================================
# 3. VALIDACIÓN DE DATOS DE CLIENTE (RF1 y RF4)
# ==============================================================================

def validar_datos_cliente(datos, lista_clientes_actual, id_cliente_actual=None):
    """
    Verifica que los campos del formulario de cliente cumplan las reglas obligatorias:
    nombre, apellidos, DNI único de 8 dígitos, teléfono válido y correo único.
    Permite excluir `id_cliente_actual` al editar un registro existente.
    """
    errores = []

    nombre = datos.get("nombre", "").strip()
    apellidos = datos.get("apellidos", "").strip()
    dni = datos.get("dni", "").strip()
    telefono = datos.get("telefono", "").strip()
    correo = datos.get("correo", "").strip()

    if len(nombre) < 2:
        errores.append("El nombre del cliente es obligatorio y debe tener al menos 2 letras.")

    if len(apellidos) < 2:
        errores.append("Los apellidos del cliente son obligatorios y deben tener al menos 2 letras.")

    if not dni.isdigit() or len(dni) != 8:
        errores.append("El DNI debe contener exactamente 8 dígitos numéricos.")

    if not telefono.isdigit() or len(telefono) < 7:
        errores.append("El número de teléfono debe contener solo dígitos válidos (mínimo 7).")

    if "@" not in correo or "." not in correo:
        errores.append("Debe ingresar un correo electrónico con formato válido.")

    for cliente_existente in lista_clientes_actual:
        c_id = cliente_existente.get("id_cliente") or cliente_existente.get("id")
        if id_cliente_actual is not None and c_id is not None and str(c_id) == str(id_cliente_actual):
            continue
        if dni and cliente_existente.get("dni") == dni:
            errores.append(f"Ya existe un cliente registrado con el DNI {dni}.")
        if correo and cliente_existente.get("correo", "").lower() == correo.lower():
            errores.append(f"Ya existe un cliente registrado con el correo {correo}.")

    return errores
