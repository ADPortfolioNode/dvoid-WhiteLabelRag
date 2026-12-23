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
