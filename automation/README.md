# ITEMS automation

API-level tests that run against a **running ITEMS stack** (Identity, CMS and
Gateway), sending real requests and checking the responses. They sit alongside
the services' unit tests, not in place of them: unit tests prove each service
on its own, these prove the services work *together*.

## Layout

| Path | What |
|---|---|
| `api_core/` | A small, **generic** library: send a request, check the reply. It knows nothing about ITEMS and **never imports from `items`**. |
| `items_helpers/` | The ITEMS-specific layer between the library and the tests: settings from the environment, logging in and what to send afterwards (more builders follow). Black-box too: it sends literal URLs and bodies and **never imports from `items`**. |
| `tests/core/` | Tests of `api_core` itself. They run against a tiny local server, so they need no ITEMS stack. |
| `tests/helpers/` | Tests of `items_helpers`. They run against a tiny pretend Gateway, so they need no ITEMS stack either. |
| `tests/stack/` | Tests that need a running stack (marked `stack`). This is where the ITEMS tests live: what each route should do. Its `conftest.py` provides the fixtures below. |

Tests are **black-box**: they send literal URLs and bodies and import nothing
from `items`, so a test fails if the contract changes by accident.

## Running

Install (the repo's `venv` is fine):

```bash
pip install -r requirements/requirements_automation.txt
```

The library's and helpers' own tests (no stack needed). Run from this folder:

```bash
cd automation
python -m pytest
```

The stack tests need Identity, CMS and the Gateway running with a database you
are happy to have test data added to:

```bash
ITEMS_ADMIN_PASSWORD=<the administrator's password> python -m pytest -m stack
```

| Setting | Default |
|---|---|
| `ITEMS_GATEWAY_URL` | `http://127.0.0.1:7050/` |
| `ITEMS_ADMIN_EMAIL` | `admin@localhost` |
| `ITEMS_ADMIN_PASSWORD` | none: the stack tests that need it are **skipped** without it |

`pytest.ini` leaves the `stack` tests out of a plain run (`-m "not stack"`), so
a plain `python -m pytest` never needs a stack.

## Writing a test

The fixtures in `tests/stack/conftest.py`:

| Fixture | What you get |
|---|---|
| `settings` | Where the stack is and who the administrator is (from the table above). |
| `gateway` | A client for the Gateway, open for the whole run. |
| `admin` | The administrator's email and password, as the login route takes them. Skips the test if `ITEMS_ADMIN_PASSWORD` is not set. |
| `admin_session` | The administrator, **freshly logged in for this test**: send with `headers=admin_session.headers`. |

```python
from api_core import expect_json, expect_status

pytestmark = pytest.mark.stack

async def test_the_administrator_can_list_projects(gateway, admin_session):
    projects = await gateway.get("web/projects",
                                 headers=admin_session.headers)
    expect_status(projects, 200)
    assert isinstance(expect_json(projects, "projects"), list)
```

To log in as someone else, use `log_in` from `items_helpers`:

```python
from items_helpers import log_in

person = await log_in(gateway, "someone@example.com", "their-password")
await gateway.get("web/projects", headers=person.headers)
```

**One session per person.** The Gateway keeps one session per email address,
and logging in again ends the earlier one. That is why `admin_session` logs in
again for every test instead of sharing one login for the run: a test that logs
in as the administrator itself cannot end another test's session. Log in as the
person a test is about, once, and use that for the test.

- `expect_status(reply, 200)` and `expect_json(reply, "a.b.0.c", expected)`
  return what they checked, so a value can be used in the next request.
- A failed check says what was sent and what came back (method, URL, query,
  headers, body, status and response body), with tokens and passwords hidden.
- A service that cannot be reached comes back as a reply, not an exception
  (`expect_no_response(reply)` checks for it).
- Tests and fixtures are `async def`; they share one event loop and one HTTP
  session for the whole run (see `pytest.ini`).
