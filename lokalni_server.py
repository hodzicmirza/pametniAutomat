import http.server
import socketserver
import json

PORT = 8080
DIRECTORY = "web"

class MockAPIHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_GET(self):
        if self.path == '/api/stanje':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            mock_data = {
                "prihod_danas": 24.50,
                "proizvodi": [
                    {"id": 1, "naziv": "cokolada", "cijena": 2.00, "stanje": 5},
                    {"id": 2, "naziv": "kolacic", "cijena": 1.00, "stanje": 8},
                    {"id": 3, "naziv": "cips", "cijena": 1.50, "stanje": 3}
                ],
                "transakcije": [
                    {"timestamp": "2026-06-15 10:30:00", "proizvod": "cokolada", "iznos": 2.00},
                    {"timestamp": "2026-06-15 10:45:00", "proizvod": "kolacic", "iznos": 1.00}
                ]
            }
            self.wfile.write(json.dumps(mock_data).encode('utf-8'))
        elif self.path == '/api/refill':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "message": "Zalihe su dopunjene!"}).encode('utf-8'))
        else:
            # serve static files
            super().do_GET()

    def do_POST(self):
        if self.path == '/api/proizvodi/dopuni':
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))
                product_id = data.get('id')
                # Ovdje bi logika inače ažurirala JSON bazu na max (npr. 10)
                print(f"Server primio zahtjev za dopunu proizvoda ID: {product_id} do max (10 kom)!")

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "message": "Proizvod dopunjen do max stanja!"}).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    with socketserver.TCPServer(("", PORT), MockAPIHandler) as httpd:
        print("==============================================")
        print(f" Lokalni server pokrenut!")
        print(f" Frontend možeš vidjeti na: http://localhost:{PORT}")
        print(" Pritisni CTRL+C za gašenje.")
        print("==============================================")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        httpd.server_close()
