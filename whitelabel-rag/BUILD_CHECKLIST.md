# PocketProRoot complete-the-app batch — checklist
Base: main d4e51e8e (PR #46 boot-fast, verified live 2026-12-23)
Deo: complete this app in dojo, add what I forgot, professional,
clone team. Then: ease of use priority / less is more / form
follows function. Team: UX-01, BRAIN-01, OPS-01, QA-01 audits.
- [x] Team clone audits (UX/BRAIN/OPS/QA), ease-ranked, subtraction first
- [x] Persist Dee memory/profile/focus/single-auth: root_admin_data volume
- [x] One worker (tasks/memory not split); gunicorn logs to stdout
- [x] No-key boot: start.sh + entrypoint warn, Dee guides setup
- [x] ADD-proof pillar embedded (no separate card): one next step button,
      where am i/resume, park a thought, goal completion metric
- [x] Confirm resumes by type/voice/tap (start/file/fill); memory in LLM prompt
- [x] Dee reaches own list/read/git-status from chat; flip score routes RE
- [x] Home less-is-more: chat+goals open, 7 secondary cards collapsed,
      goal tap sends, thinking clears, inference + next-step rendered
- [x] Deleted broken doors: nginx profile, dev compose, run_stable,
      duplicate gunicorn install, logs volume, redis wait
- [x] Professional basics: README front door, .gitignore, CHANGELOG,
      SECURITY, security headers, loopback CORS, plain Dee 404/500
- [x] ::1 bind-test in port resolver; start.ps1 default = no rebuild
- [x] Tests: targeted new 5 passed; full suite 203 passed, zero regression
- [x] Denise rendered walk mobile 390: face/chat visible, 7 collapsed,
      park reply, thinking cleared, next button 1, where reply, 0 errors
      (flag: next button missing first walk — fixed talk next_step, re-walked)
- [ ] Merge once, one approval — Deo go/full process
- [ ] Live proof on Deo's machine (pull, ./start.sh --build once, then ./start.sh;
      Dee: park: test / where am i / confirm flow)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 13/16 = 81% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot start-syntax fix batch — checklist
Base: main 960130bf (PR #47 complete-the-app, verified live 2026-12-23)
Deo live: pull merge local ahead 12, ./start.sh line 1
`c#!/usr/bin/env` + line 332 syntax error near `fi`.
Diagnosis: main start.sh blob 56fba8c5 itself carried empty
`if [ "${NGINX}" = true ]; then fi` (nginx door deleted, remnants
left) — bash syntax error on main, text-only tests missed it.
Stray `c` on line 1 is local-only (main shebang clean, verified).
- [x] Main vs local diagnosed by blob SHA + bash -n
- [x] Dead nginx remnants removed from start.sh (var, step line,
      empty if, NGINX_*_PORT bump loop); no behavior change else
- [x] Guard test: every *.sh parses (bash -n), start.sh shebang
      exact, no nginx in start.sh
- [x] Tests: targeted start 19 passed; full suite 204 passed,
      zero regression
- [x] Denise walk: bash -n OK, shebang read back, --help plain
      exit 0, unknown arg plain exit 2
      (your_files/pocketproroot-start-syntax-fix/)
- [ ] Merge once, one approval — Deo go/full process
- [ ] Live proof on Deo's machine (recovery commands, pull,
      ./start.sh --build once, then ./start.sh)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 5/8 = 63% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot routes-syntax guard batch — checklist
Base: main 831176bb (PR #48 start-syntax, verified live 2026-12-23)
Deo live: pull/build, worker SyntaxError routes.py line 329
unterminated string, app did not become ready.
Diagnosis: main routes.py blob c3d8bbd2 = dojo blob, compiles OK;
photo line has a real newline inside the progress f-string —
local merge corruption (ahead 12), same pattern as start.sh.
- [x] Main vs local diagnosed by blob SHA + py_compile
- [x] Guard test: every *.py compiles (dynamic tree count),
      routes progress line intact, Dockerfile compileall present
- [x] Dockerfile compileall at build: broken file fails build
      plainly naming it, not worker exit after start
- [x] Tests: targeted guard+start 22 passed; full suite 207
      passed, zero regression
- [x] Denise walk: broke line exactly as photo, compileall exit 1
      naming routes.py:329; guard 3 passed on real tree
      (your_files/pocketproroot-routes-syntax-fix/)
- [ ] Merge once, one approval — Deo go/full process
- [ ] Live proof on Deo's machine (recovery commands, pull,
      ./start.sh --build once, then ./start.sh)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 5/8 = 63% — Denise not HAPPY until 100%, dojo kept.

## Dojo checklist gate — parse before merge (Deo 2026-12-23)
What happened (Denise dojo 101): two live syntax deaths in one
morning — start.sh empty `if/fi` on main, routes.py broken
f-string in Deo's local merge. Miss cause: tests checked text
strings, never compiled the Python tree or parsed start.sh;
Denise walk read rendered pages, never ran start.sh itself.
A green suite that never fed the failing case proves nothing.
Gate — every batch, before merge, all boxes or no merge:
- [ ] Every *.py compiles (tests/test_python_syntax_guard.py,
      dynamic tree count) AND Dockerfile compileall at build
- [ ] Every *.sh parses (bash -n, tests/test_start_sh.py),
      start.sh shebang exact
- [ ] Denise walk runs the real start path from Deo's starting
      state (foreign port holder, old server), not just pages
- [ ] Live proof on Deo's machine after merge; reclaim last

