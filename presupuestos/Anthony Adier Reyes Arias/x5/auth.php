<?php
require __DIR__ . '/sesion.php';
header('Content-Type: application/json; charset=utf-8');

// La contraseña no se guarda en git (el repositorio es público).
// Vive en clave.php, junto a este archivo:  <?php return 'contraseña';
// La acción de GitHub "Subir presupuestos" la crea en el servidor a partir
// del secreto CLAVE_<CLIENTE> (o CLAVE_<CLIENTE>_<OBRA>).
$correct_password = is_file(__DIR__ . '/clave.php') ? (string) (include __DIR__ . '/clave.php') : '';

// Verificar estado de autenticación
if (isset($_GET['check_auth'])) {
    echo json_encode(['authenticated' => pr3_autenticado()]);
    exit;
}

// Intentar login
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $input = json_decode(file_get_contents('php://input'), true);
    $password = is_array($input) ? (string) ($input['password'] ?? '') : '';

    if ($correct_password !== '' && hash_equals($correct_password, $password)) {
        pr3_marcar_autenticado();
        echo json_encode(['success' => true]);
    } else {
        usleep(400000); // frena los intentos por fuerza bruta
        echo json_encode(['success' => false, 'message' => 'Contraseña incorrecta']);
    }
    exit;
}

http_response_code(405);
echo json_encode(['success' => false, 'message' => 'Método no permitido']);
