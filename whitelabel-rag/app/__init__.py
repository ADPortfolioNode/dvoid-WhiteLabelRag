"""
WhiteLabelRAG Application Factory
"""

import os
import logging
from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO

# Initialize SocketIO
# Loopback + private home-LAN origins (network WiFi link primary,
# Deo 2026-12-23); public origins never allowed.
_LAN_ORIGINS = [r"http://127\.0\.0\.1(:\d+)?", r"http://localhost(:\d+)?",
                r"http://192\.168\.\d+\.\d+(:\d+)?",
                r"http://10\.\d+\.\d+\.\d+(:\d+)?",
                r"http://172\.(1[6-9]|2\d|3[01])\.\d+\.\d+(:\d+)?"]
socketio = SocketIO(
    cors_allowed_origins=_LAN_ORIGINS,
    async_mode='threading',
    ping_timeout=60,
    ping_interval=25,
    logger=False,
    engineio_logger=False
)

def create_app(config_name=None):
    """Create and configure the Flask application."""
    
    app = Flask(__name__)
    
    # Load and validate configuration
    from app.config import Config
    try:
        Config.validate_config()
    except ValueError as e:
        print(f"❌ Configuration Error: {e}")
        print("💡 Tip: Set GEMINI_API_KEY as an environment variable or add it to your .env file")
        raise
    
    # Configuration
    import secrets as _secrets
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or _secrets.token_urlsafe(32)
    app.config['MAX_CONTENT_LENGTH'] = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))  # 16MB
    app.config['UPLOAD_FOLDER'] = os.environ.get('UPLOAD_FOLDER', 'uploads')
    
    # Ensure upload directory exists
    upload_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), app.config['UPLOAD_FOLDER'])
    os.makedirs(upload_path, exist_ok=True)
    
    # Enable CORS. /health too: the Jarvis hub probes it from the
    # browser (possibly a 127.0.0.1 origin) and "Running" requires
    # reading the identity answer, not just any reply.
    # Network WiFi link primary (Deo 2026-12-23): API/socket CORS
    # allows loopback + private home-LAN origins only, never public.
    # /health stays readable for identity probes.
    CORS(app, resources={
        r"/api/*": {"origins": _LAN_ORIGINS},
        r"/health": {"origins": "*"},
        r"/socket.io/*": {"origins": _LAN_ORIGINS}
    })

    @app.after_request
    def _security_headers(resp):
        # Dynamic WiFi fix (Deo 2027-01-01, SBA PR #42 pattern adapted
        # to this Flask single-origin stack): HTML is never stored, so
        # a rebuild cannot serve a stale page/bundle on the LAN link.
        # The page always calls same-origin /api (relative fetch), so a
        # private-LAN origin (192.168/10/172.16-31) reaches this same
        # host — no baked/stale API URL or backend_host to ignore.
        if resp.mimetype == "text/html":
            resp.headers["Cache-Control"] = "no-store"
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        return resp

    @app.errorhandler(404)
    def _not_found(e):
        from flask import jsonify, request
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Not found — Dee has no such function. Ask Dee: what can you do?",
                            "always_infers": True,
                            "inference": "Unknown route, not a dead end. Next: ask Dee what can you do."}), 404
        return ("<h1>PocketProRoot</h1><p>Dee: that page isn't here. "
                "<a href='/'>Back to Chat with Dee</a> — one tap.</p>"), 404

    @app.errorhandler(500)
    def _server_error(e):
        from flask import jsonify, request
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Dee hit a snag — nothing faked. Ask again.",
                            "always_infers": True,
                            "inference": "Server snag named plainly. Next: ask Dee again."}), 500
        return ("<h1>PocketProRoot</h1><p>Dee hit a snag — nothing faked. "
                "<a href='/'>Back to Chat with Dee</a>.</p>"), 500
    
    # Initialize SocketIO with app
    socketio.init_app(app)
    
    # Configure logging
    log_level = getattr(logging, os.environ.get('LOG_LEVEL', 'INFO').upper())
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Register blueprints
    from app.api import api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    
    from app.main import main_bp
    app.register_blueprint(main_bp)
    
    # Register WebSocket events
    from app.websocket_events import register_websocket_events
    register_websocket_events(socketio)
    
    return app