#!/usr/bin/env python3
"""
Aproxi PumpFlow - Lokaler Webserver mit Schreibzugriff auf JSON-Dateien
Unterstützt GET (Dateien lesen) und PUT (JSON-Dateien schreiben)
"""

import http.server
import json
import os
from pathlib import Path
import sys
from urllib.parse import unquote, urlparse

SOURCE_DIR = (Path(sys.executable).resolve().parent
              if getattr(sys, 'frozen', False)
              else Path(__file__).resolve().parent)


def load_runtime_config():
    """Load portable-app settings without requiring an installation."""
    config_path = Path(os.environ.get('PUMPFLOW_CONFIG', SOURCE_DIR / 'pumpflow.config.json'))
    config = {}
    if config_path.is_file():
        try:
            with config_path.open('r', encoding='utf-8') as handle:
                config = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            print(f'[Server] Konfiguration konnte nicht geladen werden: {exc}')

    config_base = config_path.resolve().parent
    app_dir_value = config.get('appDirectory') or os.environ.get('PUMPFLOW_APP_DIR') or SOURCE_DIR
    app_dir = Path(app_dir_value).expanduser()
    if not app_dir.is_absolute():
        app_dir = config_base / app_dir
    data_dir_value = config.get('dataDirectory') or os.environ.get('PUMPFLOW_DATA_DIR')
    data_dir = Path(data_dir_value).expanduser() if data_dir_value else app_dir / 'data'
    if not data_dir.is_absolute():
        data_dir = app_dir / data_dir

    return {
        'app_dir': app_dir.resolve(),
        'data_dir': data_dir.resolve(),
        'bind': str(config.get('bind') or os.environ.get('PUMPFLOW_BIND') or '127.0.0.1'),
        'port': int(config.get('port') or os.environ.get('PUMPFLOW_PORT') or 8080),
        'config_path': config_path.resolve()
    }


RUNTIME_CONFIG = load_runtime_config()
BASE_DIR = str(RUNTIME_CONFIG['app_dir'])
DATA_DIR = RUNTIME_CONFIG['data_dir']

class PumpFlowHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_PUT(self):
        """Erlaubt das Schreiben von JSON-Dateien (nur .json Dateien im Projektordner)"""
        if self.path.startswith('/api/data/'):
            self._handle_data_put()
            return

        # Sicherheit: Nur .json Dateien erlauben
        path = self.translate_path(self.path)
        rel = os.path.relpath(path, BASE_DIR)

        if not path.endswith('.json'):
            self.send_error(403, 'Nur .json Dateien dürfen geschrieben werden')
            return

        # Verhindere Pfad-Traversal-Angriffe
        if rel.startswith('..'):
            self.send_error(403, 'Zugriff verweigert')
            return

        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)

        # Validiere JSON
        try:
            data = json.loads(body.decode('utf-8'))
        except json.JSONDecodeError as e:
            self.send_error(400, f'Ungültiges JSON: {e}')
            return

        # Verzeichnis erstellen falls nötig
        os.makedirs(os.path.dirname(path), exist_ok=True)

        # Datei schreiben (formatiert für Lesbarkeit)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({'ok': True, 'count': len(data) if isinstance(data, list) else 1}).encode())

    def do_GET(self):
        if self.path == '/api/runtime-config':
            payload = {
                'dataDirectory': str(DATA_DIR),
                'bind': RUNTIME_CONFIG['bind'],
                'port': RUNTIME_CONFIG['port']
            }
            self._send_json(payload)
            return
        if self.path.startswith('/api/data/'):
            self._handle_data_get()
            return
        super().do_GET()

    def do_DELETE(self):
        if not self.path.startswith('/api/data/'):
            self.send_error(404, 'Endpoint nicht gefunden')
            return
        path = self._safe_data_path()
        if path is None:
            return
        if not path.is_file():
            self.send_error(404, 'Datei nicht gefunden')
            return
        try:
            path.unlink()
            self._send_json({'ok': True})
        except OSError as exc:
            self.send_error(500, f'Datei konnte nicht gelöscht werden: {exc}')

    def _safe_data_path(self):
        relative = unquote(urlparse(self.path).path)[len('/api/data/'):]
        candidate = (DATA_DIR / relative).resolve()
        try:
            candidate.relative_to(DATA_DIR.resolve())
        except ValueError:
            self.send_error(403, 'Zugriff verweigert')
            return None
        return candidate

    def _handle_data_put(self):
        path = self._safe_data_path()
        if path is None:
            return
        try:
            content_length = int(self.headers.get('Content-Length', 0))
        except ValueError:
            self.send_error(400, 'Ungültige Dateigröße')
            return
        if content_length > 100 * 1024 * 1024:
            self.send_error(413, 'Datei ist größer als 100 MB')
            return
        body = self.rfile.read(content_length)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
            self._send_json({'ok': True, 'path': str(path.relative_to(DATA_DIR.resolve()))})
        except OSError as exc:
            self.send_error(500, f'Datei konnte nicht gespeichert werden: {exc}')

    def _handle_data_get(self):
        path = self._safe_data_path()
        if path is None:
            return
        if not path.is_file():
            self.send_error(404, 'Datei nicht gefunden')
            return
        try:
            body = path.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', self.guess_type(str(path)))
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError as exc:
            self.send_error(500, f'Datei konnte nicht gelesen werden: {exc}')

    def _send_json(self, payload):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        """CORS Preflight"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, PUT, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        super().end_headers()

    def log_message(self, format, *args):
        print(f'[Server] {self.address_string()} - {format % args}')


def run_server():
    os.chdir(BASE_DIR)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with http.server.ThreadingHTTPServer((RUNTIME_CONFIG['bind'], RUNTIME_CONFIG['port']), PumpFlowHandler) as httpd:
        print(f"Aproxi PumpFlow Server läuft auf http://{RUNTIME_CONFIG['bind']}:{RUNTIME_CONFIG['port']}")
        print(f'Projektordner: {BASE_DIR}')
        print(f'Datenordner: {DATA_DIR}')
        print('Drücke Ctrl+C zum Beenden')
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print('\nServer gestoppt.')


if __name__ == '__main__':
    run_server()
