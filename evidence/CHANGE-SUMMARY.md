# CHANGE SUMMARY — Core UI/UX & Bug Fixes: CSS readability, project-scoped issues, assignee filter & display

Date: 2026-12-24 (UTC) · Branch: `fix/ui-core-ux` · Application: **IssueTrack Lite**

## Scope

Four focused UI/UX and bug-fix changes based on `origin/main` (`6e4d9f7`):

- **A. CSS — white-on-white button text** (`.prj-list li button`, `.ws-list li button`):
  The project and workspace nav buttons had no explicit text color, inheriting
  the default browser style which rendered white on white (unreadable). Fixed by
  adding `color: var(--fg)` to the button rule. Also added a selected-state
  highlight (`.prj-list li button[aria-current="true"]`) with an accent
  background so the active project is visually distinct.

- **B. Project click → scoped Issues view**:
  Clicking a project in the Projects view now sets `selectedProject`, and
  `loadIssues()` automatically includes `project_id` in the API query when a
  project is selected. A context line (`#issues-context`) shows
  "Project: {name}" above the issue list. `renderProjects` manages the
  `aria-current` attribute so the CSS selected highlight works.

- **C. Assignee filter (`#f-assignee`)**:
  Added a new `<select id="f-assignee">` control in the issue-filter form,
  populated via `fillAssigneeSelects()` with workspace members. The
  `#issue-filters` submit handler now captures `$("f-assignee").value` into
  `issueFilters.assignee`, and `loadIssues()` appends `assignee` to the
  query string when set.

- **D. Issue detail — assignee display_name**:
  `openIssueDetail` now resolves `iss.assignee_id` to the member's
  `display_name` (via `members.find(...)`) and renders that in the detail
  dialog's `dl`. Falls back to the raw id if the member lookup fails, and
  renders "Unassigned" when `assignee_id` is null.

## Code change

| File | Change |
|---|---|
| `static/styles.css` | Added `color: var(--fg)` to `.ws-list li button, .prj-list li button` (line 37). Added `.prj-list li button[aria-current="true"]` accent-background rule (line 39). |
| `app/api.py` | `list_issues` now accepts `project_id: Optional[str]` query param; validates length ≤ 64; appends to WHERE clause. |
| `static/index.html` | Added `<p id="issues-context" class="context-note">` inside `#view-issues` (line 106). Added `<select id="f-assignee">` inside `#issue-filters` (line 135). |
| `static/app.js` | `issueFilters` object now includes `assignee`. `renderProjects` sets `aria-current="true"` on the selected project button. `loadIssues` reads `selectedProject` into `#issues-context` and adds `project_id` param. `fillAssigneeSelects` populates `#f-assignee`. `#issue-filters` submit handler captures `$("f-assignee").value` into `issueFilters.assignee`. `openIssueDetail` resolves `assignee_id` → `display_name`. |
| `tests/test_api_integration.py` | New `test_issue_list_project_id_filter`: creates two projects each with one issue, verifies unfiltered count = 2, filtered-by-p1 = 1, filtered-by-p2 = 1, and that an invalid (>64 char) `project_id` returns 400/422. |

## Test evidence

- `node --check static/app.js` → passes (exit 0).
- Full regression: **76 passed, 0 failed** (`python -m pytest -q`), up from 75
  baseline — 1 new test (`test_issue_list_project_id_filter`), zero regressions.
- Browser E2E verification (`python run.py`, sign-in with `e2e@test.com`):
  - **A.** Project and workspace buttons render with dark text on light
    background — readable (no more white-on-white).
  - **B.** Clicking "Alpha Project" in the Projects view navigates to the
    Issues view; `#issues-context` displays "Project: Alpha Project"; only
    the Alpha issue ("Alpha Bug 1") is listed, not the Beta issue.
  - **C.** The Assignee dropdown in `#issue-filters` shows
    "E2E Tester (ADMIN)" as an option (populated from workspace members).
  - **D.** Opening "Alpha Bug 1" in the issue-detail dialog shows
    **Assignee: E2E Tester** (resolved `display_name`), not the raw
    `assignee_id`.

## Commits

| SHA | Message |
|-----|---------|
| (this branch) | `fix(ui): CSS readability, project-scoped issues, assignee filter, and display_name in detail` |

---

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
---

# CHANGE SUMMARY — Bug Fix: `static/app.js` post-login routing (login E2E follow-up)

Date: 2026-12-24 (UTC) · Branch: `fix/ui-login-e2e` · Application: **IssueTrack Lite**

## Scope

The nested-form fix (`23e3f16`) unblocked the POST-based login path, but two
pre-existing bugs in `static/app.js` still prevented the dashboard from
appearing after sign-in:

1. **`currentWs` held the workspace object, not the id string.**
   `fetchMe()` set `currentWs = workspaces[0]` (the whole object) and
   `renderWsNav()` set `currentWs = ws` (the object). Subsequent API calls
   used `currentWs` in the URL path, so the browser stringified the object
   (`[object Object]`) and the `/members` call returned 404, leaving the UI
   in a broken state.

2. **`currentTab` was stuck on `"auth"` after `boot()`.**
   `boot()` calls `showView("auth")`, setting `currentTab = "auth"`. After
   login, `switchWorkspace()` called `showView(currentTab)` which
   re-displayed the auth view instead of the dashboard.

3. **`switchWorkspace()` was fire-and-forget in `fetchMe()`.**
   Without `await`, the navigation logic ran asynchronously and the UI
   could render before the workspace data was ready.

## Code change

`static/app.js` — four minimal, targeted edits (no other behaviour changed):

| Line (approx.) | Before | After |
|---|---|---|
| comment at `let currentWs` | `// {id,name}` | `// workspace id string` |
| `renderWsNav()` onclick | `currentWs = ws;` | `currentWs = ws.id;` |
| `fetchMe()` | `currentWs = workspaces[0];` | `currentWs = workspaces[0].id;` |
| `fetchMe()` | `switchWorkspace();` | `await switchWorkspace();` |
| `switchWorkspace()` top | *(no guard)* | `if (currentTab === "auth" \|\| currentTab === "pick") currentTab = "dash";` |

The `switchWorkspace` guard forces `currentTab` to `"dash"` whenever the
user arrives there from the auth or pick screen, so the post-login view
always shows the dashboard regardless of the previous `currentTab` value.

## Test evidence

- `node --check static/app.js` → passes (exit 0).
- Full regression: **75 passed, 0 failed** (`python -m pytest tests -q`).
- Browser E2E (manual, `python run.py`, sign-in with `admin@example.com` /
  `admin12345`):
  - `POST /api/auth/login` → HTTP 200, credentials in JSON body, no
    `?email=` or `?password=` in the URL.
  - `localStorage.it_token` set after sign-in.
  - Auth view (`#view-auth`) is **hidden** post-login.
  - **Dashboard visible** immediately after sign-in (not stuck on sign-in).
  - No fatal console errors on page load.

## Commits

| SHA | Message |
|-----|---------|
| (this branch) | `fix: currentWs id string and post-login routing for login E2E` |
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
