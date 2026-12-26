"""Local server for the app: python tools/serve.py 8795"""
import functools, http.server, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.json': 'application/json'}
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()
    def log_message(self, *a): pass
class S(http.server.ThreadingHTTPServer): request_queue_size = 128      # the usual 5 waiting connections are too few when several pages open at once: some files then fail
S(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8795), functools.partial(H, directory=ROOT)).serve_forever()
