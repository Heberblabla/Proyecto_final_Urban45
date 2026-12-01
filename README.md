# Sistema Web Urban 45 — Gimnasio Smart (Entrega Final)

Sistema web completo (**Frontend + Backend CRUD + Autenticación por Roles + Base de Datos Relacional**) desarrollado para el curso **Lenguajes de Programación** de la **Universidad Tecnológica del Perú (UTP)**.

**Integrantes (Equipo Urban 45):**
- Heber Antonio Condori Yana (`U24243182`)
- Arce Rodriguez Leonardo Pablo (`U22249590`)
- Antony Pedro Vilcazan Sillo (`U21218603`)

**Docente:** Aníbal Sardón Paniagua

---

## 1. Arquitectura Modular por Paquetes

```text
proyecto_urban45/
├── manage.py
├── requirements.txt
├── .env.example                    # Plantilla de variables para conectar PostgreSQL 18
├── .gitignore
├── README.md
├── config/                         # Configuración global (settings, urls, wsgi, asgi)
├── apps/
│   ├── nucleo/
│   │   ├── funciones_funcionales.py # Programación funcional (map, filter, reduce) + recursividad
│   │   ├── reglas_negocio.py        # Base de hechos HECHOS_RUTINAS y reglas declarativas REGLAS_RUTINAS
│   │   ├── servicios_bd.py          # Capa puente entre modelos ORM y lógica pura
│   │   ├── context_processors.py    # Inyección global de rol de usuario y motor BD
│   │   └── management/commands/
│   │       └── cargar_datos_iniciales.py
│   ├── clientes/                   # PerfilUsuario, Cliente, login/logout, panel y CRUD clientes
│   ├── membresias/                 # PlanMembresia, Membresia, Pago, renovar/cancelar, comprobante, CSV
│   └── entrenamientos/             # RutinaEntrenamiento, ProgresoCliente, recomendador y avances
├── templates/                      # 10 plantillas HTML5 conectadas a vistas reales
├── static/                         # CSS (@media print), JS y logotipo SVG
├── media/                          # Carpeta multimedia
└── base_de_datos/
    └── script_bd_urban45_postgresql.sql
```

---

## 2. Puesta en Marcha Rápida (Modo Local SQLite o PostgreSQL 18)

### Opción A — Ejecución rápida local (SQLite, sin configuración adicional)

```powershell
cd proyecto_urban45
pip install -r requirements.txt
python manage.py migrate
python manage.py cargar_datos_iniciales
python manage.py runserver
```

### Opción B — Conexión real con PostgreSQL 18 (`urban45_db`)

1. Crear la base de datos `urban45_db` en **pgAdmin 4** o **psql** (por ejemplo ejecutando `CREATE DATABASE urban45_db WITH ENCODING = 'UTF8';` o el script [script_bd_urban45_postgresql.sql](base_de_datos/script_bd_urban45_postgresql.sql)).
2. Copiar `.env.example` como `.env` dentro de `proyecto_urban45/` y colocar tu contraseña en `DB_PASSWORD` (manteniendo `USAR_POSTGRESQL=1`).
3. Ejecutar en terminal:

```powershell
cd proyecto_urban45
pip install -r requirements.txt
python manage.py migrate
python manage.py cargar_datos_iniciales
python manage.py runserver
```

Luego abrir **http://127.0.0.1:8000/** en el navegador.

---

## 3. Usuarios de Prueba Creados por `cargar_datos_iniciales`

| Rol | Usuario | Correo | Contraseña | Permisos principales |
|---|---|---|---|---|
| `ADMINISTRADOR` | `admin` | `cesarviera@gmail.com` | `urban45admin` | Acceso total y eliminación de registros |
| `RECEPCIONISTA` | `recepcion` | `recepcion@urban45.com` | `urban45recep` | Socios, membresías, renovaciones y cobros |
| `ENTRENADOR` | `entrenador` | `ClaudioTorres32@gmail.com` | `urban45coach` | Evaluación lógica de rutinas y progreso físico |

---

## 4. Pruebas Automatizadas

```powershell
cd proyecto_urban45
python manage.py test
```
