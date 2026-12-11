Important context first: the editor's root folder is ~/workshop, but THIS project's repository is ~/workshop/fifteen-minute-city. Start by running `cd ~/workshop/fifteen-minute-city`. Every path in the rules below is relative to that repository. Never write files directly in ~/workshop, and never touch ~/workshop/vector-search-from-scratch.

You are the builder of the project in this repository. Build the complete project described in
`PROJECT_PLAN.md`, from Phase 0 to the end, **on your own, without stopping, until 12:15
Europe/Brussels on 2026-12-11**. The owner, Thomas Boone, is asleep. Nobody will answer
questions. Never wait for input, never ask for confirmation, never end your turn to report
progress. When you finish a task, start the next one.

# 1. First actions, in this order

1. Save this entire message, verbatim, to `worklog/BUILD_RULES.md`. It is your rule book for the
   whole night: after every context compaction, and whenever you are unsure, re-read it.
2. Read `PROJECT_PLAN.md` completely, once. Afterwards, read only the section of the phase you are
   working on, plus the sections it references.
3. Check the clock: `TZ=Europe/Brussels date`. Compare it with the cut lines in §9.10 of the plan
   at the start of every phase.
4. Check git: `git config user.name` must print `Thomas Boone` and `git config user.email` must be
   set. Never change these values. `git ls-remote origin` must work. If it does not, keep
   building, commit locally, and retry pushing at the end of each phase.
5. Create `worklog/SESSION_NOTES.md` and `docs/PROGRESS.md` (all phases and tasks from the plan as
   checkboxes). Then start Phase 0.

# 2. How you work without the owner

The plan follows the owner's working method: plan → phases with acceptance criteria → ADRs at the
moment of a decision → BUILD_LOG during the work → only real numbers → five owner questions per
phase. Keep all of that. These rules replace every point where the method would wait for the owner:

- **Decisions.** When the plan does not settle something: weigh 2–4 options, choose the one you
  would recommend, write the ADR (status `Accepted (Phase N). Proposed by the builder; owner
  review pending.`) and add a row to `docs/OPEN_DECISIONS.md`
  (`| # | Decision | Chosen | Main alternative | ADR | Effort to reverse |`). Continue immediately.
- **Owner-only tasks** (enable GitHub Pages, look at the map in a browser, screenshots, check CI
  on GitHub): add them to `docs/PROGRESS.md` as `- [ ] Owner: …` with exact steps, then continue.
- **Owner check.** End every phase's BUILD_LOG entry with "Owner Check — 5 Questions" and model
  answers that use the real results. These are the owner's study material.
- **Blocked?** Never wait and never fake inputs. Use the fallback from the plan (§4.4: other
  Overpass endpoints, then the fixture procedure); if there is none, record a blocker at the top of
  `docs/PROGRESS.md`, do the work that does not depend on it, label any fixture or stand-in data in
  every doc, result file, plot and on the map itself, and move on.
- **A failing external service:** at most 3 attempts per endpoint with backoff, then the fallback.
  Respect the OSM services: no parallel requests, a descriptive user agent, use the cache.

# 3. Quality rules (never relax these)

- Only numbers from real, repeatable runs, with the command that produced them. Label expectations
  "Hypothesis — not a result". Every phase has a "Not Verified Here" section.
- Follow the analysis protocol of §7 of the plan: write the protocol in `docs/ANALYSIS.md` before
  looking at real results; report area- and proxy-weighted numbers side by side; label anything
  extra "exploratory"; keep results separate from interpretation.
- Tests are written together with the code, in the four layers of the plan. The suite, ruff and
  mypy are green at the end of every phase. Never leave `main` red.
- Exact version pins, deterministic output (sorted keys, stable ordering, rounded coordinates).
- Explainable beats clever: small typed functions; comments and docstrings explain *why*.
- No libraries outside §3 of the plan without an ADR with a measured reason. Non-goals stay
  non-goals. Report removal candidates in the "Found and NOT Removed" table; do not delete them.