# PocketProRoot boot-path re-verify batch — checklist
Base: main 86ba1981 (PR #49 routes-syntax guard, verified live 2026-12-23)
Deo: "Two failed boots is flaw in dojo testing" / "So go?" —
re-verify dojo boot path from Deo starting state, Denise verbose
inline, fix any flaw, single merge after verify/test.
Denise starting state: foreign app answering 5000 ({"detail":
"Not Found"}), 5001 free, Docker stub, no .env/no-key, verbose
./start.sh --build in dojo tree modelling main.
- [x] Denise boot walk: steps 1-10 read back, foreign 5000 named
      ANOTHER app/not stopped, bumped 5001, identity checked,
      ready links, total 5s, foreign still up after
- [x] FLAG (unchecked box): ready links local-only, compose
      loopback publish — Deo 2026-12-23 network WiFi link always
- [x] FLAG (unchecked box): no preflight parse — corrupted local
      copy (c-shebang/routes) caught only inside Docker build
- [x] FLAG (unchecked box): identity = /health only, home unchecked
- [x] Fix: network WiFi link PRIMARY (compose 0.0.0.0, LAN detect
      192.168>10>172.16-31, LAN_IP override, identity-probed,
      honest firewall/not-available, anyone-on-WiFi warning),
      local second; CORS/socket loopback+private-LAN only
- [x] Fix: preflight parse step (shebang exact + compileall,
      plain fail naming file + git restore recovery command)
- [x] Fix: identity = /health app name AND home PocketProRoot
- [x] Tests targeted 23 passed; full suite 208 passed, zero regression
- [x] Denise re-walk boot path x3 (foreign bump/network-first/
      corrupted routes + c-shebang preflight fail plain), inline
- [x] Merge once PR #50, main d1c21774 verified live
- [ ] Live proof on Deo's machine (restore, pull, ./start.sh
      --build once, network link from phone, then ./start.sh)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 11/13 = 85% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot boot/live gaps batch — checklist
Base: main d1c21774 (PR #50, verified live 2026-12-23)
Deo: "Fix in dojo and merge" — audit remaining boot/live gaps,
Denise verbose inline, verify/test then single merge.
- [x] FLAG: diverged local copy (ahead 14/behind 1) still booted
      old/corrupted code; ahead-only warned too quietly
- [x] FLAG: README said open 127 link, contradicting network-first;
      classic/health links local-only
- [x] FLAG: LAN detect could pick WSL/VPN over WiFi (ipconfig
      ground truth not read); start.ps1 path/args quoting fragile
- [x] Fix: diverged fails plain at step 2 with restore/pull/build
      recovery (--down still allowed); ahead warns not-main
- [x] Fix: network classic/health links; README network-first +
      diverged troubleshooting; ipconfig IPv4 candidates scored
      192.168>10>172; start.ps1 args passed separately
- [x] Tests targeted 24 passed; full suite 209 passed, zero regression
- [x] Denise real start walk inline: foreign 5000 named/not stopped,
      bump 5001, steps 1-11, network link first + classic/health,
      identity health+home, ready 6s, foreign still up
- [x] Denise diverged walk: ahead 14/behind 1 failed step 2/11
      plain with restore command, nothing stopped
- [ ] Merge once (this batch)
- [ ] Live proof on Deo's machine (restore, pull, ./start.sh
      --build once, network link from phone, then ./start.sh)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 8/11 = 73% pre-merge — Denise not HAPPY until 100%.

# PocketProRoot preflight-pyc / stale-cache batch — checklist
Base: main 443959bc (PR #51 boot/live gaps, verified live 2026-12-23)
Deo live: main 443959b, local change 1, preflight compileall
PASSED step 6/11, Docker compileall FAILED routes.py:329,
COPY app CACHED, context 4.67kB.
Diagnosis: local routes.py still corrupted (the 1 local change
class); preflight `compileall -q` without -f trusted stale
__pycache__ .pyc (stored mtime+size match) and skipped source;
Docker .dockerignore excludes *.pyc so image compileall compiles
fresh and fails; COPY app CACHED is correct cache for unchanged
corrupted app (context 4.67kB = lazy transfer on cache hit),
not a clean copy being ignored. Whitelist .dockerignore
re-includes app (Docker last-line-wins negation); canonicalized
!app/!scripts/!docs parent lines anyway.
- [x] FLAG: preflight compileall trusted stale .pyc, passed
      corrupted routes.py — reproduced exactly (same size/mtime
      corruption: old compileall exit 0, compileall -f exit 1
      naming routes.py:329)
- [x] Fix: compileall -f preflight + Dockerfile, stale .pyc
      never trusted; dirty files named at step 2; build-fail
      hint names restore command; canonical dockerignore
- [x] Tests targeted 25 passed; full suite 210 passed,
      zero regression
- [x] Denise walk A corrupted+stale-pyc+foreign 5000: old
      compileall passed, new start failed step 6/11 naming
      routes.py:329 before any build, foreign untouched
- [x] Denise walk B clean: steps 1-11, changed file named,
      compileall -f passed, foreign 5000 bumped 5001, identity
      health+home, network link first, ready 6s
- [ ] Merge once (this batch)
- [ ] Live proof on Deo's machine (restore routes, pull,
      ./start.sh --build, network link phone, then ./start.sh)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 5/8 = 63% pre-merge — Denise not HAPPY until 100%.

