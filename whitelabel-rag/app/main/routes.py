from flask import jsonify, render_template, request

from app.main import main_bp  # use the package blueprint; a second Blueprint here left every route unregistered (all 404)

# chr(10), never a backslash-n literal in a string: Deo's local copy
# twice arrived with that escape converted to a real newline inside
# the progress f-string (routes.py:329 SyntaxError, 2026-12-23/24,
# main blob c3d8bbd2 clean). chr(10) cannot be converted that way.
NL = chr(10)

def _sse(event, payload):
    import json as _json
    return 'event: ' + event + NL + 'data: ' + _json.dumps(payload) + NL + NL

@main_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'app': 'PocketProRoot'}), 200

@main_bp.route('/')
def home():
    """DeoistHost (Dee) chat is the main IO; classic home stays at /classic."""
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

# --- Root admin + DeoistHost (Dee) comms (transparent, allowlist, confirm) ---
def _admin():
    from app.services.root_admin import RootAdmin
    return RootAdmin()

def _comms():
    from app.services.concierge_comms import ConciergeComms
    return ConciergeComms()

_ORCH = None
def _orch():
    global _ORCH
    if _ORCH is None:
        from app.services.concierge_orchestrator import Orchestrator
        _ORCH = Orchestrator(_admin(), _comms())
    return _ORCH

def _init_scan():
    from app.services.dee_init_scan import DeeInitScan
    return DeeInitScan(_admin())

@main_bp.route('/api/concierge/init-scan/status', methods=['GET'])
def dee_init_scan_status():
    return jsonify(_init_scan().prompt())

@main_bp.route('/api/concierge/init-scan', methods=['POST'])
def dee_init_scan_run():
    d = request.get_json(silent=True) or {}
    try:
        return jsonify(_init_scan().scan(confirmed=bool(d.get('confirmed'))))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

def _profile():
    from app.services.dee_profile import DeeProfile
    return DeeProfile(_admin())

def _emotion():
    from app.services.dee_emotion import DeeEmotion
    return DeeEmotion(_admin())

@main_bp.route('/api/concierge/profile', methods=['GET'])
def dee_profile_get():
    return jsonify(_profile().prompt())

@main_bp.route('/api/concierge/profile', methods=['POST'])
def dee_profile_save():
    d = request.get_json(silent=True) or {}
    try:
        return jsonify(_profile().save(d.get('birthday'), d.get('blood_type'), skip=bool(d.get('skip'))))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 400

@main_bp.route('/api/concierge/emotion', methods=['GET', 'POST'])
def dee_emotion():
    if request.method == 'POST':
        d = request.get_json(silent=True) or {}
        if 'enabled' in d:
            return jsonify(_emotion().set_enabled(bool(d['enabled'])))
        return jsonify(_emotion().analyze(d.get('text', '')))
    return jsonify({'enabled': _emotion().enabled()})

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

@main_bp.route('/api/root/delete', methods=['POST'])
def root_delete():
    d = request.get_json(force=True)
    try:
        return jsonify(_admin().delete(d['project'], d['path'],
                                       confirmed=bool(d.get('confirmed'))))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

@main_bp.route('/api/root/fill-document', methods=['POST'])
def root_fill_document():
    """Dee searches online and fills an allowlisted document.
    Unconfirmed returns search evidence + preview + plan; confirmed
    writes with backup/ledger/undo. Inference on every reply."""
    d = request.get_json(force=True, silent=True) or {}
    orch = _orch()
    task = orch.new_task(f"fill {d.get('path', '')} from search {d.get('query', '')}")
    return jsonify(orch.fill_document_from_search(
        task, d.get('query', ''), d.get('project', 'PocketProRoot'),
        d.get('path', ''), confirmed=bool(d.get('confirmed'))))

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
    return jsonify(_comms().register(d['name'], d.get('port'), d.get('app'),
                                      d.get('base_url'), d.get('capabilities')))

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

