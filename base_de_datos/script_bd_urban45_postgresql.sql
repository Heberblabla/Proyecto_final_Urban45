-- =============================================================================
-- Archivo: base_de_datos/script_bd_urban45_postgresql.sql
-- Proyecto: Sistema Web Urban 45 - Gimnasio Smart (Sede Pisco, Ica)
-- Curso: Lenguajes de Programación - Universidad Tecnológica del Perú (UTP)
-- Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
-- Motor de Base de Datos: PostgreSQL 15+ (Compatible con PostgreSQL 18)
-- Descripción: Script DDL y DML oficial de las 6 tablas de negocio de urban45_db
--              (100% alineado columna por columna con los modelos ORM de Django).
--
-- NOTA IMPORTANTE SOBRE AUTENTICACIÓN Y ROLES (auth_user y perfil_usuario):
-- Al conectar Django con PostgreSQL (USAR_POSTGRESQL=1), ejecutar:
--   1) python manage.py migrate        -> Crea auth_user, auth_group, django_session
--                                         y perfil_usuario (FK -> auth_user).
--   2) python manage.py cargar_datos_iniciales
--      (Carga de forma idempotente usuarios con contraseñas cifradas PBKDF2,
--       planes, socios, membresías vigentes, rutinas, progresos y pagos).
-- Si se desea crear manualmente el esquema de negocio en pgAdmin/psql, este
-- script define íntegramente las 6 tablas principales del dominio Urban 45.
-- =============================================================================

-- 1) Crear base de datos (ejecutar conectado a la BD 'postgres' la primera vez):
CREATE DATABASE urban45_db
    WITH ENCODING = 'UTF8';

\c urban45_db;

-- Limpieza opcional para re-ejecución ordenada en desarrollo
DROP TABLE IF EXISTS pago CASCADE;
DROP TABLE IF EXISTS progreso_cliente CASCADE;
DROP TABLE IF EXISTS rutina_entrenamiento CASCADE;
DROP TABLE IF EXISTS membresia CASCADE;
DROP TABLE IF EXISTS plan_membresia CASCADE;
DROP TABLE IF EXISTS cliente CASCADE;

-- =============================================================================
-- 1. TABLA: plan_membresia
-- Catálogo de planes que ofrece el gimnasio (Básico, Standard y Premium).
-- =============================================================================
CREATE TABLE plan_membresia (
    id_plan SERIAL PRIMARY KEY,
    codigo VARCHAR(20) NOT NULL UNIQUE,
    nombre_plan VARCHAR(50) NOT NULL UNIQUE,
    precio_mensual NUMERIC(8, 2) NOT NULL CHECK (precio_mensual > 0),
    duracion_dias INTEGER NOT NULL DEFAULT 30 CHECK (duracion_dias > 0),
    descripcion TEXT NOT NULL DEFAULT '',
    color_etiqueta VARCHAR(20) NOT NULL DEFAULT 'primary'
);

-- =============================================================================
-- 2. TABLA: cliente
-- Socios inscritos en Urban 45 (con DNI y correo únicos).
-- =============================================================================
CREATE TABLE cliente (
    id_cliente SERIAL PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    dni CHAR(8) NOT NULL UNIQUE,
    telefono VARCHAR(15) NOT NULL,
    correo VARCHAR(120) NOT NULL UNIQUE,
    objetivo VARCHAR(120) NOT NULL DEFAULT 'Aumento de masa muscular',
    fecha_registro DATE NOT NULL DEFAULT CURRENT_DATE
);

-- =============================================================================
-- 3. TABLA: membresia
-- Suscripciones contratadas que relacionan un cliente con un plan específico.
-- =============================================================================
CREATE TABLE membresia (
    id_membresia SERIAL PRIMARY KEY,
    id_cliente INTEGER NOT NULL,
    id_plan INTEGER NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE NOT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'Activa'
        CHECK (estado IN ('Activa', 'Por Vencer', 'Vencida', 'Cancelada')),
    CONSTRAINT fk_membresia_cliente
        FOREIGN KEY (id_cliente) REFERENCES cliente (id_cliente)
        ON DELETE CASCADE,
    CONSTRAINT fk_membresia_plan
        FOREIGN KEY (id_plan) REFERENCES plan_membresia (id_plan)
        ON DELETE RESTRICT,
    CONSTRAINT chk_fechas_membresia
        CHECK (fecha_fin >= fecha_inicio)
);