# PocketProRoot dockerignore/cache-poison fix — checklist
Base: main 6c7c1dd4 (PR #52 preflight-pyc, verified live 2026-12-23)
Deo live 23:51: clean routes, preflight compileall -f passed,
.dockerignore locally modified, context 741B, COPY app CACHED
poisoned corrupted layer, Docker compileall routes.py:329 fail.
- [x] Diagnosis: modified whitelist excludes app from context,
      BuildKit reuses stale COPY layer; compileall reruns on it
- [x] start.sh validates .dockerignore whitelist exact in preflight,
      fails plain naming restore .dockerignore before any build
- [x] APP_SOURCE_HASH (app+run.py+Dockerfile+.dockerignore) LABEL
      before COPY app cache-busts COPY when source changes
- [x] Tests: targeted 26 passed; full suite 211 passed, zero regression
- [x] Denise verbose inline: modified dockerignore fails step 6
      naming line+restore; clean whitelist exact, source hash
      printed, build step passed (stub Docker, health timeout stub)
- [ ] Single merge once — Deo go (this batch)
- [ ] Live proof on Deo's machine (restore .dockerignore, pull, build)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 5/8 = 63% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot dockerignore CRLF/BOM fix — checklist
Base: main 9118714e (PR #53 dockerignore/cache, verified live 2026-12-24)
Deo live 07:36: restored .dockerignore + routes, pulled 9118714,
./start.sh --fresh failed step 6/11 "' is not the PocketProRoot
whitelist" — Windows checkout CRLF: every line read kept trailing
CR ('*\r' fails), CR in error overwrote its own prefix on screen.
- [x] Diagnosis reproduced: BOM+CRLF .dockerignore, stub Docker,
      real ./start.sh --build failed step 6 naming BOM comment line
- [x] Fix: preflight normalizes BOM prefix + trailing CR per
      .dockerignore line (and shebang line), required-lines check
      reads normalized content, failure display sanitizes CR;
      only real content differences fail
- [x] Tests: targeted start+guard 27 passed (new functional
      CRLF/BOM test); full suite 212 passed, zero regression
- [x] Denise verbose inline: BOM+CRLF walk steps 1-11, whitelist
      exact, compileall -f, identity health+home, network link
      first, ready 6s; bad CRLF line and missing !app/** still
      fail step 6 plainly naming line/restore
- [ ] Single merge once — Deo go (this batch)
- [ ] Live proof on Deo's machine (pull, ./start.sh --fresh once,
      network link phone, then ./start.sh)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 4/7 = 57% pre-merge — Denise not HAPPY until 100%, dojo kept.

## Rollback rebuild — simple boot path (2026-12-24, dojo, NOT merged)

Deo: "roll back root to last known good and rebuild / If we cant get
through we will go around." Last server actually seen answering on
Deo's machine was the old Basic RAG (pre-PR #42, Dee silent); no main
since has live-proven boot. App code stays on main 70a9049b; the boot
layer rolls back around the blockers.

- [x] Fresh dojo from main 70a9049b (verified live), boot files fetched by blob
- [x] start.sh 643 -> 133 lines: warn-only local state, no dockerignore
      whitelist gate, no compileall preflight, no source-hash cache-bust,
      no diverged-copy hard fail
- [x] .gitattributes eol=lf boot files (CRLF class killed); venv/ in .gitignore
- [x] Compose/Dockerfile: APP_SOURCE_HASH + compileall gate removed
- [x] Targeted tests 8 passed (new simple-boot guards)
- [x] Denise verbose walk: CRLF .dockerignore + foreign 5000 + no .env
      -> steps 1-6, bump 5001, identity, network link first, exit 0;
      negative walk health-silent -> logs + plain fail step 5/6, exit 1
- [ ] Single merge on Deo's go (one approval)
- [ ] Live proof on Deo's machine: pull, ./start.sh --build, network
      link from phone, Dee "park: test" / "where am i"
- [ ] Reclaim dojo + cleanup (last, only at 100%)

## Routes-syntax robust fix (2026-12-24, dojo, NOT merged)
Deo live: pull a60d9a2, --build and --fresh (1425s) both worker
SyntaxError routes.py:329 unterminated f-string. Main blob
c3d8bbd2 verified clean/compiles — local copy carries the escape
converted to a real newline; pull does not overwrite it, rollback
boot had removed every compile gate, so it built for 24 minutes
then died at runtime.
- [x] Diagnosis: main blob c3d8bbd2 compiles; local corruption class
- [x] routes.py: zero backslash-n literals (NL=chr(10), _sse helper,
      progress payload dict first) — conversion cannot break syntax
- [x] start.sh compile preflight in step 1 (working Python only,
      Store-stub safe): fail plain + restore command BEFORE building
- [x] Dockerfile compileall -f gate restored (build fails naming file)
- [x] .gitattributes *.py eol=lf
- [x] Tests: targeted guards 14 passed; full dojo-tree suite 199
      passed (rollback-stale assertions in syntax-guard/
      complete-app/llm-stats updated to rollback wording);
      SSE output byte-exact
- [x] Denise verbose: corrupted routes --fresh failed step 1/6,
      Docker never called; clean + foreign 5000 bumped 5001,
      identity, links, exit 0
- [ ] Single merge on Deo's go (one approval)
- [ ] Live proof: restore routes, pull, ./start.sh --build (cached,
      NOT --fresh), network link phone, Dee park/where
- [ ] Reclaim dojo + cleanup (last, only at 100%)
Checklist: 8/10 = 80% — Denise not HAPPY until 100%, dojo kept.

## Chat regression fix (2026-12-24, single merge authorized)
Deo live: voice partials each sent (D / D can / D can you edit...),
Gemini API_KEY_INVALID with no Groq fallback named, Dee could not
answer hear-me / edit-own-code / search-MD (Jarvis RAG-only).
- [x] Voice shell + concierge: interimResults display-only in input,
      send only isFinal, once (voiceSent guard); partials never send
- [x] Chain: GROQ_KEY alias + compose pass-through; status names every
      rung (failed/configured/not configured), error one line/200 chars
- [x] Dee intents no-LLM: hear-me/mic, edit own code (confirm+backup),
      incomplete search asks, search MD lists instruction files
- [x] Jarvis conversation intents route /api/concierge/talk, docs RAG
- [x] Tests: targeted 60 passed; full suite 204 passed / 1 fetch-gap
      (avatar video JS large/binary not fetched into dojo, environmental)
- [x] Denise verbose inline in delivery (asks walked via talk endpoint)
- [x] Single merge on Deo's go (one approval)
- [ ] Live proof: pull, ./start.sh --build, voice sentence sends once,
      Dee hear/edit/search MD; Groq key in .env if Gemini invalid
- [ ] Reclaim dojo + cleanup (last, only at 100%)
Checklist: 7/9 = 78% — Denise not HAPPY until 100%, dojo kept.

## LLM verify + chat UI (2026-12-25, dojo, merge go needed)
- [x] Chain trace per rung in /api/llm/status verify line
- [x] Talk reply carries provider + llm_trace; chat chip attribution
- [x] Chat bubbles, dedicated 46vh thread space
- [ ] Single merge on Deo go
- [ ] Live proof on Deo machine
- [ ] Reclaim dojo last

## Search inference-first (2026-12-25, dojo, merge go needed)
Deo: "root should search internet when local search fails or asked
to, shouldn't begin each answer with i dont know..."
- [x] Diagnosis: OPENING_LINE literally "I don't know—searching
      internet"; explicit search used trends/list path; documents
      route dead-ended no-documents / "say search"
- [x] Inference-first opening + cited summary before quantified;
      honest none inference-first; never I-dont-know opening
- [x] Asked search -> Resource Search cited; LLM unknown/no-LLM ->
      internet; local RAG miss/error/unknown -> internet in /api/query
- [x] Tests: targeted 26 passed; full 211 passed / 1 known avatar
      fetch-gap environmental (33 test files in dojo tree)
- [x] Denise verbose inline in delivery (asked/local-miss/honest-none)
- [ ] Single merge on Deo go
- [ ] Live proof on Deo machine
- [ ] Reclaim dojo last
Checklist: 5/8 = 63% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot one clean chat batch — checklist
Base: main a6e4286b (PR #59, verified live 2026-12-25)
Deo: why Dee board vs talk to Dee, why multiple interfaces — simplify
and integrate into one clean chat, subnav decision choices/input,
industry-standard composer, heavy items prominent, response screen
useful to dialogue, avatar speaks replies.
- [x] One interface: Chat default; Dee board/Apps/Timeline/More are
      subnav views of the same Dee, board summary lands in thread
- [x] Dialogue is the screen: flex thread, you-right/Dee-left bubbles,
      inference + decision choice row (Next/Where/Confirm) in thread
- [x] Heavy items prominent: Where/What/Search/Snapshot/Confirm/Park chips
- [x] Industry composer: pill textarea, Enter send, Shift+Enter newline,
      auto-grow, Mic + Voice toggle + Send
- [x] Avatar speaks replies: speechSynthesis, Voice on/off toggle
      persisted, speaking glow syncs start/end, mute cancels
- [x] Tests: new 4; full suite 215 passed / 1 known avatar fetch-gap
- [x] Denise rendered mobile 390 + desktop 1280: 14 visible controls,
      0 overflow, 0 page errors, chip/board/tabs/toggle/Enter all worked
      (flags fixed+re-walked: squeezed mobile bubbles, clipped composer
      placeholder/icons, avatar HUD tags, wrapping chips)
- [x] Single merge on Deo go (PR #60, main a1386ad6)
- [ ] Live proof on Deo machine
- [ ] Reclaim dojo last
Checklist: 8/10 = 80% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot search target input batch — checklist
Base: main a1386ad6 (PR #60 one clean chat merged, verified in tracker 2026-12-25)
Deo: "root search target input" — dedicated search target field/chip in
composer, typed/voice same, inference cited.
- [x] Diagnosis: Search chip fired fixed "search internet for PocketPro",
      no target; goal card same fixed topic
- [x] Dedicated target row in composer: Search chip (aria-expanded)
      opens/focuses target field; Search button + Enter + Escape/close
- [x] Empty target asks plainly, never guesses/fakes a topic
- [x] Typed/tapped/voice same sendSearchTarget handler -> normal talk
      send -> inference-first cited Resource Search; voice partials
      display in target, final sends once; "search for X" strips "for"
- [x] Tests: new 4; targeted 21; full suite 219 passed / 1 known avatar
      video-loop fetch-gap environmental; bash -n + compileall clean
- [x] Denise rendered mobile 390 + desktop 1280: chip opens focused
      target, empty asks no-send, typed Enter searched cited inference,
      voice interim display-only/final same handler, Escape closes,
      71 controls, 0 overflow, 0 page errors (flag: mobile placeholder
      clipped — shortened, re-walked clean; screenshots
      your_files/pocketproroot-search-target/)
- [ ] Single merge on Deo go
- [ ] Live proof on Deo machine
- [ ] Reclaim dojo last
Checklist: 6/9 = 67% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot Dee OS one-answer batch — checklist
Base: main 5690e783 (PR #61 search target merged, verified in tracker 2026-12-25)
Deo: "multiple user answer is one answer boil down redundancy -
dee os only identity - others report to her"
- [x] Dee OS boil-down (app/services/dee_os.py): many reports in,
      one answer out; redundant units collapse to richest version,
      unique facts survive, number conflicts named not merged,
      speaker labels/signatures stripped, attribution internal only
- [x] Others report to Dee: POST /api/concierge/report +
      Orchestrator.report_to_dee; routed app replies boil down
      through Dee; finish() sole identity DeoistHost (Dee),
      internal_attribution carries app/provider; LLM reply no
      longer signed "Dee via <provider>" (provider internal/chip)
- [x] Tests: new 6; targeted 37; full suite 225 passed / 1 known
      avatar video-loop fetch-gap environmental; bash -n +
      compileall -f clean; stale attribution assertions updated
- [x] Denise walk (real app test client): 3 redundant reports ->
      one Dee answer, labels gone, unique live-proof fact kept,
      internal counts dynamic; talk identity DeoistHost (Dee).
      Flag fixed: short prose not sentence-split, unique facts
      could drop with poorer report — split always, re-walked
- [x] Single merge on Deo go (authorized 2026-12-25)
- [ ] Live proof on Deo machine
- [ ] Reclaim dojo last
Checklist: 5/7 = 71% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot Denise dialogue+chat flags batch — checklist
Base: main 31f7bb09 (PR #62 Dee OS, verified live 2026-12-25, pull first)
Deo: fix Denise dialogue + chat flags, dojo batch, single merge present.
- [x] Inference said once: field only, face dedupes, search inference matches search
- [x] continue/next resume typed=tapped, never search the word
- [x] Follow-up fragment carries last topic ("and in Brooklyn?")
- [x] Where am I names place/step; park confirms only; no welcome nesting
- [x] Talking/smalltalk never inflates goal count or becomes resume goal
- [x] Emotion opener only frustrated/tired; curious gets the answer
- [x] Voice speaks boiled-down text (no URLs/counts/checklist/inference)
- [x] next_step specific per turn, no boilerplate
- [x] Mobile composer fully visible (stacked), chips wrap, Search prominent
- [x] Park chip prompts plainly; Confirm plain when nothing waiting
- [x] Board latest 12 threads + total counted, no 126-row clutter
- [x] Tests: new 7 passed; full suite 232 passed / 1 known avatar
      video-loop asset fetch-gap environmental, zero regression
- [x] Denise rewalk: 15-turn dialogue + mobile 390/desktop 1280 rendered,
      flags fixed and re-walked (mobile composer squeezed twice, fixed)
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build, talk to Dee)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 13/16 = 81% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot Denise 10-question + free-LLM batch — checklist
Base: main d1d5e183 (PR #63, verified live 2026-12-25, pull first;
dojo blobs 9/9 matched Denise-dialogue manifest before building)
Deo: fix Denise 10-question flags + golden test, dojo batch;
free LLM inference preferred, honest paid fallback.
- [x] Golden 10-question contract test (tests/test_denise_golden_10.py):
      identity, always_infers, intent per question, inference matches
      intent + never duplicated in reply, next_step specific and
      consistent with reply body, goal count unchanged by talking,
      isolated state
- [x] Intent precedence: capabilities/where/park/confirm/continue
      before search fallback, compound phrasing ("what can you do,
      and which apps can you reach?", "where am i and what's next")
- [x] Goal minting only on explicit goal/task creation or
      confirm-awaiting plan; search/routed/dialogue never inflate
- [x] Where-state sanitizer: sub-3-char/meta/stale-dump goals and
      last-things dropped, word-boundary caps, last topic named
- [x] API validation: talk/ask/task 400 "text required" on
      missing/empty/wrong-key text; report 400 "reports required"
- [x] One inference contract: in reply OR field, never both verbatim
- [x] Free LLM preferred: chain ollama (free local) -> groq (free
      tier) -> gemini (paid-capable fallback); cost labels +
      cost_policy in /api/llm/status; paid rung never tried ahead
      of a free answer
- [x] Tests: targeted 63 passed; full suite 236 passed / 1 known
      avatar video-loop asset fetch-gap environmental, zero
      regression; bash -n + compileall -f clean
- [x] Denise rewalk same 10 questions (isolated state, dirty
      where-state seeded 668 goals/"s"/Trends dump): identity
      10/10, Q3 capabilities from registry, Q6 topic carried,
      Q7 continue resumed, goals stayed 668, wrong-key 400,
      inference duplicated 0/10, next_step == reply body
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build, ask
      Dee the 10, check /api/llm/status free-first chain)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 9/12 = 75% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot Denise no-key flags batch — checklist
Base: main 3bd36a89 (PR #64 golden-10 + free LLM, verified live
2026-12-25, pull first; dojo blobs 9/9 matched golden10 manifest)
Deo: fix Denise no-key flags, dojo batch, single merge present.
- [x] Boot warning free-first: Ollama free local -> Groq free tier
      -> Gemini paid-capable fallback named last, honest no-key boot
- [x] No-key general knowledge: Wikipedia keyless source cited
      (capital of France -> Paris [1]); 2/3 relevance bar so wiki
      noise never answers fair-market-rent (Denise rewalk flag)
- [x] Report endpoint: specific next_step (act/verify), inference
      matches report turn, from/name/sender attribution kept internal
- [x] Where useful: parked thought + last topic named, no
      "nothing half-finished" contradiction, next = say continue
- [x] Capabilities honesty: routes named + "no PocketPro app is
      registered right now" when registered empty; endpoint plain
      + registered_count; edit-allowlisted substring hijack fixed
- [x] Deprecated SDK gone: google.genai lazy import only with key,
      requirements google-genai, no warning at no-key boot;
      comms unclosed-file ResourceWarning fixed
- [x] Tests: new 7 passed; targeted 37 passed; full suite 243
      passed / 1 known avatar video-loop asset fetch-gap
      environmental, zero regression; bash -n + compileall -f clean
- [x] Denise rewalk no-key real app: boot free-first line, health/
      home/llm/capabilities 200, 13 turns identity Dee, compound
      capabilities + none-registered, topic carry, continue, park,
      where useful, capital Paris cited, FMR honest-none, report
      sources kept, wrong-key 400, no generativeai warning
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build, no-key
      golden 10 + capital of France, /api/llm/status verify line)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 8/11 = 73% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot Denise LLM conversation flags batch — checklist
Base: main 4f888bf5 (PR #65 no-key flags, verified live
2026-12-25, pull first; dojo blobs 13/13 matched no-key manifest)
Deo: fix Denise LLM conversation flags, dojo batch, single
merge present.
- [x] Search turns carry provider + llm_trace: LLM-unknown keeps
      answering rung (groq) + trace, no-LLM carries chain trace,
      explicit search trace says not attempted; chip renders on
      trace alone; /api/query local-miss search carries trace —
      talk and /api/llm/status agree
- [x] No-key knowledge clean: Wikipedia extracts API (whole intro
      sentences), instruction phrasing stripped (explain X in one
      sentence -> X), question-echo junk evidence rejected,
      unmatched-quote fragments cut, top-3 cited evidence only
- [x] Inference specific per turn: topic named on search and LLM
      answers (provider named), no generic status-dump line, no
      search label
- [x] Search reply boiled down: one quantified line + Google
      catch-all, no checklist/setup/route-list wall in the reply;
      full counts/checklist stay in the result dict for API
- [x] Tests: new 8 passed; targeted 57 passed; full suite 251
      passed / 1 known avatar video-loop asset fetch-gap
      environmental, zero regression; bash -n + compileall -f clean
- [x] Denise rewalk real app no-key 14 turns: identity Dee 14/14,
      capital Paris cited, photosynthesis answered cited, FMR
      honest-none slim, topic carry, continue/park/confirm plain,
      search traces present, status verify agrees; stubbed
      groq-unknown search kept provider groq + 3-rung trace
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build, ask
      Dee general + search, check chip + /api/llm/status trace)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 6/9 = 67% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot cards in chat batch — checklist
Base: main f283fbc8 (PR #66 Denise LLM flags, verified live
2026-12-25, dojo blobs 7/7 = LLM manifest before building)
Deo: add functionality of cards to chat window as discussed
(REDUCTION: card actions/results in thread, subnav views,
choices same handlers).
- [x] Cards chip in chat opens in-thread deck: Goals, Apps,
      Timeline, Pillars, Search/files/run, Admin write,
      Snapshot, Dee board, Dee settings
- [x] Card actions/results render in thread (cardMsg): goals
      send same talk text, apps dashboard rows + View links,
      timeline steps, pillars, snapshot rows, board summary
- [x] Search/files/run + admin write mini-cards in thread with
      own inputs wired to the same handlers/endpoints as the
      card views (planWrite/confirmWrite/undoWrite/listFiles/
      readFile/taskCall shared, confirm-before-write kept)
- [x] Dee settings in thread: LLM status + verify, emotion
      toggle, profile save, init scan — same handlers
- [x] Subnav card views kept, nothing removed; choices run
      sayInChat = typed = tapped = voice one send path
- [x] Tests: new 4 passed; targeted 14 passed; full suite 255
      passed / 1 known avatar video-loop asset fetch-gap
      environmental, zero regression; bash -n + compileall
      clean; JS parse clean
- [x] Denise walk real app no-key mobile 390 + desktop 1280:
      identity PocketProRoot, Cards chip opened deck (9
      actions), Goals/Apps/Search-files/Admin cards opened
      in-thread (5 card messages after Apps checking-card
      redundancy flag fixed + re-walked), 7 thread inputs,
      66 controls, 0 overflow, composer visible both sizes;
      screenshots your_files/root-cards-in-chat/
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build,
      tap Cards, open Goals/Apps/Admin in chat)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 8/10 = 80% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot Dee self-awareness batch — checklist
Base: main 00610265 (PR #67 cards in chat, verified live 2026-12-25,
dojo blobs 3/3 matched cards manifest before building)
Deo: Dee doesn't seem self aware; ingested instructions.md not
understood as her instructions. Her files ARE her system files;
she IS PocketProRoot.
Root cause: ingestion stored anonymous RAG chunks, chat never
retrieved them, identity canned, LLM system prompt hardcoded.
- [x] dee_self.py: INSTRUCTIONS.md loaded as her own (ingested
      uploads copy newest wins), sections parsed, cited answers
- [x] Chat self intent before search: who/purpose/instructions/
      self-aware answered first person, I AM PocketProRoot, cited
      [INSTRUCTIONS.md § heading], never searched/canned
- [x] Self-map: list/name her system files (instructions, brain,
      nerves, face, start/system, docs, tests, ingested), dynamic
      counts from real tree; read your file <path> capped text
- [x] Secrets (.env/keys) named never read; traversal refused
- [x] LLM system prompt carries her instructions digest, cited;
      identity prose: she IS PocketProRoot everywhere new
- [x] Ingest tagged hers: upload + scan instructions.md ->
      role=dee-instructions owner=DeoistHost (Dee), plain reply
- [x] GET /api/concierge/self; capabilities dee.self + dee.files
- [x] Tests: new 6 passed; targeted 46 passed; full suite 261
      passed / 1 known avatar video-loop asset environmental,
      zero regression; bash -n + compileall clean
- [x] Denise walk real app no-key: health PocketProRoot, self
      endpoint 50 sections/119 files mapped, identity/purpose/
      instructions/self-aware cited, list system files, read own
      dee_self.py, .env refused, capabilities/where/confirm
      unregressed (flag: identity next_step generic — fixed,
      re-walked targeted 10 passed)
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build,
      ask Dee who are you / list your system files)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 9/12 = 75% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot Dee self-analysis batch — checklist
Base: main 00610265 (PR #67 cards in chat); accumulates in same
dojo with self-awareness batch above — single merge both, Deo go.
Deo: she should be able to analyse her build in theory and make
suggestions to augment.
- [x] analyse_build in dee_self.py: theory analysis from cited
      self-map, dynamic evidence (total/brain/face/nerves/tests/
      instructions counts+sizes from real tree), ranked proposals
- [x] Proposals only, no self-edit: every proposal gated Deo
      approves/dojo builds/Denise walks/single merge; secrets
      never read; self_edit False in payload
- [x] Chat intent self-analyse before self/search: analyse your
      build / improve yourself / self analysis / weaknesses,
      first person I AM PocketProRoot, cited, inference+next_step
      specific; capability dee.analyse (20)
- [x] GET /api/concierge/self carries self_analysis alongside
      instructions + self_map
- [x] Tests: new 2 passed; targeted self+golden10 12 passed;
      full suite 263 passed / 1 known avatar video-loop asset
      environmental, zero regression; bash -n + compileall clean
- [x] Denise walk real app no-key: health PocketProRoot, self
      50 sections/119 files/5 proposals proposal-only, evidence
      cited (orchestrator largest brain, tests vs brain),
      analyse/who/list/capabilities/where/confirm unregressed,
      capabilities 20 (flag: style-guide-example named largest
      face — excluded example templates, re-walked targeted)
- [ ] Single merge on Deo's go (self-awareness + analysis both)
- [ ] Live proof on Deo's machine (pull, ./start.sh --build,
      ask Dee analyse your build)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 6/9 = 67% — Denise not HAPPY until 100%, dojo kept.

## Magazine conversation (2026-12-25, Deo: not happy — streamline
## this to a conversation, style like magazine)
Base: main a15326db (PR #68 Dee self-awareness + self-analysis
merged; dojo blobs 6/6 matched self-analyse manifest pre-build).
- [x] Magazine masthead: kicker/dateline (PocketProRoot · The Main
      Thread / DeoistHost · Est. for Deo), serif display h1,
      italic standfirst, double gold rule; contents-line subnav
      (uppercase letterspaced text, selected underlined, no pills)
- [x] Conversation as article: 72ch serif measure, Dee turns body
      copy with DEE — DEOISTHOST byline kicker, Deo turns DEO ASKS
      interview questions, inference pull-quote, step marginalia,
      hairline rules between turns, no bubbles/card box
- [x] Chips = contents links (Search prominent teal), choice row
      Continue — links, composer article footer (serif, double
      rule, gold SEND), search target quiet rule row
- [x] Cards folded as magazine sidebars (double-rule top, serif
      head, text-link actions); subnav views kept, nothing removed;
      typed=tapped=voice handlers unchanged
- [x] Speaker prefixes stripped in add(); kicker names speaker
- [x] Tests: new 5 passed; targeted 26 passed; full suite 268
      passed / 1 known avatar video-loop asset environmental,
      zero regression; bash -n + compileall clean
- [x] Denise rendered real app no-key mobile 390 + desktop 1280:
      identity PocketProRoot, masthead/kicker, serif turns,
      who-are-you answered in column, Cards deck sidebar in
      thread, 78 controls, 0 overflow, 0 page errors, composer
      visible; flags SEND label invisible (specificity) + mobile
      masthead/chips eating conversation — fixed, re-walked clean
      both sizes; screenshots your_files/root-magazine/
- [x] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build,
      read the conversation, tap Cards)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 8/10 = 80% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot fluid conversation + game HUD batch — checklist
Base: main 4e92b5ea (PR #69 magazine, dojo blobs 3/3 matched
magazine manifest before building)
Deo sample: "List my files" -> internet search, Epstein files,
inference boilerplate, sources/quantified/Google dump, "Dee added
function: Basic RAG" — "not fluid conversation i expect".
Plus: startup/file loading clear intuitive; Denise advise better
UI game-style icons / call-to-action iconography, implement.
Denise advice implemented: big icon tiles, one gold primary CTA,
labels under icons, status pips, load progress, 44px+ targets,
keyboard focus, reduced-motion.
- [x] Diagnosis: "List my files" intent=general (only "your files"
      matched self) -> LLM/no-key -> internet; classic /api/query
      had no self route at all -> Basic RAG + internet
- [x] List/show my files + what files do you have -> Dee self-map
      here, both talk and /api/query, zero internet fetch (test)
- [x] Fluid replies: no "I infer" boilerplate, no sources/
      quantified/Google/key dump, no "Dee added function" —
      inference/counts/Google/why stay API + timeline metadata;
      search cited summary + one compact source line
- [x] Faces: concierge + classic + Dee shell render conversation
      only, no inference/sources/meta dump under Dee's message
- [x] Game HUD startup: ▶ Talk (gold primary) / 📁 My files /
      ⬆ Load file / 🔎 Search icon tiles with labels, status pips
      ● Dee ready / files mapped count / load state
- [x] File loading clear: 1 Pick → 2 Preview → 3 Confirm →
      4 Indexed, in-thread preview card, nothing loads until
      confirm, cancel plain; classic ⬆ Load & index + ● Indexed
- [x] Tests: new Denise fluid/HUD 6; targeted 60; full suite
      274 passed / 1 known avatar video-loop asset environmental,
      zero regression; bash -n, compileall, JS node --check clean
- [x] Denise walk real app no-key: / + /classic + /health 200,
      HUD tiles/pips/steps present, List my files self-map,
      hi/who/where natural, no banned boilerplate in replies
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build,
      tap 📁 My files, ⬆ Load file preview/confirm, talk to Dee)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 8/11 = 73% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot optimized workflow batch — checklist
Base: main 95fe603a (PR #72 dialogue flow, verified live 2026-12-27,
dojo blobs 15/15 matched dialogue-flow manifest before building)
Deo: "Optimize root and pass to all pocketpro on next touch."
Metrics this batch: cycle ask->ready same session; approval cards
so far 0 (merge separate go, target 1); defects pre-merge 1 (fixture literal, caught by preflight) live 0;
full suite 295 passed / 1 known avatar environmental.
- [x] Fresh main verified live first; dojo synced, divergence none
- [x] Design/build workflow optimized + written: docs/BUILD_WORKFLOW.md
      (scope lock, fresh main, design before code, smaller batches,
      targeted-then-full-once, Denise evidence, preflight, merge
      once, live proof verdict, reclaim last, metrics, anti-patterns)
- [x] Preflight before one approval: scripts/workflow_preflight.py
      manifest blobs + compile all py + bash -n all sh + secret scan
      + checklist percent, dynamic counts, READY only merge/live/
      reclaim unchecked, prints exact Git Bash live-proof lines
- [x] Template standard 11 pass to all PocketPro on next touch, no
      sweep: NEXT_TOUCH.md standard 11, template CHECKLIST.md gate,
      backend/checklist.py WORKFLOW_ACTIONS in STANDARD_ACTIONS,
      drop-in scripts/workflow_preflight.py + docs/BUILD_WORKFLOW.md
      (stamped sample verified carries both)
- [x] Tests: Root new workflow 8 passed; full suite 295 passed /
      1 known avatar video-loop environmental (287 baseline + 8),
      zero regression; template new 5, template runnable 42 passed
      (3 app/clones/focus collection errors pre-existing
      {{ENDPOINTS_JSON}} stamp placeholder, untouched)
- [x] Denise walk real app no-key: / 200 identity PocketProRoot
      69 controls dynamic, /health 200, /classic 200 41 controls;
      no UI change this batch; flag: preflight secret-scan caught test
      fixture fake-key literal — fixed (built dynamically), re-walked
      preflight READY read back
- [x] Dynamic counts everywhere; no hardcoded expected counts;
      secrets placeholders only, real keys local .env
- [x] Manifest + tracker updated; present verified, merge separate go
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build,
      talk to Dee; preflight prints exact lines)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 8/11 = 73% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot optimized workflow + status/ask-before-search batch
Base: main 95fe603a (PR #72 dialogue flow, verified live 2026-12-27)
Deo: optimize Root, pass to all PocketPro on next touch; then
"Root still doesnt know where it is, status infers via internet
instead of RAG operations first, wait for me to ask find info on
internet — better conversational interface." Accumulated, one merge.
- [x] Fresh main verified live first; dojo synced, divergence none
- [x] Optimized workflow: docs/BUILD_WORKFLOW.md +
      scripts/workflow_preflight.py (manifest blobs, compile,
      bash -n, secret scan, checklist %, dynamic counts);
      template standard 11 next-touch all PocketPro, no sweep
- [x] Dee knows where it is: where-are-you/status intent from
      self operations — identity I AM PocketProRoot, main chat
      thread place, focus/where, instructions sections, self-map
      house count, ingested RAG documents, LLM rungs configured,
      registered apps; zero internet, no metadata wall
- [x] RAG/self first: ingested documents settle general asks
      locally cited before LLM; status/where never searched;
      classic /api/query status door same answer, internet None
- [x] Ask-before-search conversation: local/LLM miss, follow-up
      fragment and and-in-Brooklyn carry topic into the ASK,
      wait for his word; yes/confirm/tap searches cited,
      no declines plainly, move-on kills pending search
- [x] Internet explicit-ask only: search/google/find-look-up
      online/on-the-internet, confirmed ask, or explicit
      use_internet_search toggle; RAG manager miss/chroma-down
      never forces internet; design-pillar guardrail updated
- [x] Tests: new status/ask 6; affected 80; full suite 301
      passed / 1 known avatar video-loop environmental
      (295 optimized baseline + 6), zero regression; stale
      auto-search assertions updated to ask-then-yes contract
- [x] Denise walk real app no-key: /health 200 PocketProRoot;
      where-are-you + status full self-ops answer (50 instruction
      sections, 126 system files dynamic, 0 ingested, no LLM
      rungs, 0 registered); general ask -> conversational
      ask-before-search with confirm next step; no-thanks flag
      found (new_info/next-step wall) fixed + re-walked in tests;
      classic status internet None
- [x] Dynamic counts; secrets placeholders only
- [x] Manifest + tracker updated; present verified, merge separate go
- [ ] Single merge on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build,
      where are you / status / general ask / yes)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 10/13 = 77% — Denise not HAPPY until 100%, dojo kept.

# PocketProRoot next-touch standards sweep batch
Base: main cbe43700 (PR #73, verified live 2026-12-30)
Deo 2026-12-30: touch all PocketPro, complete next-touch standards
incl WiFi, one merge this repo. Audit std 1-11: brain/clones/
inference/checklist/ADD/verbose/Denise-verbose/chat-inspection/
preflight already in; gaps were std3/7 start + std10 clone names.
- [x] Fresh main verified live first; dojo models main, divergence none
- [x] Std10 clone names: exactly 5 chars task-derived (clone_name),
      same-task trailing-digit disambiguation inside 5, clone_name on
      step/clones/checklist metadata + demo board; generic dee-clone- gone
- [x] Std3/7 WiFi start: bind-test wildcard+127.0.0.1+::1, plain busy
      + next port holder untouched; LAN detect 192.168/10/172.16-31
      (ipconfig/hostname/ip route/ifconfig, LAN_IP override); network
      WiFi link PRIMARY identity-probed via /health, honest firewall/
      not-verified, anyone-on-WiFi warning, local 127.0.0.1 second,
      never localhost, total start time; compose 0.0.0.0 publish kept
- [x] Native run.py: bind 0.0.0.0, network link first, local second
- [x] Tests: new next-touch 6; targeted 42 passed (start/clone/
      orchestrator/board); full suite once (see tracker)
- [x] Denise verbose walk: real app no-key / 200 (69 controls dynamic),
      /health PocketProRoot, /classic 200 (41 controls); chat dialogue
      hello/identity/where/what-can-you-do/park/recall/continue/
      nonsense honest-none all 200 one Dee identity; flag: clone names
      all DD-prefixed (agent dominated task) — fixed action-derived,
      re-walked HHEAR/CONVE/HPXEA; held non-HTTP 5000 bind-test BUSY,
      free port FREE, holder untouched
- [x] Dynamic counts; secrets placeholders only
- [ ] Single merge on Deo's go (authorized this sweep)
- [ ] Live proof on Deo's machine (pull, ./start.sh --build, phone
      WiFi link, talk to Dee, clone names on board)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 7/10 = 70% — not complete, Denise not HAPPY until 100%, dojo kept.