@main_bp.route('/api/concierge/report', methods=['POST'])
def concierge_report():
    """Dee OS: agents/apps/users report TO Dee. Redundancy boils
    down to one answer in Dee's identity only; attribution internal."""
    d = request.get_json(force=True, silent=True) or {}
    reports = d.get('reports') or []
    if not reports:
        return jsonify({'ok': False, 'error': 'reports required'}), 400
    task = _orch().report_to_dee(reports, title=str(d.get('title', 'reports')))
    return jsonify({'reply': task['reply'], 'app': task['app'],
                    'identity': task.get('identity'),
                    'one_answer': True, 'status': task['status'],
                    'always_infers': True,
                    'inference': task.get('inference', ''),
                    'next_step': task.get('next_step', ''),
                    'internal': task.get('dee_os', {})})

@main_bp.route('/api/concierge/talk', methods=['POST'])
def concierge_talk():
    """Talk commands route plainly; every step returned for the thread."""
    d = request.get_json(force=True, silent=True) or {}
    text = str(d.get('text', '')).strip()
    if not text:
        # Silent wrong-key acceptance hides regressions (Denise
        # 10-question): a mis-wired client gets a plain 400.
        return jsonify({'ok': False, 'error': 'text required'}), 400
    comms = _comms()
    thread = comms.open_thread(text[:60] or 'Talk')
    steps = [comms.step(thread['thread_id'], 'DeoistHost (Dee)', f'heard: {text}', 'done')]
    low = text.lower()
    if low.startswith(('search ', 'search internet', 'google ', 'ask ', 'tell ')) or \
       any(w in low for w in ('flip', 'lottery', 'rss', 'recruiter', 'grant')) or ('scan' in low and 'init' not in low) or low.startswith(('start ', 'launch ', 'open ', 'add ', 'create ', 'edit ', 'delete ', 'remove ', 'fill ', 'undo ', 'confirm ')):
        task = _orch().ask(text)
        reply, emo = _emotion().adapt(text, task['reply'])
        return jsonify({'emotion': emo, 'thread_id': task['thread_id'], 'task_id': task['task_id'],
                        'steps': task['steps'], 'reply': reply, 'app': task['app'],
                        'progress': task['progress'], 'status': task['status'],
                        'always_infers': task.get('always_infers', True),
                        'inference': task.get('inference', ''), 'provider': task.get('provider'), 'llm_trace': task.get('llm_trace', []), 'next_step': task.get('next_step', 'tell me one goal')})
    if 'init' in low and 'scan' in low:
        ask = _init_scan().prompt()
        reply = ask['plain']
        steps.append(comms.step(thread['thread_id'], 'DeoistHost (Dee)', 'asked to run init Dee scan', 'done'))
    elif 'snapshot' in low or 'dojo' in low or 'project' in low:
        snap = _admin().snapshot()
        steps.append(comms.step(thread['thread_id'], 'Root PM', 'dojo builds snapshot', 'done', snap['plain']))
        reply = snap['plain'] + ' ' + ', '.join(f"{p['name']} main {p['main']}" for p in snap['projects'])
    elif 'admin' in low or 'elevat' in low:
        reply = 'Dee edits only allowlisted D: projects, backup first, confirm before write. Elevation is a UAC tap you approve — never silent.'
        steps.append(comms.step(thread['thread_id'], 'Root admin', 'explained safe admin', 'done'))
    else:
        # General conversation is Dee's main IO: route it through the
        # orchestrator/LLM chain, never a canned snapshot reply.
        task = _orch().ask(text)
        reply, emo = _emotion().adapt(text, task['reply'])
        return jsonify({'emotion': emo, 'thread_id': task['thread_id'], 'task_id': task['task_id'],
                        'steps': task['steps'], 'reply': reply, 'app': task['app'],
                        'progress': task['progress'], 'status': task['status'],
                        'always_infers': task.get('always_infers', True),
                        'inference': task.get('inference', ''), 'provider': task.get('provider'), 'llm_trace': task.get('llm_trace', []), 'next_step': task.get('next_step', 'tell me one goal')})
    from app.services.concierge_orchestrator import infer_next, next_step_for
    inference = infer_next(text, reply=reply)
    comms.message(thread['thread_id'], 'DeoistHost (Dee)', reply)
    reply, emo = _emotion().adapt(text, reply)
    return jsonify({'emotion': emo, 'thread_id': thread['thread_id'], 'steps': steps,
                    'reply': reply, 'app': 'DeoistHost (Dee)',
                    'page': d.get('page', '/'),
                    'always_infers': True, 'inference': inference,
                    'next_step': next_step_for(text, reply=reply)})

