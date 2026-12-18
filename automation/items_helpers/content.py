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

Build a project's content: sections, and test cases in them.

    project = await create_project(gateway, admin_session)
    sections = await create_sections(
        gateway, admin_session, project, {"A": {"B": {"C": {}}}})
    case = await create_case(gateway, admin_session, project, sections["A/B/C"])

A section's name only has to be unique among its siblings, and a project made
by ``create_project`` is already unique, so section names like ``A`` are safe.
A test case's name is made unique unless one is given.
"""
from dataclasses import dataclass
from collections.abc import Mapping
from api_core import ApiClient, expect_json, expect_status
from .builders import Project
from .login import LoggedIn
from .names import unique_name

# Each helper takes the client, who is acting, the project, and what to make:
# that is the shape of the call, not a sign of too much in one function.
# pylint: disable=too-many-arguments, too-many-positional-arguments

PATH_SEPARATOR = "/"


@dataclass(frozen=True)
class Section:
    """A section (folder) that exists."""
    id: int
    name: str
    parent_id: int | None


@dataclass(frozen=True)
class Case:
    """A test case that exists, and the section it is in (None: top level).

    Called ``Case`` rather than ``TestCase`` because pytest tries to collect
    any class whose name starts with ``Test``.
    """
    id: int
    name: str
    section_id: int | None


async def create_section(gateway: ApiClient, admin: LoggedIn,
                         project: Project, name: str | None = None,
                         parent: Section | None = None) -> Section:
    """Create a section, at the top level or inside another.

    Args:
        gateway: A client for the Gateway.
        admin: The administrator, logged in.
        project: The project to create it in.
        name: The section's name. Unique when omitted. It only has to be
            unique among its siblings.
        parent: The section to create it in. The top level when omitted.
    """
    name = name or unique_name("section")
    parent_id = parent.id if parent else None
    reply = await gateway.post(f"web/{project.id}/folders",
                               headers=admin.headers,
                               json={"parent_id": parent_id, "name": name})
    expect_status(reply, 200)
    return Section(id=expect_json(reply, "folder_id"), name=name,
                   parent_id=parent_id)


async def create_sections(gateway: ApiClient, admin: LoggedIn,
                          project: Project,
                          tree: Mapping) -> dict[str, Section]:
    """Create a whole tree of sections.

    ``{"A": {"B": {"C": {}}, "D": {}}}`` makes A, with B and D inside it and C
    inside B. Parents are made before the sections inside them.

    Args:
        gateway: A client for the Gateway.
        admin: The administrator, logged in.
        project: The project to create them in.
        tree: Section names, each with a mapping of the sections inside it
            (empty, or ``None``, for none).

    Returns:
        Every section made, by its path: ``sections["A/B/C"]``.

    Raises:
        ValueError: If a name contains ``/``, which would make the paths
            ambiguous.
    """
    return await _create_tree(gateway, admin, project, tree, None, "")


async def _create_tree(gateway: ApiClient, admin: LoggedIn, project: Project,
                       tree: Mapping, parent: Section | None,
                       parent_path: str) -> dict[str, Section]:
    """Create the sections of ``tree`` inside ``parent``, and below them."""
    made: dict[str, Section] = {}
    for name, children in tree.items():
        if PATH_SEPARATOR in name:
            raise ValueError(
                f"section name {name!r} contains {PATH_SEPARATOR!r}, which "
                f"separates the parts of a path")
        section = await create_section(gateway, admin, project, name, parent)
        path = f"{parent_path}{PATH_SEPARATOR}{name}" if parent_path else name
        made[path] = section
        if children:
            made.update(await _create_tree(
                gateway, admin, project, children, section, path))
    return made


async def create_case(gateway: ApiClient, admin: LoggedIn, project: Project,
                      section: Section | None = None, *,
                      name: str | None = None,
                      description: str = "") -> Case:
    """Create a test case.

    Args:
        gateway: A client for the Gateway.
        admin: The administrator, logged in.
        project: The project to create it in.
        section: The section to put it in. The top level when omitted.
        name: The test case's name. Unique when omitted.
        description: Its description.
    """
    name = name or unique_name("case")
    section_id = section.id if section else None
    reply = await gateway.post(f"web/{project.id}/testcases",
                               headers=admin.headers,
                               json={"folder_id": section_id, "name": name,
                                     "description": description})
    expect_status(reply, 200)
    return Case(id=expect_json(reply, "testcase_id"), name=name,
                section_id=section_id)


async def read_content(gateway: ApiClient, who: LoggedIn,
                       project: Project) -> dict:
    """Read every section and test case in a project, as the Gateway lists them.

    Use it to check that a request changed nothing, or changed what it should:
    read before, send the request, read after, and compare. Both lists are
    sorted by id, so two readings of the same data are equal.

    Args:
        gateway: A client for the Gateway.
        who: Whoever is reading. They need the Read permission.
        project: The project to read.

    Returns:
        ``{"sections": [...], "cases": [...]}``, each item as the Gateway
        sent it.
    """
    reply = await gateway.get(f"web/{project.id}/testcases",
                              headers=who.headers)
    expect_status(reply, 200)
    return {
        "sections": sorted(expect_json(reply, "folders"),
                           key=lambda item: item["id"]),
        "cases": sorted(expect_json(reply, "test_cases"),
                        key=lambda item: item["id"])}
