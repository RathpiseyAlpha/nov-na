"""Local viewer for Building F: python serve.py [port]. The campus itself comes from ../design."""
import http.server, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
T = {'.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.html': 'text/html; charset=utf-8'}


class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **T}

    def translate_path(self, path):
        p = path.split('?')[0].split('#')[0].lstrip('/')
        root, rest = (os.path.join(HERE, '..', 'design'), p[7:]) if p.startswith('campus/') else (os.path.join(HERE, 'site'), p)
        full = os.path.realpath(os.path.join(root, rest))
        return full if full.startswith(os.path.realpath(root)) else os.path.join(HERE, 'none')

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8793), H).serve_forever()