# --- DeoistHost (Dee) orchestrator: routing, timeline, files, run, search ---
@main_bp.route('/api/concierge/capabilities', methods=['GET'])
def concierge_capabilities():
    from app.services.concierge_orchestrator import ROOT_CAPABILITIES, CAPABILITY_ROUTES
    registered = _comms().board()['concierges']
    return jsonify({'app': 'PocketProRoot', 'host': 'DeoistHost', 'host_short': 'Dee',
                    'host_label': 'DeoistHost (Dee)', 'capabilities': ROOT_CAPABILITIES,
                    'routes': {a: list(w) for a, w in CAPABILITY_ROUTES},
                    'registered': registered,
                    'registered_count': len(registered),
                    'plain': (f"{len(registered)} PocketPro app(s) registered "
                              "with Dee right now." if registered else
                              "No PocketPro app is registered with Dee "
                              "right now — routes are named, none answering "
                              "this minute.")})

@main_bp.route('/api/concierge/self', methods=['GET'])
def concierge_self():
    """Dee IS PocketProRoot: her instructions + self-map of her
    system files, dynamic counts, secrets never read."""
    from app.services.dee_self import analyse_build, self_map, self_status
    return jsonify({'app': 'PocketProRoot', 'identity': 'DeoistHost (Dee)',
                    'instructions': self_status(), 'self_map': self_map(),
                    'self_analysis': analyse_build()})

@main_bp.route('/api/concierge/pillars', methods=['GET'])
def concierge_pillars():
    from app.services.design_pillars import pillars_payload
    return jsonify(pillars_payload())

@main_bp.route('/api/concierge/dashboard', methods=['GET'])
def concierge_dashboard():
    from app.services.app_dashboard import dashboard
    from app.services.concierge_orchestrator import _auth_http, _http_json
    from app.services.single_auth import DeeApiClient
    return jsonify(dashboard(http=lambda u: _http_json(u, timeout=1),
                             registered=_comms().state.get('concierges', {}),
                             auth_client=DeeApiClient(
                                 http=lambda u, pl=None, headers=None:
                                 _auth_http(u, pl, headers, timeout=1))))

# --- PocketPro single auth: Root verifier + status/rotate (Deo 2026-12-22) ---
def _single_auth():
    from app.services.single_auth import SingleAuth
    return SingleAuth()

def _loopback_only():
    import ipaddress
    try:
        return ipaddress.ip_address(request.remote_addr or '').is_loopback
    except ValueError:
        return False

@main_bp.route('/api/concierge/auth-status', methods=['GET'])
def concierge_auth_status():
    """Verifier contract other PocketPros adopt next-touch. Header only."""
    from app.services.single_auth import HEADER
    token = request.headers.get(HEADER, '')
    if not token and request.headers.get('Authorization', '').startswith('Bearer '):
        token = request.headers['Authorization'][7:]
    ok, why = _single_auth().verify(token, app='PocketProRoot')
    return jsonify({'app': 'PocketProRoot',
                    'single_auth': 'accepted' if ok else 'rejected',
                    'plain': ('Single auth accepted — Dee may access '
                              'PocketProRoot via API.' if ok else
                              f'Single auth rejected plainly: {why}.')}), (200 if ok else 401)

@main_bp.route('/api/concierge/single-auth/status', methods=['GET'])
def single_auth_status():
    return jsonify({'app': 'PocketProRoot', **_single_auth().status()})

@main_bp.route('/api/concierge/single-auth/rotate', methods=['POST'])
def single_auth_rotate():
    if not _loopback_only():
        return jsonify({'ok': False, 'plain': 'Rotation is loopback-only.'}), 403
    d = request.get_json(silent=True) or {}
    if not d.get('confirmed'):
        return jsonify({'ok': False, 'plain': 'Confirm rotation first — '
                        'old sessions stop verifying.'}), 400
    return jsonify(_single_auth().rotate())

