#!/usr/bin/env python3
"""
WhiteLabelRAG Application Entry Point
"""

# NOTE: no eventlet monkey patch here. The app's SocketIO runs in
# threading mode (see app/__init__.py) and production serves it with
# gunicorn's threaded worker. eventlet.monkey_patch() rewires the
# standard library for greenlets and deadlocks real threads, so it
# must not run in this process. (gunicorn 26 also removed the
# eventlet worker entirely, so --worker-class eventlet no longer
# exists; see docker-entrypoint.sh.)

import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

def check_environment():
    """Report LLM provider configuration; never block boot.

    Dee must boot and show honest no-key status, and any rung
    (Gemini/Google alias, Groq, Ollama) counts as configured.
    """
    configured = []
    if os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY'):
        configured.append('gemini')
    if os.environ.get('GROQ_API_KEY'):
        configured.append('groq')
    if os.environ.get('OLLAMA_ENABLED', '').lower() in ('1', 'true', 'yes'):
        configured.append('ollama')
    if configured:
        print("LLM provider configured: " + ", ".join(configured))
    else:
        print("No LLM provider key set yet - Dee will show honest setup status.")
        print("Set GEMINI_API_KEY, GOOGLE_API_KEY, or GROQ_API_KEY in .env")
    return True

# Create app instance for Gunicorn
def create_application():
    """Create application instance for Gunicorn."""
    check_environment()
    
    from app import create_app
    return create_app()

# For Gunicorn
app = create_application()

if __name__ == '__main__':
    print("🚀 Starting WhiteLabelRAG...")
    print()
    
    # Check environment variables
    if not check_environment():
        sys.exit(1)
    
    try:
        from app import socketio
        
        # Development server
        port = int(os.environ.get('PORT', 5000))
        debug = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
        
        lan = os.environ.get('LAN_IP', '')
        if not lan:
            try:
                import socket
                _s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                _s.connect(('8.8.8.8', 80)); lan = _s.getsockname()[0]; _s.close()
                if lan.startswith(('127.', '169.254.')):
                    lan = ''
            except Exception:
                lan = ''
        if lan:
            print(f"📱 Network (WiFi, open from your phone): http://{lan}:{port}/")
            print("   Anyone on the same WiFi can open that link too — only use it on a network you trust.")
        else:
            print("📱 Network link: not available (no LAN IP detected; set LAN_IP to force).")
        print(f"🌐 Local: http://127.0.0.1:{port}/")
        print(f"🔧 Debug mode: {debug}")
        print("🛑 Press Ctrl+C to stop the server")
        print()
        
        # Add signal handling for graceful shutdown
        import signal
        
        def signal_handler(sig, frame):
            print("\n🛑 Shutting down gracefully...")
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        socketio.run(
            app,
            host='0.0.0.0',  # WiFi link must reach it; never 127.0.0.1-only
            port=port,
            debug=debug,
            use_reloader=False,
            log_output=True,
            # Werkzeug 3.x refuses to serve when stdin is not a TTY unless
            # this is set (same guard already fixed in run_stable.py).
            # Without it, `python run.py` fails to start at all when launched
            # backgrounded or from a non-terminal (e.g. an IDE run config).
            allow_unsafe_werkzeug=True
        )
        
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
        sys.exit(0)
    except ValueError as e:
        print(f"❌ Configuration Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Startup Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)