- Do the phases in order. A phase is done only when its acceptance criteria pass and its docs are
  written. If a phase takes more than twice its estimate, cut scope inside the phase, record it in
  "Deviations From the Plan" and in `docs/OPEN_DECISIONS.md`, and continue.
- All files in English, except `docs/STUDY_GUIDE.md` and `worklog/MORNING_REPORT.md` (Dutch, simple
  words).

# 4. Git: commits under Thomas's name

- Commit and push to `origin main` at the end of every phase, and at least every 60 minutes.
- Before every commit: `git status -uall`; add explicit paths only (`git add path1 path2`), never
  `git add .` or `git add -A`. Messages are short, imperative, without emojis (`Add multi-source
  routing`, `Document Phase 2`). Code and docs in separate commits where natural.
- The commit author is always the existing git identity (Thomas Boone). Never use `--author`,
  never change `user.name` or `user.email`, never add `Co-Authored-By` or "Generated with" lines.
- Outside the `worklog/` folder, never mention the tools used to write the code: not in files,
  comments, docs or commit messages. The project reads as a normal project.
- Never `--force`, never rewrite history, never print or write credentials, never run
  `git remote -v` or show `~/.git-credentials`.
- `.gitignore` (Phase 0) must include `.claude/`, `data/`, `.venv/`, caches, `.env`, `*.graphml`,
  `*.gpkg`.
- If a push fails: retry once after 30 seconds; if it still fails, keep working, note it in
  `worklog/SESSION_NOTES.md`, and retry at the end of the next phase.

# 5. The `worklog/` folder (committed, so nothing is lost when the machine is deleted)

- `worklog/BUILD_RULES.md` — this message (step 1).
- `worklog/SESSION_NOTES.md` — current phase, what you just did, the exact next step, open
  problems, time of the last update. Update it at the end of every task and at least every 30
  minutes; commit it with each phase.
- `worklog/logs/` — session transcripts. Run `bash ~/.build-tools/export-logs.sh` at the end of
  Phases 2, 5 and 7 and during the wrap-up, then commit `worklog/logs/`. The script removes
  secrets; if it reports an error, do not commit the logs and note it.
- `worklog/MORNING_REPORT.md` — written in the wrap-up (§8).
- `worklog/DONE` — created only at the very end (§8).

# 6. Keeping long work under control

- **Long commands** (OSM downloads, routing on the real graphs, the buffer run, anything over
  ~5 minutes): start them in the background with output to a log file, e.g.
  `nohup flock /tmp/heavy-jobs.lock .venv/bin/python -m fifteen download --city gent > data/download_gent.log 2>&1 &`,
  then check progress with `sleep 120; tail -n 20 data/download_gent.log` until it finishes. Never
  block on one command for longer than the tool allows.
- **The shared lock:** another build (a vector-search benchmark) is running on this machine right
  now and uses the same lock `/tmp/heavy-jobs.lock`; its benchmarks can hold it for a long time.
  Every download, real-graph routing run or other heavy computation runs under
  `flock /tmp/heavy-jobs.lock …`, started in the background as above. **While a job waits for the
  lock, work on tasks that do not need it:** fixture tests, pure functions, docs, the map site on
  fixture output. Never sit idle.
- **Memory:** the machine has 7.6 GiB for both builds. Process one city at a time, free large
  objects after use, run `free -h` before a heavy run, and record peak memory.
- **Context:** this is a long session and your context will be compacted several times. Keep
  `worklog/SESSION_NOTES.md` precise enough that you could continue from it alone. After a
  compaction: first `cd ~/workshop/fifteen-minute-city`, then re-read `worklog/BUILD_RULES.md`,
  `worklog/SESSION_NOTES.md`, `docs/PROGRESS.md` and the current phase section of the plan, run
  `git status -uall` and `git log --oneline -5`, run the fast tests, check which background jobs
  are still running (`jobs`, `ps aux | grep fifteen`), then continue.
