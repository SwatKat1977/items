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

A change to what someone may do applies on their very next request (ITEMS-35).

The Gateway asks Identity about the caller's permissions on every request and
keeps no copy, so an administrator's change takes effect straight away: no
logout, no waiting. Each test logs one person in **once** and keeps using that
same token while the administrator changes things around them, checking at
every step both the answer *and* what happened to the data:

* a refused write must leave the content exactly as it was,
* a permitted write must really be there afterwards.

The ways of changing what someone may do are tested separately: moving them to
another role, changing what their role grants, removing them from the project,
and deactivating them.

Deactivating is different from the others, by design: it ends their session, so
the same token is answered 401 ("who are you?") and not 403 ("not allowed"),
and signing in again is refused. Reactivating them does not bring the old token
back to life; they sign in again for a new one.
"""
from dataclasses import dataclass

import pytest
from api_core import expect_status
from items_helpers import (
    LoggedIn, Project, Role, User, add_member, create_member, create_project,
    create_role, log_in_as, read_content, unique_name)

pytestmark = pytest.mark.stack

# A fixture asks for another by naming it as a parameter, which pylint reads as
# hiding the fixture function of the same name.
# pylint: disable=redefined-outer-name

# Each step sends the same few things, so they read as plain sentences.
# pylint: disable=too-many-arguments, too-many-positional-arguments

FORBIDDEN = 403
UNAUTHORIZED = 401


# ---------------------------------------------------------------------------
# The person, logged in once
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Scenario:
    """A project with a member who may add sections, logged in once."""
    project: Project
    can_add: Role       # Read + Add/Modify: what the member starts with
    read_only: Role     # Read only: what they are moved to
    user: User
    me: LoggedIn        # the member's login: this one token is used throughout


@pytest.fixture
async def scenario(gateway, admin_session) -> Scenario:
    """A project, two roles, and a member with the first, logged in."""
    project = await create_project(gateway, admin_session)
    can_add = await create_role(gateway, admin_session, read=True,
                                add_modify=True)
    read_only = await create_role(gateway, admin_session, read=True)
    user = await create_member(gateway, admin_session, project, can_add)
    return Scenario(project=project, can_add=can_add, read_only=read_only,
                    user=user, me=await log_in_as(gateway, user))


# ---------------------------------------------------------------------------
# What the member tries, and what the data must show
# ---------------------------------------------------------------------------

async def _add_a_section(gateway, who: LoggedIn, project: Project):
    """Send a request to add a section; returns the reply and the name used."""
    name = unique_name("section")
    reply = await gateway.post(f"web/{project.id}/folders", headers=who.headers,
                               json={"parent_id": None, "name": name})
    return reply, name


async def expect_the_write_to_work(gateway, admin, who, project) -> None:
    """The person adds a section: it is accepted and it is really there."""
    reply, name = await _add_a_section(gateway, who, project)
    expect_status(reply, 200)
    names = {section["name"]
             for section in (await read_content(gateway, admin,
                                                project))["sections"]}
    assert name in names, "the write was accepted but the section is not there"


async def expect_the_write_to_be_refused(gateway, admin, who, project,
                                         status: int = FORBIDDEN) -> None:
    """The person tries to add a section: refused, and nothing changed."""
    before = await read_content(gateway, admin, project)
    reply, _ = await _add_a_section(gateway, who, project)
    expect_status(reply, status)
    assert await read_content(gateway, admin, project) == before, (
        "the write was refused but the content changed all the same")


async def expect_to_be_able_to_read(gateway, who, project) -> None:
    """The person reads the project's content."""
    expect_status(await gateway.get(f"web/{project.id}/testcases",
                                    headers=who.headers), 200)


async def expect_not_to_be_able_to_read(gateway, who, project,
                                        status: int = FORBIDDEN) -> None:
    """The person is refused when they try to read the project's content."""
    expect_status(await gateway.get(f"web/{project.id}/testcases",
                                    headers=who.headers), status)


# ---------------------------------------------------------------------------
# What the administrator does
# ---------------------------------------------------------------------------

