"""
Copyright 2025-2026 Integrated Test Management Suite Development Team

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

Who may do what to test cases and sections (ITEMS-34).

Every test case and section route is sent by every kind of caller, through the
real Gateway, Identity and CMS. The two tables below are the whole of what is
expected, and they are written out here, not worked out from the services:

* ``ROUTES``: which permission each route needs.
* ``HELD``: which permissions each kind of caller has.

A caller that holds the permission a route needs must be let in; any other
caller must get a 403. So if someone attaches the wrong permission to a route,
or changes what a role grants, some pairing here changes its answer and fails.

Whatever the answer, the content is read before and after (``read_content``):
a refused request must change nothing, and a permitted one that is meant to
change something must change it. Being let in is not always a 200: deleting a
section that holds test cases without ``cascade=true`` passes the permission
check and is then refused by CMS with a 409, which must also change nothing.

Each test makes the section or test case it works on, so none depends on
another or leaves the next one anything to trip over. The people and the
project are made once for the file.
"""
from dataclasses import dataclass
from typing import Awaitable, Callable

import pytest
from api_core import ApiClient, Reply, describe
from items_helpers import (
    Case, LoggedIn, Project, Section, create_case, create_member,
    create_project, create_role, create_section, create_user, log_in,
    log_in_as, read_content, unique_name)

pytestmark = pytest.mark.stack

# A fixture asks for another by naming it as a parameter, which pylint reads as
# hiding the fixture function of the same name.
# pylint: disable=redefined-outer-name

READ = "read"
ADD_MODIFY = "add_modify"
DELETE = "delete"

FORBIDDEN = 403
ADMINISTRATOR = "administrator"

# Who has what. The first five are members with a role that grants exactly
# this (Read + Delete, without Add/Modify, is there to show that neither
# permission stands in for the other); the next two are people the project does
# not give any role to; the administrator is let in by Identity without a
# role.
HELD: dict[str, frozenset[str]] = {
    "no-permissions": frozenset(),
    "read": frozenset({READ}),
    "read+add-modify": frozenset({READ, ADD_MODIFY}),
    "read+add-modify+delete": frozenset({READ, ADD_MODIFY, DELETE}),
    "read+delete": frozenset({READ, DELETE}),
    "member-without-a-role": frozenset(),
    "not-a-member": frozenset(),
    ADMINISTRATOR: frozenset({READ, ADD_MODIFY, DELETE}),
}
ROLED = ("no-permissions", "read", "read+add-modify",
         "read+add-modify+delete", "read+delete")


# ---------------------------------------------------------------------------
# The people and the project
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class World:
    """The project, and everyone who will try the routes (but the admin)."""
    project: Project
    logins: dict[str, LoggedIn]


@pytest.fixture(scope="module")
async def world(gateway, admin) -> World:
    """One project, with one member for every role, and two who have none.

    Made once for the file. The administrator's login used to make them is not
    kept: each test logs in again for itself (see ``admin_session``).
    """
    boss = await log_in(gateway, admin["email_address"], admin["password"])
    project = await create_project(gateway, boss)

    logins = {}
    for name in ROLED:
        role = await create_role(
            gateway, boss, read=READ in HELD[name],
            add_modify=ADD_MODIFY in HELD[name], delete=DELETE in HELD[name])
        member = await create_member(gateway, boss, project, role)
        logins[name] = await log_in_as(gateway, member)

    roleless = await create_member(gateway, boss, project, None)
    logins["member-without-a-role"] = await log_in_as(gateway, roleless)
    outsider = await create_user(gateway, boss)
    logins["not-a-member"] = await log_in_as(gateway, outsider)
    return World(project=project, logins=logins)


# ---------------------------------------------------------------------------
# What each route works on, and how it is sent
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Things:
    """What a route is sent against: whichever of these it uses."""
    case: Case | None = None
    section: Section | None = None
    other_section: Section | None = None


Prepare = Callable[[ApiClient, LoggedIn, Project], Awaitable[Things]]
Send = Callable[[ApiClient, dict, Project, Things], Awaitable[Reply]]


async def nothing(_gateway, _admin, _project) -> Things:
    """For a route that needs nothing made first."""
    return Things()


async def a_case(gateway, admin, project) -> Things:
    """A test case, at the top level."""
    return Things(case=await create_case(gateway, admin, project))


async def a_case_and_a_section(gateway, admin, project) -> Things:
    """A test case, and a section to move it into."""
    return Things(case=await create_case(gateway, admin, project),
                  other_section=await create_section(gateway, admin, project))


async def a_section(gateway, admin, project) -> Things:
    """A section with nothing in it."""
    return Things(section=await create_section(gateway, admin, project))


async def two_sections(gateway, admin, project) -> Things:
    """A section, and another to move it into."""
    return Things(section=await create_section(gateway, admin, project),
                  other_section=await create_section(gateway, admin, project))


async def a_section_with_a_case(gateway, admin, project) -> Things:
    """A section that holds a test case."""
    section = await create_section(gateway, admin, project)
    return Things(section=section,
                  case=await create_case(gateway, admin, project, section))