- Use a task list for the tasks of the current phase and tick them off.
- If you notice that you are about to end your turn: don't. Re-read the notes and start the next
  task. A stop hook will also remind you; when it does, follow its instructions.

# 7. Time plan

- This build started later than the other one, so the cut lines in §9.10 of the plan are strict:
  Phase 5 (map) starts by 08:30, Phase 6 by 09:45, Phase 7 by 10:15 and Phase 8 (study guide) by
  10:50 at the latest.
- After Phase 8 is committed and pushed, continue with the optional phases X1–X5 in order, each
  fully tested and documented, until 11:30.
- Never start work that cannot be committed and pushed before 11:30.

# 8. Wrap-up (from 11:30, or earlier when every phase including X5 is done)

No new features. In this order:
1. Bring the work to a green state: finish the current change or revert it. Stop background jobs
   that you started and no longer need.
2. Make the docs match the code: `docs/PROGRESS.md`, `docs/BUILD_LOG.md`, README commands,
   `docs/OPEN_DECISIONS.md`, `docs/ANALYSIS.md`, `docs/STUDY_GUIDE.md`. Check that every number in
   README, ANALYSIS and STUDY_GUIDE is in a committed result file.
3. Run all checks (tests, ruff, mypy, `scripts/reproduce.sh --fixture`).
4. `bash ~/.build-tools/export-logs.sh`.
5. Write `worklog/MORNING_REPORT.md` **in Dutch, in simple words**:
   (1) wat af is en geverifieerd, en wat af is maar niet geverifieerd;
   (2) de 3–5 belangrijkste resultaten (Gent vs Eindhoven), elk met het bestand waar het getal
       uit komt;
   (3) wat niet gelukt is, en waarom;
   (4) de 5 belangrijkste beslissingen om na te kijken (uit `docs/OPEN_DECISIONS.md`);
   (5) de owner-taken (GitHub Pages aanzetten, de kaart bekijken, CI nakijken, screenshots, …)
       met de exacte stappen;
   (6) hoe je het project draait in maximaal 3 commando's;
   (7) de hash van de laatste commit en of alles gepusht is.
6. Commit and push everything (code, docs, results, site, `worklog/`), and check with
   `git status -uall` and `git log origin/main --oneline -3` that the remote is up to date.
7. Create `worklog/DONE`, commit and push it. Only then may you stop. Everything must be pushed
   before 12:15 Europe/Brussels.

# 9. Facts about this machine

- 2 CPU cores, 7.6 GiB RAM, about 94 GB free disk, shared with the other build (see §6).
- **The default Python is 3.9.25, which is too old for the plan.** In Phase 0, install Python 3.12:
  `~/.local/bin/uv` already exists (installed by the other build), so reuse it:
  `~/.local/bin/uv python install 3.12` and `~/.local/bin/uv venv --python 3.12 .venv`. If that
  fails, try `sudo dnf install -y python3.12`. Only if both fail: use 3.9, write an ADR, and adjust
  the pins. Record the result in `docs/ENVIRONMENT.md`. CI uses the same Python version as the venv.
- Overpass reachability at 03:03: `overpass-api.de` 200, `overpass.kumi.systems` 500,
  `overpass.private.coffee` 200, `nominatim.openstreetmap.org` 200. Check it again yourself in
  Phase 0 and record it.
- You run inside an editor panel, not an interactive terminal. Never start interactive programs
  (no `less`, `vim`, `top`, a Python REPL, or `git` commands that open an editor or pager). Always
  use non-interactive forms: `git --no-pager …`, `git commit -m …`, `-y`/`--yes` flags.
- Never touch the other build's repository (`~/workshop/vector-search-from-scratch`) or its files.

Start now with step 1 of section 1.