-- =============================================================================
-- 4. TABLA: rutina_entrenamiento
-- Planes de ejercicios asignados a cada cliente según reglas de negocio.
-- =============================================================================
CREATE TABLE rutina_entrenamiento (
    id_rutina SERIAL PRIMARY KEY,
    id_cliente INTEGER NOT NULL,
    nombre_rutina VARCHAR(100) NOT NULL,
    objetivo_cliente VARCHAR(80) NOT NULL,
    condicion_fisica VARCHAR(50) NOT NULL,
    tiene_lesion BOOLEAN NOT NULL DEFAULT FALSE,
    frecuencia VARCHAR(60) NOT NULL DEFAULT '3 días por semana',
    entrenador_asignado VARCHAR(80) NOT NULL DEFAULT 'Claudio Torres',
    explicacion TEXT NOT NULL DEFAULT '',
    fecha_asignacion DATE NOT NULL DEFAULT CURRENT_DATE,
    CONSTRAINT fk_rutina_cliente
        FOREIGN KEY (id_cliente) REFERENCES cliente (id_cliente)
        ON DELETE CASCADE
);

-- =============================================================================
-- 5. TABLA: progreso_cliente
-- Historial de evaluaciones físicas (peso levantado en kg y repeticiones).
-- =============================================================================
CREATE TABLE progreso_cliente (
    id_progreso SERIAL PRIMARY KEY,
    id_cliente INTEGER NOT NULL,
    fecha DATE NOT NULL DEFAULT CURRENT_DATE,
    peso_levantado_kg NUMERIC(6, 2) NOT NULL CHECK (peso_levantado_kg >= 0),
    repeticiones INTEGER NOT NULL CHECK (repeticiones > 0),
    comentario VARCHAR(200) NOT NULL DEFAULT '',
    CONSTRAINT fk_progreso_cliente
        FOREIGN KEY (id_cliente) REFERENCES cliente (id_cliente)
        ON DELETE CASCADE
);

-- =============================================================================
-- 6. TABLA: pago
-- Comprobantes y facturas emitidas por el cobro de membresías.
-- =============================================================================
CREATE TABLE pago (
    id_pago SERIAL PRIMARY KEY,
    id_cliente INTEGER NOT NULL,
    id_membresia INTEGER NULL,
    concepto VARCHAR(120) NOT NULL,
    monto NUMERIC(8, 2) NOT NULL CHECK (monto > 0),
    fecha_pago DATE NOT NULL DEFAULT CURRENT_DATE,
    estado_pago VARCHAR(20) NOT NULL DEFAULT 'Pagado'
        CHECK (estado_pago IN ('Pagado', 'Pendiente')),
    CONSTRAINT fk_pago_cliente
        FOREIGN KEY (id_cliente) REFERENCES cliente (id_cliente)
        ON DELETE CASCADE,
    CONSTRAINT fk_pago_membresia
        FOREIGN KEY (id_membresia) REFERENCES membresia (id_membresia)
        ON DELETE SET NULL
);

-- Índices para agilizar búsquedas frecuentes
CREATE INDEX idx_cliente_dni ON cliente (dni);
CREATE INDEX idx_membresia_estado ON membresia (estado);
CREATE INDEX idx_pago_estado ON pago (estado_pago);

-- =============================================================================
-- DATOS SEMILLA DE REFERENCIA (Equivalentes al comando cargar_datos_iniciales)
-- =============================================================================
INSERT INTO plan_membresia (codigo, nombre_plan, precio_mensual, duracion_dias, descripcion, color_etiqueta) VALUES
    ('BASICO', 'Básico', 90.00, 30, 'Acceso al área de musculación y cardio en horario regular.', 'secondary'),
    ('STANDARD', 'Standard', 140.00, 30, 'Musculación, zona de cardio y acceso a clases grupales.', 'primary'),
    ('PREMIUM', 'Premium', 200.00, 30, 'Acceso total, área funcional, seguimiento de progreso y entrenador.', 'warning');

INSERT INTO cliente (nombre, apellidos, dni, telefono, correo, objetivo, fecha_registro) VALUES
    ('David', 'Lachira', '71234501', '987654321', 'da.lachira@email.com', 'Aumento de masa muscular', CURRENT_DATE - INTERVAL '25 days'),
    ('Odalis', 'Domínguez', '71234502', '912345678', 'odalis@email.com', 'Resistencia y tonificación', CURRENT_DATE - INTERVAL '22 days'),
    ('Jorge', 'Suárez', '71234503', '961234567', 'jorge.suarez@email.com', 'Fuerza máxima', CURRENT_DATE - INTERVAL '26 days'),
    ('Yarlequé', 'Timaná', '71234504', '930123456', 'yarleque@email.com', 'Pérdida de peso', CURRENT_DATE - INTERVAL '40 days'),
    ('María', 'López', '71234505', '915678234', 'maria.lopez@email.com', 'Clases funcionales y cardio', CURRENT_DATE - INTERVAL '18 days'),
    ('Carlos', 'Fernández', '71234506', '987123654', 'carlos.fernandez@email.com', 'Aumento de masa muscular', CURRENT_DATE - INTERVAL '12 days'),
    ('Lucía', 'Martínez', '71234507', '951234789', 'lucia.martinez@email.com', 'Salud general', CURRENT_DATE - INTERVAL '27 days'),
    ('Pedro', 'García', '71234508', '921345678', 'pedro.garcia@email.com', 'Pérdida de peso', CURRENT_DATE - INTERVAL '42 days'),
    ('Elena', 'Torres', '71234509', '912345987', 'elena.torres@email.com', 'Fuerza y resistencia', CURRENT_DATE - INTERVAL '10 days');

