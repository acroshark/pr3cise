<?php
session_start();
header('Content-Type: application/json');

// Contraseña definida
// La contraseña no se guarda en git (el repositorio es público).
// Vive en clave.php, junto a este archivo:  <?php return 'contraseña';
// La acción de GitHub "Subir presupuestos" la crea en el servidor a partir
// del secreto CLAVE_<CLIENTE> (o CLAVE_<CLIENTE>_<OBRA>).
$correct_password = is_file(__DIR__ . '/clave.php') ? (string) (include __DIR__ . '/clave.php') : '';

// Verificar estado de autenticación
if (isset($_GET['check_auth'])) {
    if (isset($_SESSION['authenticated']) && $_SESSION['authenticated'] === true) {
        echo json_encode(['authenticated' => true]);
    } else {
        echo json_encode(['authenticated' => false]);
    }
    exit;
}

// Intentar login
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $input = json_decode(file_get_contents('php://input'), true);
    $password = $input['password'] ?? '';

    if ($correct_password !== '' && $password === $correct_password) {
        $_SESSION['authenticated'] = true;
        echo json_encode(['success' => true]);
    } else {
        echo json_encode(['success' => false, 'message' => 'Contraseña incorrecta']);
    }
    exit;
}
?>
