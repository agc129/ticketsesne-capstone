---
title: "feat: Build the TicketSense capstone"
type: feat
status: active
date: 2026-12-21
---

# feat: Build the TicketSense capstone

## Summary

Fill Tasks 1-11 of `ReferenceNotebookForProject.ipynb` (the graded file) and copy the finished code into a FastAPI `main.py` with a one-page Streamlit UI. Functional work only: no test cases. Three parts are built at the same time.

## Key Technical Decisions

- **KTD1.** No test cases (user's choice). Task 12 stays empty: 4 marks, and one ❌ in the notebook's summary cell.
- **KTD2.** The notebook fixes every function name and return shape, so U2, U3 and U4 can be written without waiting for each other. Each part is its own file in `cells/`, merged into the notebook in U5, so no two parts edit the notebook at once.
- **KTD3.** Groq limits are per model. U2 runs on SMALL and U3 on LARGE, so they run at the same time. Each uses its own `TS_CACHE_DIR`, because the helper rewrites the whole cache file on every save; U5 merges the two caches.
- **KTD4.** Few-shot examples come from `POOL` only, and TEST runs once, after the prompts are final.
- **KTD5.** Key in `.env`, loaded with `uv run --env-file .env`, never committed.

## Implementation Units

### U1. Setup (first)

- **Files:** `pyproject.toml`, `.gitignore`, `.env`, `ReferenceNotebookForProject.ipynb`
- **Approach:** Python 3.15.3, installed and pinned by uv (`python-preference = "only-managed"`, so Homebrew and system Pythons are never used); `openai datasets "fastapi[standard]" httpx pydantic streamlit`; dev `ruff ty ipykernel nbclient`.
- **Verification:** Part 0 runs and both models show as available.

### U2. Classifier: Tasks 1-5 and 9 (parallel)

- **Files:** `cells/classifier.py`
- **Approach:** baseline, data splits, `TicketLabel`, three prompts, `WINNER` picked in code, async `classify_batch`.
- **Verification:** the comparison table prints and `WINNER` is set.

### U3. Agent: Tasks 6-8 (parallel)

- **Files:** `cells/agent.py`
- **Approach:** six tools, a JSON agent loop of at most 6 steps, then `verify` and `gate`.
- **Verification:** `AGENT_REPORT` shows accuracy of at least 0.80, 0 unverified facts and 0 policy violations.

### U4. API and UI: Task 11 (parallel)

- **Files:** `cells/api.py`, `ui.py`
- **Approach:** `make_app()` with `GET /healthz` and `POST /tickets`; any failure returns 200 and goes to a human. `ui.py` is a separate Streamlit page (the class notes ask for Streamlit) that posts to `/tickets`; FastAPI returns JSON only and renders no HTML.
- **Verification:** the app starts and `/docs` lists both routes.

### U5. Join and run (last)

- **Files:** `ReferenceNotebookForProject.ipynb`, `main.py`
- **Approach:** merge the cells and caches, run Task 10 (TEST on both models), run the whole notebook once from the cache, copy the code into `main.py`, delete `cells/`.
- **Verification:** TEST accuracy is at least 0.85; `uv run ruff check` is clean; `uv run ty check` shows no errors outside provided cells 8 and 11; a live request about a shipped order returns `SHARE_STATUS`; no `gsk_` in any file.

## Scope Boundaries

Not built: test cases, deployment, database, auth, Docker, CI, README.
