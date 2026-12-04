<?php
// Contraseña de la descarga del Excel, distinta de la de la web.
// No se guarda en git (el repositorio es público): vive en clave_excel.php,
// que la acción «Subir presupuestos» crea a partir del secreto
// CLAVE_EXCEL_<CLIENTE> (o CLAVE_EXCEL_<CLIENTE>_<OBRA>). Sin ese secreto,
// clave_excel.php queda vacío y la descarga está bloqueada.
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
$clave_excel = is_file(__DIR__ . '/clave_excel.php') ? (string) (include __DIR__ . '/clave_excel.php') : '';
if ($clave_excel === '') {
    echo json_encode(['success' => false, 'bloqueado' => true,
        'message' => 'La descarga del Excel está desactivada mientras se revisa el presupuesto.']);
    exit;
}
$input = json_decode(file_get_contents('php://input'), true);
$password = is_array($input) ? (string) ($input['password'] ?? '') : '';
if (hash_equals($clave_excel, $password)) {
    pr3_marcar_excel();
    echo json_encode(['success' => true]);
} else {
    usleep(400000); // frena los intentos por fuerza bruta
    echo json_encode(['success' => false, 'message' => 'Contraseña de Excel incorrecta']);
}
