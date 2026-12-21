# CHANGE SUMMARY — Bug Fix: Browser login E2E failure (FR-002 / AC-002) from nested forms

Date: 2026-12-21 (UTC) · Branch: `fix/ui-login-e2e` · Application: **IssueTrack Lite**

## Scope

Browser login E2E (`FR-002` / `AC-002`) was failing because the web UI contained
**nested `<form>` elements** in `static/index.html`. The issue-detail dialog's
`<form id="detail-form">` wrapped the comment form
`<form id="comment-form">`, which is invalid HTML. Browsers silently omit a form
nested inside another form from the parsed DOM, so the `#comment-form` element
was missing at runtime. As a result, `$("comment-form").addEventListener` at
`static/app.js` ~line 429 threw
`TypeError: Cannot read properties of null (reading 'addEventListener')`
(`$("comment-form")` returned `null`).

That exception interrupted script execution before it could reach the
`login-form` submit handler (~line 474). With no JS handler attached to the
login form, the browser fell back to a **native GET submission**, sending the
credentials as URL query parameters
(`GET /?email=...&password=...`) instead of a `POST /auth/login` request —
exactly the failure mode called out by `FR-002` / `AC-002`.

The fix removes the nested form so the page parses cleanly and all UI handlers
attach, restoring the POST-based login with the token stored in `localStorage`
(no credentials in the URL).

## Code change

`static/index.html` — the `#issue-detail` `<dialog>` previously had
`#comment-form` inside `#detail-form`. Restructured so `#comment-form` is a
**sibling** of `#detail-form` (moved outside it, directly under the dialog).
`#detail-form` now closes before the comments heading/list and the
`#comment-form` open. The comment form still lives inside the dialog, so it
shows/hides with the issue detail view, but it is no longer nested inside
another `<form>`, eliminating the invalid nested-forms HTML. No other markup,
CSS classes, or element ids were changed.

`static/app.js` — one defensive guard added to the comment-form submit handler
(~line 429): it now returns early with a "No issue selected." status when
`#issue-detail` has no `dataset.issueId`. This is a no-op for the normal flow
(a comment is only ever posted after an issue detail is opened) and makes the
handler robust regardless of the dialog's state. No other JS behavior changed.

## Test evidence

- `node --check static/app.js` → passes (exit 0).
- Full regression run: **75 passed, 0 failed** (`python -m pytest tests -q`)
  — zero regression.
- Browser login E2E verification (`python run.py`, then manual sign-in with
  `admin@example.com` / `admin12345`):
  - `POST /api/auth/login` → **HTTP 200 OK** (`auth.login.ok` logged), with
    credentials in the JSON request body — no credentials in the URL query
    string.
  - Followed by `GET /api/me` → **HTTP 200 OK** using the returned Bearer
    token, which the client stores via `localStorage.setItem("it_token", token)`.
  - The `#comment-form` element now resolves in the DOM (no
    `TypeError: Cannot read properties of null`), so the script runs to
    completion and the `login-form` submit handler attaches.

## Commits

| SHA | Message |
|-----|---------|
| (this branch) | `fix: remove nested comment form to restore browser login E2E` |

---

# CHANGE SUMMARY — Bug Fix: Syntax error in static/app.js breaks all UI script handlers

Date: 2026-12-24 (UTC) · Branch: `fix/app-js-syntax` · Application: **IssueTrack Lite**

## Scope

`static/app.js` had a syntax error (unbalanced closing parenthesis, `node --check`
→ `SyntaxError: Unexpected token ')'`) at line 390 in the issue-detail comments
loop. Because the entire script failed to parse, **no event handlers attached at
all** — the login form fell back to native GET submission with credentials in the
URL query string, and every other UI interaction (issue create/edit, comments,
logout, etc.) was dead.