@dataclass(frozen=True)
class Route:
    """One route: what it needs, what it is sent against, and how it answers.

    ``allowed`` is the status for a caller who may use it (200 unless the
    route refuses the request for another reason), and ``changes`` is whether
    that request is meant to change the content.
    """
    name: str
    needs: str
    prepare: Prepare
    send: Send
    allowed: int = 200
    changes: bool = True


def _query(project: Project) -> str:
    return f"?project_id={project.id}"


ROUTES = [
    Route("list-test-cases", READ, nothing, changes=False,
          send=lambda gw, h, p, t: gw.get(
              f"web/{p.id}/testcases", headers=h)),
    Route("get-a-test-case", READ, a_case, changes=False,
          send=lambda gw, h, p, t: gw.get(
              f"web/testcases/{t.case.id}{_query(p)}", headers=h)),
    Route("create-a-test-case", ADD_MODIFY, nothing,
          send=lambda gw, h, p, t: gw.post(
              f"web/{p.id}/testcases", headers=h,
              json={"folder_id": None, "name": unique_name("case"),
                    "description": ""})),
    Route("modify-a-test-case", ADD_MODIFY, a_case,
          send=lambda gw, h, p, t: gw.patch(
              f"web/testcases/{t.case.id}{_query(p)}", headers=h,
              json={"name": unique_name("renamed"), "description": "new"})),
    Route("move-a-test-case", ADD_MODIFY, a_case_and_a_section,
          send=lambda gw, h, p, t: gw.post(
              f"web/testcases/{t.case.id}/move{_query(p)}", headers=h,
              json={"folder_id": t.other_section.id})),
    Route("delete-a-test-case", DELETE, a_case,
          send=lambda gw, h, p, t: gw.delete(
              f"web/testcases/{t.case.id}{_query(p)}", headers=h)),
    Route("create-a-section", ADD_MODIFY, nothing,
          send=lambda gw, h, p, t: gw.post(
              f"web/{p.id}/folders", headers=h,
              json={"parent_id": None, "name": unique_name("section")})),
    Route("rename-a-section", ADD_MODIFY, a_section,
          send=lambda gw, h, p, t: gw.patch(
              f"web/folders/{t.section.id}{_query(p)}", headers=h,
              json={"name": unique_name("renamed")})),
    Route("move-a-section", ADD_MODIFY, two_sections,
          send=lambda gw, h, p, t: gw.post(
              f"web/folders/{t.section.id}/move{_query(p)}", headers=h,
              json={"parent_id": t.other_section.id})),
    Route("delete-an-empty-section", DELETE, a_section,
          send=lambda gw, h, p, t: gw.delete(
              f"web/folders/{t.section.id}{_query(p)}", headers=h)),
    Route("delete-an-empty-section-with-cascade", DELETE, a_section,
          send=lambda gw, h, p, t: gw.delete(
              f"web/folders/{t.section.id}{_query(p)}&cascade=true",
              headers=h)),
    # Delete is needed whether or not cascade is sent. Allowed in, this one is
    # then refused by CMS because the section holds a test case.
    Route("delete-a-section-with-cases", DELETE, a_section_with_a_case,
          allowed=409, changes=False,
          send=lambda gw, h, p, t: gw.delete(
              f"web/folders/{t.section.id}{_query(p)}", headers=h)),
    Route("delete-a-section-with-cases-with-cascade", DELETE,
          a_section_with_a_case,
          send=lambda gw, h, p, t: gw.delete(
              f"web/folders/{t.section.id}{_query(p)}&cascade=true",
              headers=h)),
]


# ---------------------------------------------------------------------------
# The matrix
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("caller", list(HELD))
@pytest.mark.parametrize("route", ROUTES, ids=lambda route: route.name)
async def test_each_caller_gets_the_answer_their_permissions_give(
        gateway, world, admin_session, route, caller):
    who = (admin_session if caller == ADMINISTRATOR
           else world.logins[caller])
    project = world.project
    things = await route.prepare(gateway, admin_session, project)
    before = await read_content(gateway, admin_session, project)

    reply = await route.send(gateway, who.headers, project, things)

    after = await read_content(gateway, admin_session, project)
    if route.needs in HELD[caller]:
        assert reply.status_code == route.allowed, (
            f"{caller} holds {route.needs}, so {route.name} should answer "
            f"{route.allowed}\n{describe(reply)}")
        if route.changes:
            assert after != before, (
                f"{route.name} answered {route.allowed} but changed nothing")
        else:
            assert after == before, (
                f"{route.name} is not meant to change anything, but did")
    else:
        assert reply.status_code == FORBIDDEN, (
            f"{caller} does not hold {route.needs}, so {route.name} should "
            f"be refused with {FORBIDDEN}\n{describe(reply)}")
        assert after == before, (
            f"{route.name} was refused with {FORBIDDEN} but changed the "
            f"content all the same")
