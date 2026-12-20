from flask import jsonify, render_template, request

from app.main import main_bp  # use the package blueprint; a second Blueprint here left every route unregistered (all 404)

@main_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'app': 'PocketProRoot'}), 200

@main_bp.route('/')
def home():
    """Concierge chat is the main IO; classic home stays at /classic."""
    return render_template('concierge.html')

@main_bp.route('/classic')
def classic():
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

# --- Root admin + concierge comms (transparent, allowlist, confirm) ---
def _admin():
    from app.services.root_admin import RootAdmin
    return RootAdmin()

def _comms():
    from app.services.concierge_comms import ConciergeComms
    return ConciergeComms()

@main_bp.route('/api/root/snapshot', methods=['GET'])
def root_snapshot():
    return jsonify(_admin().snapshot())

@main_bp.route('/api/root/plan', methods=['POST'])
def root_plan():
    d = request.get_json(force=True)
    try:
        return jsonify(_admin().plan_write(d['project'], d['path'], d.get('content', '')))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

@main_bp.route('/api/root/write', methods=['POST'])
def root_write():
    d = request.get_json(force=True)
    try:
        return jsonify(_admin().write(d['project'], d['path'], d.get('content', ''),
                                       confirmed=bool(d.get('confirmed'))))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

@main_bp.route('/api/root/undo', methods=['POST'])
def root_undo():
    d = request.get_json(force=True)
    try:
        return jsonify(_admin().undo(d['backup_id'], d['project'], d['path']))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

@main_bp.route('/api/root/elevation', methods=['POST'])
def root_elevation():
    d = request.get_json(force=True)
    return jsonify(_admin().elevation(d.get('action', '')))

@main_bp.route('/api/concierge/board', methods=['GET'])
def concierge_board():
    return jsonify(_comms().board())

@main_bp.route('/api/concierge/register', methods=['POST'])
def concierge_register():
    d = request.get_json(force=True)
    return jsonify(_comms().register(d['name'], d.get('port'), d.get('app')))

@main_bp.route('/api/concierge/thread', methods=['POST'])
def concierge_thread():
    d = request.get_json(force=True)
    return jsonify(_comms().open_thread(d.get('title', 'Untitled'), d.get('owner', 'PocketProRoot')))

@main_bp.route('/api/concierge/step', methods=['POST'])
def concierge_step():
    d = request.get_json(force=True)
    return jsonify(_comms().step(d['thread_id'], d['agent'], d['action'],
                                  d.get('status', 'running'), d.get('detail', '')))

@main_bp.route('/api/concierge/message', methods=['POST'])
def concierge_message():
    d = request.get_json(force=True)
    return jsonify(_comms().message(d['thread_id'], d['sender'], d['text'], d.get('to')))

@main_bp.route('/api/concierge/talk', methods=['POST'])
def concierge_talk():
    """Talk commands route plainly; every step returned for the thread."""
    d = request.get_json(force=True)
    text = str(d.get('text', '')).strip()
    comms = _comms()
    thread = comms.open_thread(text[:60] or 'Talk')
    steps = [comms.step(thread['thread_id'], 'Root concierge', f'heard: {text}', 'done')]
    low = text.lower()
    if 'snapshot' in low or 'dojo' in low or 'project' in low:
        snap = _admin().snapshot()
        steps.append(comms.step(thread['thread_id'], 'Root PM', 'dojo builds snapshot', 'done', snap['plain']))
        reply = snap['plain'] + ' ' + ', '.join(f"{p['name']} main {p['main']}" for p in snap['projects'])
    elif 'admin' in low or 'elevat' in low:
        reply = 'Root edits only allowlisted D: projects, backup first, confirm before write. Elevation is a UAC tap you approve — never silent.'
        steps.append(comms.step(thread['thread_id'], 'Root admin', 'explained safe admin', 'done'))
    else:
        reply = 'Say snapshot for dojo builds, or use Plan write below — writes need your confirm and show every step here.'
        steps.append(comms.step(thread['thread_id'], 'Root concierge', 'offered next steps', 'done'))
    comms.message(thread['thread_id'], 'Root concierge', reply)
    return jsonify({'thread_id': thread['thread_id'], 'steps': steps, 'reply': reply})