Minimal one-character fix; no API behavior, template, or asset-served
Content-Type (PR #2) was changed.

## Code change

`static/app.js` line 390 — the `cl.appendChild(el("li", ...))` call in the
issue-detail comments rendering loop had one extra `)`:

- Before: `cl.appendChild(el("li", {}, el("strong", { text: author + " · " }), el("span", { text: c.created_at }), el("div", { text: c.body })));`
- After:  `cl.appendChild(el("li", {}, el("strong", { text: author + " · " }), el("span", { text: c.created_at }), el("div", { text: c.body })));`

(Removed the single surplus `)` so the three nested `el(...)` calls plus
`appendChild(...)` are all closed exactly once.)

## Test evidence

- `node --check static/app.js` → passes (exit 0; previously
  `SyntaxError: Unexpected token ')'` at line 390).
- Full regression run: **75 passed, 0 failed** (`python -m pytest tests -q`)
  — zero regression.
- UI login verification: `POST /auth/login` with `admin@example.com` /
  `admin12345` succeeds (HTTP 200, JSON `{token, user}`); the client script now
  parses and attaches the `login-form` submit handler, which calls
  `ev.preventDefault()` and issues a **POST** to `/auth/login` with the
  credentials in the JSON request body — credentials never appear in URL query
  params. The token is stored via
  `localStorage.setItem("it_token", token)` (no query-string auth anywhere in
  the code).

## Commits

| SHA | Message |
|-----|---------|
| (this PR) | `fix: remove extra parenthesis in static/app.js issue comments loop` |

---

# CHANGE SUMMARY — Bug Fix: Web UI serves HTML as JSON (broken frontend)



Date: 2026-12-21 (UTC) · Branch: `fix/static-content-type` · Application: **IssueTrack Lite**

## Scope

Fixed two related bugs that broke the web UI at `GET /`:

1. `app/main.py` — the `/`, `/app.js`, and `/styles.css` routes returned plain
   Python `str`, which FastAPI serializes as `application/json` (body was a JSON
   string like `"<!doctype html>..."`), so the browser showed raw escaped HTML
   instead of the IssueTrack Lite UI and assets did not load correctly.
2. `run.py` — `os.path.dirname` was applied twice for both the `sys.path`
   insert and the default `IT_DB_PATH`, pointing the DB at a parent
   `data/issuetrack.db` instead of `<repo>/data/issuetrack.db`.

No API behavior was changed.

## Code change

`app/main.py`:
- `/` now returns `HTMLResponse(fh.read())` → `Content-Type: text/html; charset=utf-8`
- `/app.js` now returns `Response(fh.read(), media_type="application/javascript")`
- `/styles.css` now returns `Response(fh.read(), media_type="text/css")`
- Added `HTMLResponse, Response` to the `fastapi.responses` import.

`run.py`:
- `_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))` (single dirname)
  used for both `sys.path.insert(0, _REPO_ROOT)` and the default
  `IT_DB_PATH = os.path.join(_REPO_ROOT, "data", "issuetrack.db")`.

## Test evidence

- Full regression run: **75 passed, 0 failed** (`python -m pytest tests -q`)
  — zero regression.
- Manual verification via `python run.py` + curl:
  - `GET /` → `content-type: text/html; charset=utf-8`, body starts with
    `<!doctype html>` (login UI renders, no JSON wrapper)
  - `GET /app.js` → `content-type: application/javascript`
  - `GET /styles.css` → `content-type: text/css; charset=utf-8`
  - `GET /api/ping` → `{"ping":"pong"}` (unchanged)
  - Default DB now created at `<repo>/data/issuetrack.db`

## Commits

| SHA | Message |
|-----|---------|
| (this PR) | `fix: serve static UI content with correct Content-Type and fix DB path in run.py` |

---

# CHANGE SUMMARY — Feature Issue #1: Add /api/ping health check endpoint

Date: 2026-11-29 (UTC) · Branch: `feat/ping-endpoint` · Application: **IssueTrack Lite**

## Scope

New public, unauthenticated endpoint `GET /api/ping` that returns a simple
liveness payload. No other API behavior was changed.

- Response (HTTP 200, `application/json`):
  ```json
  {"ping": "pong"}
  ```
- No Bearer token / login required (public, unauthenticated — verified with
  a deliberately malformed Authorization header, still HTTP 200).

## Code change

`app/api.py` — new `ping()` handler under the existing `/api` router, placed
directly alongside the `/health` and `/version` scaffolding:

```python
@router.get("/ping")
def ping():
    return {"ping": "pong"}
```

No changes to `app/main.py`, `app/domain.py`, `app/schemas.py`, or any
other module.

## Test evidence

- `tests/test_api_integration.py` — new
  `test_ping_public_unauthenticated`: asserts `GET /api/ping` returns HTTP 200
  and the exact payload `{"ping": "pong"}`, with no auth headers attached.
- Full regression run: **75 passed, 0 failed** (`python -m pytest tests -q`)
  — the 74 pre-existing tests remain green (zero regression) plus the new
  test.

---

# CHANGE SUMMARY — Issue #5: Add /api/version metadata endpoint

Date: 2026-11-20 (UTC) · Branch: `feat/version-endpoint` · Application: **IssueTrack Lite**

## Scope

New public, unauthenticated endpoint `GET /api/version` that returns
application version metadata. No other API behavior was changed.

- Response (HTTP 200):
  ```json
  {"app": "IssueTrack Lite", "version": "0.2.4", "status": "active"}
  ```
- No Bearer token / login required (public).

## Code change

`app/api.py` — new `version()` handler under the existing `/api` router,
placed alongside the `/health` scaffolding:

```python
@router.get("/version")
def version():
    return {"app": "IssueTrack Lite", "version": "0.2.4", "status": "active"}
```

## Test evidence

- `tests/test_api_integration.py` — new
  `test_version_public_unauthenticated`: asserts `GET /api/version`
  returns HTTP 200 and the exact payload above.
- Full regression run: all tests pass, zero regressions
  (`python -m pytest -q`).

---

# CHANGE SUMMARY — Issue #1: Enforce Minimum Length & Whitespace Trimming on Issue Title

Date: 2026-11-20 (UTC) · Branch: `feat/issue-1-title-validation` · Application: **IssueTrack Lite**

## Scope

Enforce a minimum issue-title length (3 non-whitespace characters after
stripping leading/trailing whitespace) on issue **create** and **update** so
that tasks cannot be accidentally created with single-character typos or
whitespace-only strings. No other API behavior or product scope was changed.

## Validation rules enforced

| # | Rule | Result |
|---|------|--------|
| 1 | Valid titles (e.g. `Fix login bug`, `API`, `abc`) | Accepted, HTTP 201 (create) / 200 (update) |
| 2 | Empty title (`""`) | Rejected, HTTP 422 `VALIDATION_ERROR` |
| 3 | Whitespace-only title (`"   "`) | Rejected, HTTP 422 `VALIDATION_ERROR` |
| 4 | Title with < 3 characters (`"ab"`) | Rejected, HTTP 422 `VALIDATION_ERROR` |
| 5 | Padded short title (`"  x  "`) | Rejected, HTTP 422 `VALIDATION_ERROR` (leading/trailing whitespace also rejected per existing `validate_str` non-blank rule) |
| 6 | Titles >= 3 chars continue to be accepted | Unchanged behavior preserved |

Endpoints affected:

- `POST /api/workspaces/{workspace_id}/issues`
- `PATCH /api/workspaces/{workspace_id}/issues/{issue_id}`

## Code change

`app/api.py` — minimum-length rule for the `title` field:

- New module-level constant `MIN_ISSUE_TITLE = 3` (next to the existing
  `MAX_ISSUE_TITLE = 200`), so the threshold is explicit and reusable.
- `create_issue`: the `title` validation call was widened from
  `validate_str(payload.title, "title", 1, MAX_ISSUE_TITLE)` to
  `validate_str(payload.title, "title", MIN_ISSUE_TITLE, MAX_ISSUE_TITLE)`.
- `patch_issue`: same widening for the PATCH path, so updates are held to the
  same rule as creates.

The actual enforcement already lives in the shared domain helper
`app/domain.py::validate_str(value, field, min_len, max_len, ...)`, which:

- rejects leading/trailing whitespace (`value != value.strip()`),
- rejects blank/whitespace-only values (`value.strip() == ""`),
- enforces `min_len <= len(value) <= max_len`.

Because the endpoint code already routed through `validate_str`, the only
change needed was widening the `min_len` argument from `1` to `3` (via the
named `MIN_ISSUE_TITLE` constant) at both call sites — no changes to
`app/domain.py`, `app/schemas.py`, or any DB layer were required.

## Test evidence

- `tests/test_unit_domain.py` — new
  `TestValidators::test_issue_title_min_length_rule`: asserts
  `MIN_ISSUE_TITLE == 3`; valid titles (`Fix login bug`, `API`, `abc`) pass
  `validate_str` with the new bounds; `""`, `"   "`, `"ab"`, `"  x  "` are
  all rejected with `Validation`.
- `tests/test_api_integration.py` — new
  `test_issue_title_min_length_validation`: end-to-end coverage over both
  affected endpoints, verifying HTTP 201/200 acceptance for valid titles and
  HTTP 422 `VALIDATION_ERROR` for each rejected case, plus confirmation that
  a rejected PATCH leaves the original title unchanged.
- Existing tests in `tests/test_api_integration.py` that happened to use
  sub-3-character placeholder titles (`"x"`, `"t"`, `"t2"`) in unrelated
  assertions (archived-project 409 check, default-field checks, unknown-project
  404 check, bad-`due_date`/`type`/`priority` 422 checks, past-date 201 check,
  activity-vocabulary test, strict `due_date` test) were updated to valid
  >=3-character titles (`"arched-write"`, `"tst"`, `"new-title"`) so those
  tests exercise exactly the fields they were written to test, without being
  short-circuited by the new title rule. No test assertions about the
  *tested fields* were weakened.
- Full regression run: **66 passed, 0 failed**
  (`python -m pytest tests/ -q`).

## Commits

| SHA | Message |
|-----|---------|
| (this PR) | `feat(issue-1): enforce minimum issue title length of 3 non-whitespace chars` |

## Release candidate status

All 6 validation rules verified at the unit and API-integration level; full
regression suite green (66/66); no unrelated behavior changes.
