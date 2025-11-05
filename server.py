#!/usr/bin/env python3
"""
Simple HTTP server with CORS proxy to serve the image comparison tool.
This allows loading external images that have CORS restrictions.
"""
import http.server
import socketserver
import os
import webbrowser
import urllib.request
import urllib.parse
from urllib.parse import unquote, urlparse
import json

PORT = 8000

class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Add CORS headers to allow cross-origin requests
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'X-Requested-With')
        super().end_headers()

    def do_GET(self):
        # Handle CORS proxy requests
        if self.path.startswith('/proxy/'):
            self.handle_cors_proxy()
        else:
            # Serve static files normally
            super().do_GET()

    def handle_cors_proxy(self):
        """Proxy external images to bypass CORS restrictions"""
        try:
            # Extract the target URL from the path
            target_url = self.path[7:]  # Remove '/proxy/' prefix
            target_url = urllib.parse.unquote(target_url)

            # Validate URL
            parsed = urlparse(target_url)
            if not parsed.scheme or not parsed.netloc:
                self.send_error(400, "Invalid URL")
                return

            # Only allow HTTP/HTTPS URLs
            if parsed.scheme not in ['http', 'https']:
                self.send_error(400, "Only HTTP/HTTPS URLs are allowed")
                return

            print(f"🔄 Proxying: {target_url}")

            # Set up request with user agent to avoid blocking
            req = urllib.request.Request(
                target_url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
            )

            # Fetch the image
            with urllib.request.urlopen(req, timeout=10) as response:
                content_type = response.headers.get('content-type', 'application/octet-stream')

                # Send response headers
                self.send_response(200)
                self.send_header('Content-Type', content_type)
                self.send_header('Cache-Control', 'public, max-age=3600')  # Cache for 1 hour
                self.end_headers()

                # Stream the content
                while True:
                    data = response.read(8192)
                    if not data:
                        break
                    self.wfile.write(data)

        except Exception as e:
            print(f"❌ Proxy error: {e}")
            self.send_error(500, f"Proxy error: {str(e)}")

    def log_message(self, format, *args):
        # Only log errors and proxy requests, not every static file request
        if "404" in format or "error" in format.lower() or "proxy" in format.lower():
            super().log_message(format, *args)

def run_server():
    """Run the HTTP server"""
    os.chdir('.')  # Serve from current directory

    with socketserver.TCPServer(("", PORT), CustomHTTPRequestHandler) as httpd:
        print(f"🚀 Server running at http://localhost:{PORT}")
        print("📁 Serving files from:", os.getcwd())
        print("🌐 Open your browser to: http://localhost:8000/index.html")
        print("❌ Press Ctrl+C to stop the server")

        # Auto-open browser
        try:
            webbrowser.open(f"http://localhost:{PORT}/index.html")
        except:
            pass  # Ignore if browser can't be opened

        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 Server stopped")
            httpd.shutdown()

if __name__ == "__main__":
    run_server()
