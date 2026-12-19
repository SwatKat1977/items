# ITEMS automation

API-level tests that run against a **running ITEMS stack** (Identity, CMS and
Gateway), sending real requests and checking the responses. They sit alongside
the services' unit tests, not in place of them: unit tests prove each service
on its own, these prove the services work *together*.

## Layout

| Path | What |
|---|---|
| `api_core/` | A small, **generic** library: send a request, check the reply. It knows nothing about ITEMS and **never imports from `items`**. |
| `items_helpers/` | The ITEMS-specific layer between the library and the tests: settings from the environment, logging in, and builders that make test data (projects, roles, users, membership, sections and test cases). Black-box too: it sends literal URLs and bodies and **never imports from `items`**. |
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

### Making test data

The builders in `items_helpers` make what a test needs through the Gateway, as
the administrator. Each one makes its own uniquely named data, so no test
depends on another or on a clean database, and each checks that the Gateway did
what was asked.

```python
from api_core import expect_status
from items_helpers import create_member, create_project, create_role, log_in_as

async def test_a_reader_cannot_add_a_section(gateway, admin_session):
    project = await create_project(gateway, admin_session)
    role = await create_role(gateway, admin_session, read=True)
    reader = await create_member(gateway, admin_session, project, role)
    as_reader = await log_in_as(gateway, reader)

    reply = await gateway.post(f"web/{project.id}/folders",
                               headers=as_reader.headers,
                               json={"parent_id": None, "name": "A"})
    expect_status(reply, 403)
```

| Builder | Makes |
|---|---|
| `create_project(gateway, admin)` | A project. The Gateway answers with no id, so it is found again by its (unique) name. |
| `create_role(gateway, admin, read=, add_modify=, delete=)` | A role with those Test Cases permissions. The Gateway refuses delete without read. |
| `create_user(gateway, admin)` | A user, in no project yet. |
| `add_member(gateway, admin, user, project, role=None)` | A membership, with a role or without one. |
| `create_member(gateway, admin, project, role=None)` | A user who is a member, in one line. |
| `log_in_as(gateway, user)` | The user logged in, ready to send as. |
| `create_section(gateway, admin, project, name=, parent=)` | One section, at the top level or inside another. A section's name only has to be unique among its siblings. |
| `create_sections(gateway, admin, project, tree)` | A whole tree of sections, parents first, returned by path (see below). |
| `create_case(gateway, admin, project, section=None, name=, description=)` | A test case, in a section or at the top level. |
| `read_content(gateway, who, project)` | Not a builder: reads every section and test case in a project back, sorted, as `{"sections": [...], "cases": [...]}`. Read before and after a request to check that it changed nothing (or changed what it should). |

A project with sections A > B > C and a test case in C is three short lines:

```python
project = await create_project(gateway, admin_session)
sections = await create_sections(gateway, admin_session, project,
                                 {"A": {"B": {"C": {}}}})
case = await create_case(gateway, admin_session, project, sections["A/B/C"])
```

`create_sections` takes a nested mapping (`{"A": {"B": {}, "C": {}}, "D": {}}`
makes A with B and C inside it, and D) and returns every section by its path:
`sections["A/B"]`. A section name cannot contain `/`, which separates the parts
of a path. The records returned are `Section(id, name, parent_id)` and
`Case(id, name, section_id)`; `section_id` is `None` at the top level.

Pass `name=` to choose a name, but a fixed name works **once**: the next run
meets the first run's data. Leave it out unless the name is the point.
Nothing is cleaned up afterwards: a test database is for testing, and a
throwaway stack is simply thrown away.

**If a test fails with `500` and "CMS service unavailable" (or "Identity
service unavailable")**, the Gateway gave up waiting for that service: it waits
2 seconds, and a write to the database can take longer when the machine is
busy. It is the machine, not the test, so run it again. If it keeps happening,
the machine or its disk is too slow for the stack to be tested on.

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

## The permission matrix

`tests/stack/test_permission_matrix.py` sends every test case and section route
as every kind of caller (no permissions, Read, Read + Add/Modify, Read +
Add/Modify + Delete, Read + Delete without Add/Modify, a member with no role,
someone who is not a member, and the administrator) and checks the answer. Two tables at the top of the file are the
whole of what is expected, written out by hand and not worked out from the
services:

| Table | Says |
|---|---|
| `ROUTES` | Which permission each route needs (Read, Add/Modify or Delete). |
| `HELD` | Which permissions each kind of caller has. |

A caller who holds what a route needs must be let in; any other must get a 403.
So if someone attaches the wrong permission to a route, or a role grants more or
less than it should, a pairing changes its answer and the test fails. Each
request also reads the project's content before and after: a refused request
must change nothing.

- **Being let in is not always a 200.** Deleting a section that holds test cases,
  without `cascade=true`, passes the permission check and is then refused by CMS
  with a 409. That route's `Route` entry says `allowed=409`, and it must change
  nothing either.
- **To cover a new route**, add a `Route` to `ROUTES` with the permission it
  needs, what it needs made first (`prepare`) and the request (`send`). It is
  then tried by every kind of caller.
- **Each test makes what it works on**, so none depends on another. The people
  and the project are made once for the file, so the whole matrix takes about a
  minute.

## Changes apply on the next request

`tests/stack/test_revocation.py` proves the Gateway keeps no copy of anyone's
permissions: it asks Identity on every request, so an administrator's change
applies straight away, with no logout. Each test logs one person in **once** and
keeps using that same token while the administrator changes things around them:

| The administrator... | The member's next write | Their next read |
|---|---|---|
| moves them to a read-only role, then back | refused (403), then allowed | allowed throughout |
| changes what their role grants, then back | refused (403), then allowed | allowed throughout |
| removes them from the project, then adds them back | refused (403), then allowed | refused (403), then allowed |
| deactivates them, then reactivates them | refused (**401**) | refused (**401**) |

Each step checks the answer **and** the data: a refused write must leave the
content as it was, and an allowed one must really be there.

Deactivating is different, by design: it ends the person's session, so the same
token is answered 401 ("who are you?") and not 403 ("not allowed"), and signing
in again is refused. Reactivating them does not bring the old token back; they
sign in again for a new one.
