<?php
// Descarga del Excel: misma contraseña que la web (clave.php), pero solo si
// el interruptor excel_activo.php está en true. Si no, está bloqueada.
require __DIR__ . '/sesion.php';
header('Content-Type: application/json; charset=utf-8');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['success' => false, 'message' => 'Método no permitido']);
    exit;
}
if (!pr3_autenticado()) {
    http_response_code(403);
    echo json_encode(['success' => false, 'message' => 'Introduce primero la contraseña del presupuesto.']);
    exit;
}
$activo = is_file(__DIR__ . '/excel_activo.php') && (include __DIR__ . '/excel_activo.php') === true;
if (!$activo) {
    echo json_encode(['success' => false, 'bloqueado' => true,
        'message' => 'La descarga del Excel está desactivada mientras se revisa el presupuesto.']);
    exit;
}
$clave = is_file(__DIR__ . '/clave.php') ? (string) (include __DIR__ . '/clave.php') : '';
$input = json_decode(file_get_contents('php://input'), true);
$password = is_array($input) ? (string) ($input['password'] ?? '') : '';
if ($clave !== '' && hash_equals($clave, $password)) {
    pr3_marcar_excel();
    echo json_encode(['success' => true]);
} else {
    usleep(400000); // frena los intentos por fuerza bruta
    echo json_encode(['success' => false, 'message' => 'Contraseña incorrecta']);
}
