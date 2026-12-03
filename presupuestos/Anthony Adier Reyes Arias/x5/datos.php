<?php
// Entrega los datos del presupuesto (partidas/*.json) solo con sesión iniciada.
// La carpeta partidas/ está cerrada al acceso directo (partidas/.htaccess).
require __DIR__ . '/sesion.php';
pr3_exigir_sesion();

$id = preg_replace('/[^a-zA-Z0-9_]/', '', (string) ($_GET['id'] ?? ''));
$archivo = __DIR__ . '/partidas/' . $id . '.json';

if ($id === '' || !is_file($archivo)) {
    http_response_code(404);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode(['success' => false, 'error' => 'Presupuesto no encontrado']);
    exit;
}

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-cache, no-store, must-revalidate');
readfile($archivo);