async def move_to_role(gateway, admin, user: User, project: Project,
                       role: Role) -> None:
    """Give a member a different role."""
    expect_status(await gateway.patch(
        f"web/users/{user.id}/projects/{project.id}", headers=admin.headers,
        json={"role_id": role.id}), 200)


async def set_what_a_role_grants(gateway, admin, role: Role, *, read: bool,
                                 add_modify: bool) -> None:
    """Replace what a role grants for test cases (everyone who has it)."""
    expect_status(await gateway.patch(
        f"web/roles/{role.id}", headers=admin.headers,
        json={"permissions": [{"area": "test_cases", "can_read": read,
                               "can_add_modify": add_modify,
                               "can_delete": False}]}), 200)


async def remove_from_project(gateway, admin, user: User,
                              project: Project) -> None:
    """Take a member out of a project."""
    expect_status(await gateway.delete(
        f"web/users/{user.id}/projects/{project.id}", headers=admin.headers),
        200)


async def set_account_status(gateway, admin, user: User, status: int) -> None:
    """Deactivate (0) or reactivate (1) a user."""
    expect_status(await gateway.patch(
        f"web/users/{user.id}", headers=admin.headers,
        json={"account_status": status}), 200)


# ---------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------

async def test_moving_a_member_to_another_role_applies_on_their_next_write(
        gateway, admin_session, scenario):
    me, project = scenario.me, scenario.project

    await expect_the_write_to_work(gateway, admin_session, me, project)

    await move_to_role(gateway, admin_session, scenario.user, project,
                       scenario.read_only)
    await expect_the_write_to_be_refused(gateway, admin_session, me, project)
    await expect_to_be_able_to_read(gateway, me, project)

    await move_to_role(gateway, admin_session, scenario.user, project,
                       scenario.can_add)
    await expect_the_write_to_work(gateway, admin_session, me, project)


async def test_changing_what_a_role_grants_applies_on_the_next_write(
        gateway, admin_session, scenario):
    me, project = scenario.me, scenario.project

    await expect_the_write_to_work(gateway, admin_session, me, project)

    await set_what_a_role_grants(gateway, admin_session, scenario.can_add,
                                 read=True, add_modify=False)
    await expect_the_write_to_be_refused(gateway, admin_session, me, project)
    await expect_to_be_able_to_read(gateway, me, project)

    await set_what_a_role_grants(gateway, admin_session, scenario.can_add,
                                 read=True, add_modify=True)
    await expect_the_write_to_work(gateway, admin_session, me, project)


async def test_removing_a_member_applies_on_their_next_request(
        gateway, admin_session, scenario):
    me, project = scenario.me, scenario.project

    await expect_the_write_to_work(gateway, admin_session, me, project)

    await remove_from_project(gateway, admin_session, scenario.user, project)
    await expect_the_write_to_be_refused(gateway, admin_session, me, project)
    await expect_not_to_be_able_to_read(gateway, me, project)

    await add_member(gateway, admin_session, scenario.user, project,
                     scenario.can_add)
    await expect_to_be_able_to_read(gateway, me, project)
    await expect_the_write_to_work(gateway, admin_session, me, project)


async def test_deactivating_a_user_ends_their_session_and_stays_ended(
        gateway, admin_session, scenario):
    me, project, user = scenario.me, scenario.project, scenario.user

    await expect_the_write_to_work(gateway, admin_session, me, project)

    await set_account_status(gateway, admin_session, user, 0)
    await expect_the_write_to_be_refused(gateway, admin_session, me, project,
                                         status=UNAUTHORIZED)
    await expect_not_to_be_able_to_read(gateway, me, project,
                                        status=UNAUTHORIZED)
    expect_status(await gateway.post("web/sessions", json={
        "email_address": user.email, "password": user.password}), 401)

    # Reactivating lets them sign in again, but the old token stays dead.
    await set_account_status(gateway, admin_session, user, 1)
    await expect_the_write_to_be_refused(gateway, admin_session, me, project,
                                         status=UNAUTHORIZED)
    signed_in_again = await log_in_as(gateway, user)
    await expect_the_write_to_work(gateway, admin_session, signed_in_again,
                                   project)
