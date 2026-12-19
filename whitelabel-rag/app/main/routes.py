from flask import jsonify, render_template

from app.main import main_bp  # use the package blueprint; a second Blueprint here left every route unregistered (all 404)
from app.services.wifi_link import detect_lan_ip

@main_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'app': 'PocketProRoot'}), 200

@main_bp.route('/api/wifi-link', methods=['GET'])
def wifi_link():
    """This computer's LAN address for the clickable WiFi phone links.

    start.sh detects the host address and passes it in as
    POCKETPROOT_LAN_IP (the container cannot see the host WiFi).
    lan_ip is null when no usable address is known — the UI then
    shows the plain fallback, never an invented address. The Jarvis
    hub uses the same address for every running build's WiFi link.
    """
    return jsonify({'app': 'PocketProRoot', 'lan_ip': detect_lan_ip()}), 200

@main_bp.route('/')
def home():
    return render_template('index.html')

@main_bp.route('/chat')
def chat():
    return render_template('ui-components.html')

@main_bp.route('/assistants')
def assistants():
    return render_template('industry-standard-components.html')

@main_bp.route('/jarvis')
def jarvis():
    """Jarvis camera/audio talk interface, wired to POST /api/query."""
    return render_template('jarvis.html')
