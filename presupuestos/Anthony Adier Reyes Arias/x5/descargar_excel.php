<?php
// Genera y descarga el Excel del presupuesto de esta carpeta (l5 o x5).
// El nombre del presupuesto es el de la carpeta; los datos, partidas/<carpeta>.json.

require __DIR__ . '/sesion.php';
pr3_exigir_sesion(false);
if (!pr3_excel_autorizado()) {
    http_response_code(403);
    header('Content-Type: text/plain; charset=utf-8');
    echo 'La descarga del Excel necesita su propia contraseña (o está desactivada mientras se revisa el presupuesto).';
    exit;
}

$scriptDir   = __DIR__;
$budgetId    = basename(__DIR__);
$pyScript    = $scriptDir . DIRECTORY_SEPARATOR . 'generar_excel.py';
// Respaldo si el servidor no puede ejecutar Python: vive en partidas/, cerrada al acceso directo
$staticExcel = $scriptDir . DIRECTORY_SEPARATOR . 'partidas' . DIRECTORY_SEPARATOR . 'Presupuesto.xlsx';
$tempFile    = sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'pr3_' . uniqid() . '.xlsx';

// Ejecutar Python para regenerar el Excel desde el JSON actualizado
$fileToServe = null;
$pyError     = '';

foreach (['python', 'python3', 'py'] as $cmd) {
    $exec = $cmd . ' "' . $pyScript . '" "' . $tempFile . '" 2>&1';
    $out  = [];
    $code = 0;
    exec($exec, $out, $code);
    if ($code === 0 && file_exists($tempFile) && filesize($tempFile) > 0) {
        $fileToServe = $tempFile;
        break;
    }
    $pyError = implode("\n", $out);
}

// Fallback: servir el Excel estático ya existente si Python no está disponible
if ($fileToServe === null) {
    if (file_exists($staticExcel)) {
        $fileToServe = $staticExcel;
    } else {
        http_response_code(500);
        header('Content-Type: text/plain; charset=utf-8');
        echo "Error al generar el Excel.\n";
        echo "Python no disponible o error en el script:\n" . $pyError;
        exit;
    }
}

// Servir el archivo como descarga
$downloadName = 'Presupuesto_' . strtoupper($budgetId) . '.xlsx';
$datos = json_decode((string) @file_get_contents($scriptDir . '/partidas/' . $budgetId . '.json'), true);
if (is_array($datos) && !empty($datos['info']['archivo_excel'])) {
    $downloadName = preg_replace('/[^A-Za-z0-9_.-]/', '_', $datos['info']['archivo_excel']);
}
header('Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
header('Content-Disposition: attachment; filename="' . $downloadName . '"');
header('Content-Length: ' . filesize($fileToServe));
header('Cache-Control: no-cache, no-store, must-revalidate');
header('Pragma: no-cache');
header('Expires: 0');

readfile($fileToServe);

// Limpiar temporal
if ($fileToServe === $tempFile && file_exists($tempFile)) {
    unlink($tempFile);
}
exit;
?>
