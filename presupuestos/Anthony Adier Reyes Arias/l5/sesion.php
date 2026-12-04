<?php
// Sesión compartida por los presupuestos de un mismo cliente.
//
// La clave de sesión depende de la carpeta del CLIENTE (la carpeta padre de
// este presupuesto). Así, entrar en l5/ da acceso también a x5/ (mismo
// cliente, misma contraseña), pero NO a los presupuestos de otros clientes,
// aunque compartan dominio y cookie de sesión.

if (session_status() !== PHP_SESSION_ACTIVE) {
    session_start();
}

function pr3_clave_sesion() {
    $cliente = realpath(dirname(__DIR__));
    return 'pr3_auth_' . md5($cliente === false ? dirname(__DIR__) : $cliente);
}

function pr3_autenticado() {
    return !empty($_SESSION[pr3_clave_sesion()]);
}

function pr3_marcar_autenticado() {
    session_regenerate_id(true);
    $_SESSION[pr3_clave_sesion()] = true;
}

function pr3_exigir_sesion($json = true) {
    if (pr3_autenticado()) {
        return;
    }
    http_response_code(403);
    if ($json) {
        header('Content-Type: application/json; charset=utf-8');
        echo json_encode(['success' => false, 'error' => 'No autorizado. Introduce primero la contraseña.']);
    } else {
        header('Content-Type: text/plain; charset=utf-8');
        echo 'No autorizado. Introduce primero la contraseña.';
    }
    exit;
}

// Descarga del Excel: permiso aparte, con su propia contraseña (clave_excel.php).
// Si no hay contraseña de Excel, la descarga está bloqueada para todos.
function pr3_excel_autorizado() {
    return pr3_autenticado() && !empty($_SESSION[pr3_clave_sesion() . '_excel']);
}

function pr3_marcar_excel() {
    $_SESSION[pr3_clave_sesion() . '_excel'] = true;
}