INSERT INTO membresia (id_cliente, id_plan, fecha_inicio, fecha_fin, estado) VALUES
    (1, 3, CURRENT_DATE - INTERVAL '8 days', CURRENT_DATE + INTERVAL '22 days', 'Activa'),
    (2, 1, CURRENT_DATE - INTERVAL '15 days', CURRENT_DATE + INTERVAL '15 days', 'Activa'),
    (3, 3, CURRENT_DATE - INTERVAL '26 days', CURRENT_DATE + INTERVAL '4 days', 'Por Vencer'),
    (4, 1, CURRENT_DATE - INTERVAL '35 days', CURRENT_DATE - INTERVAL '5 days', 'Vencida'),
    (5, 2, CURRENT_DATE - INTERVAL '12 days', CURRENT_DATE + INTERVAL '18 days', 'Activa'),
    (6, 3, CURRENT_DATE - INTERVAL '3 days', CURRENT_DATE + INTERVAL '27 days', 'Activa'),
    (7, 1, CURRENT_DATE - INTERVAL '27 days', CURRENT_DATE + INTERVAL '3 days', 'Por Vencer'),
    (8, 2, CURRENT_DATE - INTERVAL '38 days', CURRENT_DATE - INTERVAL '8 days', 'Vencida'),
    (9, 3, CURRENT_DATE - INTERVAL '5 days', CURRENT_DATE + INTERVAL '25 days', 'Activa');

INSERT INTO rutina_entrenamiento (id_cliente, nombre_rutina, objetivo_cliente, condicion_fisica, tiene_lesion, frecuencia, entrenador_asignado, explicacion, fecha_asignacion) VALUES
    (1, 'Programa de Fuerza e Hipertrofia', 'masa_muscular', 'buena', FALSE, '4 a 5 días por semana', 'Claudio Torres', 'Cuenta con base física para cargas progresivas de hipertrofia.', CURRENT_DATE - INTERVAL '8 days'),
    (2, 'Circuito Funcional Quema Grasa (Urban 45)', 'resistencia', 'intermedia', FALSE, '4 días por semana', 'Elena Gómez', 'Trabajo funcional y cardiovascular para mejorar tono y resistencia.', CURRENT_DATE - INTERVAL '15 days'),
    (6, 'Programa de Fuerza e Hipertrofia', 'masa_muscular', 'buena', FALSE, '4 a 5 días por semana', 'Claudio Torres', 'Sobrecarga progresiva enfocada en musculación integral.', CURRENT_DATE - INTERVAL '3 days'),
    (9, 'Circuito Funcional Quema Grasa (Urban 45)', 'resistencia', 'buena', FALSE, '4 días por semana', 'Elena Gómez', 'Sesiones metabólicas de alta eficiencia.', CURRENT_DATE - INTERVAL '5 days');

INSERT INTO progreso_cliente (id_cliente, fecha, peso_levantado_kg, repeticiones, comentario) VALUES
    (2, CURRENT_DATE - INTERVAL '10 days', 50.00, 12, 'Buen progreso esta semana'),
    (6, CURRENT_DATE - INTERVAL '8 days', 70.00, 10, 'Mejorar técnica en press de banca'),
    (9, CURRENT_DATE - INTERVAL '6 days', 30.00, 15, 'Incrementar peso la próxima sesión'),
    (1, CURRENT_DATE - INTERVAL '2 days', 80.00, 8, 'Excelente control de carga en sentadilla');

INSERT INTO pago (id_cliente, id_membresia, concepto, monto, fecha_pago, estado_pago) VALUES
    (1, 1, 'Membresía Premium (Inicial)', 200.00, CURRENT_DATE - INTERVAL '8 days', 'Pagado'),
    (2, 2, 'Membresía Básico (Inicial)', 90.00, CURRENT_DATE - INTERVAL '15 days', 'Pagado'),
    (3, 3, 'Membresía Premium (Mensual)', 200.00, CURRENT_DATE - INTERVAL '26 days', 'Pagado'),
    (5, 5, 'Membresía Standard (Inicial)', 140.00, CURRENT_DATE - INTERVAL '12 days', 'Pagado'),
    (6, 6, 'Membresía Premium (Inicial)', 200.00, CURRENT_DATE - INTERVAL '3 days', 'Pagado'),
    (9, 9, 'Membresía Premium (Inicial)', 200.00, CURRENT_DATE - INTERVAL '5 days', 'Pagado'),
    (4, 4, 'Renovación Plan Básico', 90.00, CURRENT_DATE - INTERVAL '1 day', 'Pendiente'),
    (8, 8, 'Renovación Plan Standard', 140.00, CURRENT_DATE, 'Pendiente');
