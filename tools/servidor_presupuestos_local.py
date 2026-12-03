"""Servidor de pruebas local para los presupuestos (sin PHP).

En este equipo no hay PHP, así que este servidor imita lo justo de los
archivos PHP de cada presupuesto para poder abrirlo en el navegador:

  auth.php            -> comprueba la contraseña de clave.php (sesión por cookie)
  datos.php?id=...    -> sirve partidas/<id>.json si hay sesión
  descargar_excel.php -> ejecuta generar_excel.py y descarga el Excel
  save_budget.php, list_backups.php, restore_budget.php -> respuesta simulada

Uso:  python tools/servidor_presupuestos_local.py [puerto]
Abre  http://localhost:8090/presupuestos/<cliente>/<obra>/

Solo para pruebas locales: no usar como servidor real.
"""
import http.server
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import urllib.parse

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 8090
SESIONES = {}   # token -> set(carpetas de cliente autenticadas)


def leer_clave(carpeta):
    ruta = os.path.join(carpeta, 'clave.php')
    if not os.path.exists(ruta):
        return ''
    m = re.search(r"return\s+'((?:[^'\\]|\\.)*)'", open(ruta, encoding='utf-8').read())
    return m.group(1) if m else ''


class Manejador(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=RAIZ, **k)

    # --- utilidades ---
    def _carpeta(self):
        ruta = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        return os.path.join(RAIZ, os.path.dirname(ruta).lstrip('/'))

    def _token(self):
        for parte in self.headers.get('Cookie', '').split(';'):
            k, _, v = parte.strip().partition('=')
            if k == 'pr3_local':
                return v
        return None

    def _autenticado(self, carpeta):
        cliente = os.path.dirname(os.path.normpath(carpeta))
        return cliente in SESIONES.get(self._token(), set())

    def _json(self, datos, estado=200, cookie=None):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode('utf-8')
        self.send_response(estado)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(cuerpo)))
        if cookie:
            self.send_header('Set-Cookie', f'pr3_local={cookie}; Path=/; HttpOnly')
        self.end_headers()
        self.wfile.write(cuerpo)

    # --- rutas ---
    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        nombre = os.path.basename(url.path)
        q = urllib.parse.parse_qs(url.query)
        carpeta = self._carpeta()
        if '/partidas/' in url.path:
            return self._json({'error': 'Prohibido (partidas/.htaccess)'}, 403)
        if nombre == 'auth.php':
            return self._json({'authenticated': self._autenticado(carpeta)})
        if nombre == 'datos.php':
            if not self._autenticado(carpeta):
                return self._json({'success': False, 'error': 'No autorizado'}, 403)
            ident = re.sub(r'[^a-zA-Z0-9_]', '', q.get('id', [''])[0])
            ruta = os.path.join(carpeta, 'partidas', ident + '.json')
            if not os.path.exists(ruta):
                return self._json({'error': 'Presupuesto no encontrado'}, 404)
            cuerpo = open(ruta, 'rb').read()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
            return
        if nombre == 'descargar_excel.php':
            if not self._autenticado(carpeta):
                return self._json({'error': 'No autorizado'}, 403)
            salida = os.path.join(tempfile.gettempdir(), f'pr3_{secrets.token_hex(4)}.xlsx')
            r = subprocess.run([sys.executable, os.path.join(carpeta, 'generar_excel.py'), salida],
                               capture_output=True, text=True)
            if r.returncode != 0:
                return self._json({'error': r.stderr[-2000:]}, 500)
            cuerpo = open(salida, 'rb').read()
            os.remove(salida)
            self.send_response(200)
            self.send_header('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            self.send_header('Content-Disposition', f'attachment; filename="Presupuesto_{os.path.basename(carpeta)}.xlsx"')
            self.send_header('Content-Length', str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
            return
        if nombre == 'list_backups.php':
            return self._json({'success': True, 'backups': []})
        if nombre.endswith('.php'):
            return self._json({'error': 'No simulado en local'}, 404)
        return super().do_GET()

    def do_POST(self):
        nombre = os.path.basename(urllib.parse.urlparse(self.path).path)
        carpeta = self._carpeta()
        largo = int(self.headers.get('Content-Length', 0) or 0)
        cuerpo = json.loads(self.rfile.read(largo) or b'{}')
        if nombre == 'auth.php':
            clave = leer_clave(carpeta)
            if clave and cuerpo.get('password') == clave:
                token = self._token() or secrets.token_hex(16)
                SESIONES.setdefault(token, set()).add(os.path.dirname(os.path.normpath(carpeta)))
                return self._json({'success': True}, cookie=token)
            return self._json({'success': False, 'message': 'Contraseña incorrecta'})
        if nombre in ('save_budget.php', 'restore_budget.php'):
            return self._json({'success': False, 'message': 'En local no se guarda (solo pruebas)'})
        return self._json({'error': 'No simulado en local'}, 404)


if __name__ == '__main__':
    print(f'Presupuestos en http://localhost:{PUERTO}/presupuestos/')
    http.server.ThreadingHTTPServer(('127.0.0.1', PUERTO), Manejador).serve_forever()
