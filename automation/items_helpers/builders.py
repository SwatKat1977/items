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

Build test data through the Gateway, as the administrator.

    project = await create_project(gateway, admin_session)
    role = await create_role(gateway, admin_session, read=True)
    reader = await create_member(gateway, admin_session, project, role)
    as_reader = await log_in_as(gateway, reader)

Each helper makes its own uniquely named data (see ``names.py``), so a test
never depends on another test's data or on a clean database. Each one checks
that the Gateway did what was asked, so a test that needs a project fails at
the line that could not make it, not three steps later.

Nothing is cleaned up afterwards: a test database is for testing, and a
throwaway stack (ITEMS-37) is simply thrown away.
"""
from dataclasses import dataclass, field
from api_core import ApiClient, describe, expect_json, expect_status
from .login import LoggedIn, log_in
from .names import unique_email, unique_name, unique_password


@dataclass(frozen=True)
class Project:
    """A project that exists."""
    id: int
    name: str


@dataclass(frozen=True)
class Role:
    """A role that exists, and what it allows in the Test Cases area."""
    id: int
    name: str
    read: bool
    add_modify: bool
    delete: bool


@dataclass(frozen=True)
class User:
    """A user that exists, with what they need to log in.

    The password is left out of ``repr`` so a failing assertion cannot print
    it.
    """
    id: str
    email: str
    password: str = field(repr=False)


async def create_project(gateway: ApiClient, admin: LoggedIn,
                         name: str | None = None) -> Project:
    """Create a project.

    The Gateway answers a new project with no id, so this finds the project
    it just made in the list by its name. That is why the name is unique.

    Args:
        gateway: A client for the Gateway.
        admin: The administrator, logged in.
        name: The project's name. Unique when omitted.
    """
    name = name or unique_name("project")
    expect_status(
        await gateway.post("web/projects", headers=admin.headers, json={
            "name": name,
            "announcement": "",
            "announcement_on_overview": False}),
        200)

    listing = await gateway.get("web/projects", headers=admin.headers)
    expect_status(listing, 200)
    for entry in expect_json(listing, "projects"):
        if entry["name"] == name:
            return Project(id=entry["id"], name=name)
    raise AssertionError(
        f"project {name!r} was created but is not in the project list\n"
        f"{describe(listing)}")


# The parameters are the three boxes of one row of the permission grid.
# pylint: disable=too-many-arguments
async def create_role(gateway: ApiClient, admin: LoggedIn, *,
                      read: bool = False, add_modify: bool = False,
                      delete: bool = False, name: str | None = None) -> Role:
    """Create a role with the given Test Cases permissions.

    Args:
        gateway: A client for the Gateway.
        admin: The administrator, logged in.
        read: Whether the role may read test cases and sections.
        add_modify: Whether it may add, edit and move them.
        delete: Whether it may delete them. The Gateway refuses a role that
            can delete but not read.
        name: The role's name. Unique when omitted.
    """
    name = name or unique_name("role")
    reply = await gateway.post("web/roles", headers=admin.headers, json={
        "name": name,
        "permissions": [{"area": "test_cases",
                         "can_read": read,
                         "can_add_modify": add_modify,
                         "can_delete": delete}]})
    expect_status(reply, 201)
    return Role(id=expect_json(reply, "id"), name=name, read=read,
                add_modify=add_modify, delete=delete)


async def create_user(gateway: ApiClient, admin: LoggedIn, *,
                      name: str | None = None,
                      password: str | None = None) -> User:
    """Create a user who is not a member of any project yet.

    Args:
        gateway: A client for the Gateway.
        admin: The administrator, logged in.
        name: Used for the display name and in the email address. Unique when
            omitted.
        password: Their password. Unique when omitted.
    """
    name = name or unique_name("user")
    email = unique_email(name)
    password = password or unique_password()
    reply = await gateway.post("web/users", headers=admin.headers, json={
        "email_address": email,
        "full_name": f"Test {name}",
        "display_name": name,
        "password": password})
    expect_status(reply, 201)
    return User(id=expect_json(reply, "id"), email=email, password=password)


async def add_member(gateway: ApiClient, admin: LoggedIn, user: User,
                     project: Project, role: Role | None = None) -> None:
    """Make a user a member of a project, with a role or without one."""
    expect_status(
        await gateway.post(f"web/users/{user.id}/projects",
                           headers=admin.headers,
                           json={"project_id": project.id,
                                 "role_id": role.id if role else None}),
        201)


async def create_member(gateway: ApiClient, admin: LoggedIn, project: Project,
                        role: Role | None = None) -> User:
    """Create a user and make them a member of a project, in one line."""
    user = await create_user(gateway, admin)
    await add_member(gateway, admin, user, project, role)
    return user


async def log_in_as(gateway: ApiClient, user: User) -> LoggedIn:
    """Log in as a user the builders made."""
    return await log_in(gateway, user.email, user.password)
