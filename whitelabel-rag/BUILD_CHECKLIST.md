# PocketProRoot build-timeout fix — checklist
Base: main 95e795d8 (PR #44, verified live 2026-12-22)
- [x] Requested: fix step 6/10 --no-cache 30-min build timeout (apt-get 448s in photo)
- [x] --build = FAST cached; --fresh/--no-cache = explicit slow opt-in; --rebuild = cached
- [x] Dockerfile BuildKit cache mounts (apt + pip); .dockerignore (.env/data/uploads/chroma out)
- [x] Verbose steps 1-10 kept; build elapsed printed; foreign 5001 named, bump, nothing stopped
- [x] Tests: targeted start 17, full suite 197 passed, zero regression
- [x] Denise real-state walk (foreign 5001, cached build arg verified, ready 5002)
- [ ] Merge once, one approval — only on Deo's go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build, cached minutes not 30)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 6/9 = 67% — Denise not HAPPY until 100%.
