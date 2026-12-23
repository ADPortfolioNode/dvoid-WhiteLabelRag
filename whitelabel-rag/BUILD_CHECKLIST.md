# PocketProRoot boot-fast fix — checklist
Base: main 0d00ea32 (PR #45 build-cache, verified live 2026-12-23)
Diagnosis (Deo photo): PR #45 IS on main and cache mounts/CACHED
present, but context 1.63GB transferring 17504s, apt 1483s, pip
3702s downloading torch 547MB. Blacklist .dockerignore missed a
local folder (venv/model/data); sentence-transformers (unused)
pulled torch; --build rebuilt even when nothing changed.
- [x] Verify main 0d00ea32 contains PR #45 cached build
- [x] Context: whitelist .dockerignore + explicit COPY (allowed ~2.9MB, was 1.63GB)
- [x] Torch/heavy out: sentence-transformers/redis removed (unused), pytest/factory-boy to requirements-dev.txt
- [x] Start without rebuild default; --build smart-skips when image label == this copy and clean
- [x] apt --no-install-recommends, pip --prefer-binary, workers 4->2, total start time printed
- [x] Tests: targeted start/gunicorn 22 passed; full suite (see tracker)
- [x] Denise real-state walk: foreign 5001 named, build skipped (docker build never called), ready 5002, total 4s
- [ ] Merge once, one approval — Deo full process go
- [ ] Live proof on Deo's machine (pull, ./start.sh --build once, then ./start.sh)
- [ ] Reclaim dojo resources (last, only at 100%)
Checklist: 7/10 = 70% before merge — Denise not HAPPY until 100%.
