/**
 * Archivo: static/js/funciones_interfaz.js
 * Proyecto: Sistema Web Urban 45 - Gimnasio Smart
 * Curso: Lenguajes de Programación - UTP
 * Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
 * Descripción: Funciones auxiliares en JavaScript para autocompletar accesos de
 *              prueba en el login y facilitar demostraciones en formularios.
 */

/**
 * Rellena el usuario/correo y contraseña de prueba en la pantalla de login.
 */
function cargarUsuarioDemo(correo, clave) {
    const campoCorreo = document.getElementById("campo_correo");
    const campoClave = document.getElementById("campo_clave");

    if (campoCorreo) {
        campoCorreo.value = correo;
    }
    if (campoClave && clave) {
        campoClave.value = clave;
    }
}

/**
 * Completa datos de prueba válidos en el formulario de registro de cliente
 * para agilizar las pruebas de validación y creación en base de datos.
 */
function autocompletarClienteEjemplo() {
    const campos = {
        "id_nombre": "Roberto",
        "id_apellidos": "Mendoza Vargas",
        "id_dni": "74859612",
        "id_telefono": "984512369",
        "id_correo": "roberto.mendoza@email.com"
    };

    for (const idCampo in campos) {
        const elemento = document.getElementById(idCampo);
        if (elemento) {
            elemento.value = campos[idCampo];
        }
    }
}
