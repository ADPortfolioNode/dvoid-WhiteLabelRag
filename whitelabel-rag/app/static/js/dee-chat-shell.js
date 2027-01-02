/* Dee chat shell — chat is all pages, the main IO and face of the app
   (Deo 2026-12-22). Every PocketProRoot page opens with Dee first;
   the page's own tools sit below her, and the concierge adds the
   function (RAG, routing, search) inside the conversation.
   Same handler typed or voice; inference visible on every reply;
   never silence. Home (native Chat with Dee card) and classic
   (its chat IS Dee, RAG her function) already carry her, so the
   shell stands down there instead of duplicating her. */
(function () {
  'use strict';
  if (document.getElementById('deeChat') || document.getElementById('chatForm') || document.getElementById('deeShell')) return;
  var style = document.createElement('style');
  style.textContent =
    '#deeShell{position:relative;z-index:1050;margin:0;padding:14px 18px;' +
    'background:linear-gradient(135deg,#050914,#0b1e2d);color:#eafff8;' +
    'border-bottom:3px solid #2ee0c4;font-family:inherit}' +
    '#deeShell h2{margin:0 0 2px;font-size:1.25rem;color:#bffcf0}' +
    '#deeShell .deeSub{color:#f0c46c;font-size:.9rem;margin-bottom:8px}' +
    '#deeShellThread{height:min(46vh,520px);min-height:180px;overflow:auto;margin:8px 0;padding:4px;display:flex;flex-direction:column;gap:8px}' +
    '#deeShellThread .deeMsg{max-width:88%;padding:10px 14px;border-radius:16px;line-height:1.45}' +
    '#deeShellThread .deeYou{align-self:flex-end;background:#0f766e;color:#fff}' +
    '#deeShellThread .deeHer{align-self:flex-start;background:rgba(255,255,255,.08);border:1px solid rgba(46,224,196,.35)}' +
    '#deeShellThread .deeChip{align-self:flex-start;font-size:.78rem;color:#f0c46c;border:1px solid rgba(240,196,108,.5);border-radius:999px;padding:2px 10px}' +
    '#deeShellThread .deeMsg{margin:6px 0;white-space:pre-wrap}' +
    '#deeShellThread .deeMsgMeta{display:block;font-size:.72rem;opacity:.75;margin-bottom:2px}' +
    '#deeShellThread .deeInference{color:#2ee0c4;border-left:3px solid #e8c15a;' +
    'padding:4px 10px;margin:4px 0 10px;font-size:.92rem}' +
    '#deeShellRow{display:flex;gap:8px;flex-wrap:wrap}' +
    '#deeShellInput{flex:1 1 240px;padding:10px;border-radius:0 14px 0 14px;' +
    'border:2px solid #2ee0c4;background:#fff;color:#111}' +
    '#deeShell button{padding:10px 16px;border-radius:0 14px 0 14px;border:0;' +
    'background:#0f766e;color:#fff;font-weight:700;cursor:pointer}' +
    '#deeShell button:disabled{opacity:.55;cursor:wait}';
  document.head.appendChild(style);

  var shell = document.createElement('section');
  shell.id = 'deeShell';
  shell.setAttribute('aria-label', 'Chat with Dee — main IO of PocketProRoot');
  shell.innerHTML =
    '<h2>◉ Chat with Dee</h2>' +
    '<div class="deeSub">DeoistHost (Dee) — face of PocketProRoot, main IO on every page. ' +
    'Talk to me here; I add the function (documents, search, PocketPro routing) inside our chat.</div>' +
    '<div id="deeShellThread" aria-live="polite">' +
    '<div class="deeMsg deeHer"><b>Dee:</b> Hey Deo — I\'m right here on this page too, main thread running. ' +
    'Ask me anything; the tools below are mine to run for you.</div></div>' +
    '<div id="deeShellRow">' +
    '<label for="deeShellInput" style="position:absolute;left:-9999px">Talk to Dee</label>' +
    '<input id="deeShellInput" placeholder="Talk to Dee — e.g. dee? · what can you do? · search …">' +
    '<button type="button" id="deeShellSend">Send</button>' +
    '<button type="button" id="deeShellVoice">🎤 Voice</button></div>';
  var ph = document.getElementById('deeShellStatic'); if (ph) ph.remove();
  document.body.insertBefore(shell, document.body.firstChild);

  var thread = document.getElementById('deeShellThread');
  var input = document.getElementById('deeShellInput');
  var btn = document.getElementById('deeShellSend');
  function add(text, cls) {
    var d = document.createElement('div');
    d.className = cls || 'deeMsg';
    /* Thread scrolls over time (Deo 2026-12-31): fixed label +
       timestamp set once at append, never relabelled later. */
    var label = /deeYou/.test(d.className) ? 'You' : 'Dee';
    var when = new Date();
    d.dataset.label = label; d.dataset.time = when.toISOString();
    var meta = document.createElement('span');
    meta.className = 'deeMsgMeta';
    meta.textContent = label + ' \u00b7 ' +
      when.toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'});
    d.appendChild(meta);
    d.appendChild(document.createTextNode(text));
    thread.appendChild(d);
    thread.scrollTop = thread.scrollHeight;
    return d;
  }
  async function send(text) {
    text = (text || '').trim();
    if (!text) return;
    add('You: ' + text, 'deeMsg deeYou');
    var pending = add('Dee is thinking…', 'deeMsg deeHer');
    btn.disabled = true;
    var ctl = ('AbortController' in window) ? new AbortController() : null;
    var timer = ctl ? setTimeout(function () { ctl.abort(); }, 90000) : null;
    try {
      var r = await fetch('/api/concierge/talk', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: text, page: location.pathname }),
        signal: ctl ? ctl.signal : undefined
      });
      var data = await r.json();
      pending.remove();
      var reply = data.reply || 'I heard you, Deo — say a little more and I will carry it.';
      if (data.inference && reply.indexOf(data.inference) !== -1)
        reply = reply.replace(data.inference, '').trim();
      add('Dee: ' + reply, 'deeMsg deeHer');
      if (data.provider || (data.llm_trace||[]).length) add((data.provider ? 'answered via ' + data.provider : 'llm trace') + ((data.llm_trace||[]).length ? ' · ' + data.llm_trace.map(function(t){return t.provider+': '+t.outcome;}).join(' → ') : ''), 'deeChip');
      if (data.inference) add(data.inference, 'deeInference');
    } catch (e) {
      pending.remove();
      add('DeoistHost (Dee): I am here, Deo — that ask did not reach me cleanly (' +
        (e && e.name === 'AbortError' ? 'timed out waiting' : 'connection snag') +
        '), so nothing ran and nothing was faked.');
      add('I infer you still want it carried: tap Send again, or say what can you do and I will route it plainly.',
        'deeInference');
    } finally {
      if (timer) clearTimeout(timer);
      btn.disabled = false;
      input.focus();
    }
  }
  btn.addEventListener('click', function () { var v = input.value; input.value = ''; send(v); });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { e.preventDefault(); var v = input.value; input.value = ''; send(v); }
  });
  document.getElementById('deeShellVoice').addEventListener('click', function () {
    var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      add('DeoistHost (Dee): voice is not supported in this browser — type to me here, same handler, same Dee.');
      add('I infer you wanted hands-free: typing above reaches me exactly the same way.', 'deeInference');
      input.focus();
      return;
    }
    var rec = new SR();
    rec.lang = 'en-US'; rec.interimResults = true; rec.continuous = false;
    var voiceSent = false;
    rec.onresult = function (ev) {
      var interim = '', finalText = '';
      for (var i = ev.resultIndex; i < ev.results.length; i++) {
        if (ev.results[i].isFinal) finalText += ev.results[i][0].transcript;
        else interim += ev.results[i][0].transcript;
      }
      if (interim && !finalText) input.value = interim.trim();  // partials display, never send
      if (finalText.trim() && !voiceSent) { voiceSent = true; input.value = ''; send(finalText.trim()); }
    };
    rec.onerror = function () { add('DeoistHost (Dee): I could not hear that cleanly — type it and I will carry it.'); };
    rec.start();
    add('Dee listening…');
  });
  window.deeShellSend = send;
})();
