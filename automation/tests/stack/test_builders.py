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

The test-data builders, against a real stack.

Each one is checked by asking the Gateway what it now holds, not by trusting
what the builder returned.
"""
import pytest
from api_core import expect_json, expect_status
from items_helpers import (
    add_member, create_member, create_project, create_role, create_user,
    log_in_as, unique_name)

pytestmark = pytest.mark.stack


def _ids(listing_reply, key: str) -> list:
    return [entry["id"] for entry in expect_json(listing_reply, key)]


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

async def test_a_project_is_in_the_list_with_the_id_the_helper_found(
        gateway, admin_session):
    project = await create_project(gateway, admin_session)

    listing = await gateway.get("web/projects", headers=admin_session.headers)
    expect_status(listing, 200)
    assert {"id": project.id, "name": project.name} in expect_json(
        listing, "projects")


async def test_two_projects_never_share_a_name_or_an_id(
        gateway, admin_session):
    first = await create_project(gateway, admin_session)
    second = await create_project(gateway, admin_session)
    assert first.name != second.name
    assert first.id != second.id


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("read, add_modify, delete", [
    (False, False, False),
    (True, False, False),
    (True, True, False),
    (True, True, True)])
async def test_a_role_has_the_test_case_permissions_it_was_given(
        gateway, admin_session, read, add_modify, delete):
    role = await create_role(gateway, admin_session, read=read,
                             add_modify=add_modify, delete=delete)
    assert (role.read, role.add_modify, role.delete) == (
        read, add_modify, delete)

    reply = await gateway.get(f"web/roles/{role.id}",
                              headers=admin_session.headers)
    expect_status(reply, 200)
    expect_json(reply, "name", role.name)
    grid = {entry["area"]: entry
            for entry in expect_json(reply, "permissions")}
    assert grid["test_cases"] == {"area": "test_cases", "can_read": read,
                                  "can_add_modify": add_modify,
                                  "can_delete": delete}


async def test_a_role_has_the_name_it_was_given(gateway, admin_session):
    name = unique_name("named-by-the-test")   # a fixed name would only work once
    role = await create_role(gateway, admin_session, read=True, name=name)
    assert role.name == name

    reply = await gateway.get(f"web/roles/{role.id}",
                              headers=admin_session.headers)
    expect_json(reply, "name", name)


async def test_two_roles_never_share_a_name_or_an_id(gateway, admin_session):
    first = await create_role(gateway, admin_session, read=True)
    second = await create_role(gateway, admin_session, read=True)
    assert first.name != second.name
    assert first.id != second.id


async def test_a_role_that_can_delete_but_not_read_is_refused(
        gateway, admin_session):
    """Delete implies Read: the helper must not hide the refusal."""
    with pytest.raises(AssertionError, match="expected status 201 but got 400"):
        await create_role(gateway, admin_session, delete=True)


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

async def test_a_user_can_log_in_with_the_password_the_helper_returned(
        gateway, admin_session):
    user = await create_user(gateway, admin_session)

    person = await log_in_as(gateway, user)

    assert person.email == user.email
    expect_status(await gateway.get("web/projects", headers=person.headers),
                  200)


async def test_a_user_is_found_by_the_id_the_helper_returned(
        gateway, admin_session):
    user = await create_user(gateway, admin_session, name="named-by-the-test")

    reply = await gateway.get(f"web/users/{user.id}",
                              headers=admin_session.headers)
    expect_status(reply, 200)
    expect_json(reply, "email_address", user.email)
    expect_json(reply, "display_name", "named-by-the-test")


async def test_two_users_never_share_an_email(gateway, admin_session):
    first = await create_user(gateway, admin_session)
    second = await create_user(gateway, admin_session)
    assert first.email != second.email
    assert first.id != second.id


# ---------------------------------------------------------------------------
# Membership
# ---------------------------------------------------------------------------

async def test_a_member_sees_their_project_and_a_stranger_does_not(
        gateway, admin_session):
    project = await create_project(gateway, admin_session)
    role = await create_role(gateway, admin_session, read=True)
    member = await create_member(gateway, admin_session, project, role)
    stranger = await create_user(gateway, admin_session)

    as_member = await log_in_as(gateway, member)
    as_stranger = await log_in_as(gateway, stranger)

    assert project.id in _ids(
        await gateway.get("web/projects", headers=as_member.headers),
        "projects")
    assert project.id not in _ids(
        await gateway.get("web/projects", headers=as_stranger.headers),
        "projects")


@pytest.mark.parametrize("read, add_modify, delete", [
    (True, False, False),
    (True, True, False),
    (True, True, True)])
async def test_a_member_may_do_what_their_role_allows(
        gateway, admin_session, read, add_modify, delete):
    project = await create_project(gateway, admin_session)
    role = await create_role(gateway, admin_session, read=read,
                             add_modify=add_modify, delete=delete)
    member = await create_member(gateway, admin_session, project, role)

    as_member = await log_in_as(gateway, member)
    reply = await gateway.get(f"web/projects/{project.id}/permissions",
                              headers=as_member.headers)

    expect_status(reply, 200)
    assert expect_json(reply, "areas.test_cases") == {
        "read": read, "add_modify": add_modify, "delete": delete}


async def test_a_reader_cannot_add_a_section(gateway, admin_session):
    """The example in the README: keep the two the same."""
    project = await create_project(gateway, admin_session)
    role = await create_role(gateway, admin_session, read=True)
    reader = await create_member(gateway, admin_session, project, role)
    as_reader = await log_in_as(gateway, reader)

    reply = await gateway.post(f"web/{project.id}/folders",
                               headers=as_reader.headers,
                               json={"parent_id": None, "name": "A"})
    expect_status(reply, 403)


async def test_a_member_with_no_role_may_do_nothing(gateway, admin_session):
    project = await create_project(gateway, admin_session)
    user = await create_user(gateway, admin_session)
    await add_member(gateway, admin_session, user, project)

    as_user = await log_in_as(gateway, user)
    reply = await gateway.get(f"web/projects/{project.id}/permissions",
                              headers=as_user.headers)

    expect_status(reply, 200)
    assert expect_json(reply, "areas.test_cases") == {
        "read": False, "add_modify": False, "delete": False}
