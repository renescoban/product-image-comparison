"""
Flask-based CORS proxy server for separate deployment.
This proxies external images to bypass CORS restrictions.
"""
from flask import Flask, Response, jsonify
import requests
import os
from urllib.parse import urlparse, unquote

app = Flask(__name__)

@app.route('/proxy/<path:url>')
def cors_proxy(url):
    """Proxy external images to bypass CORS restrictions"""
    try:
        # Decode the URL
        target_url = unquote(url)

        # Validate URL
        parsed = urlparse(target_url)
        if not parsed.scheme or not parsed.netloc:
            return jsonify({"error": "Invalid URL"}), 400

        # Only allow HTTP/HTTPS URLs
        if parsed.scheme not in ['http', 'https']:
            return jsonify({"error": "Only HTTP/HTTPS URLs are allowed"}), 400

        print(f"🔄 Proxying: {target_url}")

        # Set up request with user agent to avoid blocking
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

        # Fetch the image
        response = requests.get(target_url, headers=headers, timeout=15, stream=True)

        # Check if request was successful
        response.raise_for_status()

        # Create response with proper headers
        def generate():
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    yield chunk

        return Response(
            generate(),
            status=response.status_code,
            content_type=response.headers.get('content-type', 'application/octet-stream'),
            headers={
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Cache-Control': 'public, max-age=3600'  # Cache for 1 hour
            }
        )

    except requests.exceptions.RequestException as e:
        print(f"❌ Proxy error: {e}")
        return jsonify({"error": f"Failed to fetch image: {str(e)}"}), 500
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return jsonify({"error": f"Unexpected error: {str(e)}"}), 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "cors-image-proxy"})

@app.route('/test')
def test_proxy():
    """Test endpoint to verify proxy is working"""
    return jsonify({
        "message": "CORS Image Proxy is running!",
        "usage": "/proxy/{image_url}",
        "example": "/proxy/https://example.com/image.jpg"
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