@main_bp.route('/api/concierge/ask', methods=['POST'])
def concierge_ask():
    """Adapter contract endpoint (Root is the reference adapter) + routing entry."""
    d = request.get_json(force=True, silent=True) or {}
    if not str(d.get('text', '')).strip():
        return jsonify({'ok': False, 'error': 'text required'}), 400
    try:
        task = _orch().ask(d.get('text', ''))
    except Exception as exc:  # Dee never answers with silence/500 HTML
        from app.services.concierge_orchestrator import infer_next
        reply = ("I'm here, Deo — I hit a snag (" + type(exc).__name__ +
                 "), nothing faked. Ask me again.")
        task = {'reply': reply + NL + NL + infer_next(d.get('text', ''), ok=False),
                'app': 'DeoistHost (Dee)', 'status': 'blocked', 'progress': 0,
                'steps': [], 'always_infers': True,
                'inference': infer_next(d.get('text', ''), ok=False)}
    return jsonify(task)

@main_bp.route('/api/concierge/task', methods=['POST'])
def concierge_task():
    d = request.get_json(force=True, silent=True) or {}
    if not str(d.get('text', '')).strip():
        return jsonify({'ok': False, 'error': 'text required'}), 400
    return jsonify(_orch().ask(d.get('text', '')))

@main_bp.route('/api/concierge/task/<task_id>', methods=['GET'])
def concierge_task_get(task_id):
    task = _orch().tasks.get(task_id)
    return (jsonify(task), 200) if task else (jsonify({'ok': False, 'error': 'no such task'}), 404)

@main_bp.route('/api/concierge/task/<task_id>/events', methods=['GET'])
def concierge_task_events(task_id):
    """SSE timeline: step events with progress, then done. Poll fallback: GET task."""
    import json as _json, time as _time
    from flask import Response
    def gen():
        seen = 0
        for _ in range(120):
            task = _orch().tasks.get(task_id)
            if not task:
                yield _sse('error', {'error': 'no such task'}); return
            for s in task['steps'][seen:]:
                yield _sse('step', s)
            seen = len(task['steps'])
            yield _sse('progress', {
                'progress': task['progress'], 'status': task['status'],
                'always_infers': task.get('always_infers', True),
                'inference': task.get('inference', ''),
                'next_step': task.get('next_step', 'tell me one goal')})
            if task['status'] in ('done', 'blocked'):
                yield _sse('done', task); return
            _time.sleep(0.5)
    return Response(gen(), mimetype='text/event-stream')

@main_bp.route('/api/root/list', methods=['POST'])
def root_list():
    d = request.get_json(force=True)
    try:
        return jsonify(_orch().list_files(d['project'], d.get('path', '.')))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

@main_bp.route('/api/root/read', methods=['POST'])
def root_read():
    d = request.get_json(force=True)
    try:
        return jsonify(_orch().read_file(d['project'], d['path']))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

@main_bp.route('/api/root/run', methods=['POST'])
def root_run():
    d = request.get_json(force=True)
    orch = _orch()
    task = orch.new_task(f"run {d.get('command')} in {d.get('project')}")
    try:
        return jsonify(orch.run(task, d['project'], d.get('command')))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

@main_bp.route('/api/concierge/search', methods=['POST'])
def concierge_search():
    d = request.get_json(force=True)
    orch = _orch()
    task = orch.new_task(f"search {d.get('query', '')}")
    return jsonify(orch.search(task, d.get('query', ''), d.get('region', 'US'), d.get('timeframe', 'today 12-m')))

@main_bp.route('/api/concierge/start', methods=['POST'])
def concierge_start():
    d = request.get_json(force=True)
    try:
        return jsonify(_orch().start_app(d.get('app', ''), confirmed=bool(d.get('confirmed'))))
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 403

@main_bp.route('/api/concierge/scan', methods=['POST'])
def concierge_scan():
    f = request.files.get('file')
    if not f or not f.filename:
        return jsonify({'ok': False, 'error': 'No file picked. Use camera or file pick.'}), 400
    return jsonify(_orch().scan_ingest(f.filename, f.read(),
                                        confirmed=request.form.get('confirmed') == 'true'))
