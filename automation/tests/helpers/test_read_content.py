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

Reading a project's content back: what is returned, and that two readings of
the same data are equal (which is what "nothing changed" is checked with).
"""
import pytest
from items_helpers import (
    LoggedIn, Project, create_case, create_section, read_content)

PROJECT = Project(id=7, name="a project")
OTHER_PROJECT = Project(id=8, name="another project")


async def test_an_empty_project_reads_as_empty(gateway, admin):
    assert await read_content(gateway, admin, PROJECT) == {
        "sections": [], "cases": []}


async def test_it_returns_the_sections_and_cases_that_were_made(
        gateway, admin):
    outer = await create_section(gateway, admin, PROJECT, "A")
    inner = await create_section(gateway, admin, PROJECT, "B", parent=outer)
    case = await create_case(gateway, admin, PROJECT, inner, name="C")

    content = await read_content(gateway, admin, PROJECT)

    assert [(s["id"], s["name"], s["parent_id"])
            for s in content["sections"]] == [(101, "A", None),
                                              (102, "B", 101)]
    assert [(c["id"], c["name"], c["folder_id"])
            for c in content["cases"]] == [(case.id, "C", inner.id)]


async def test_it_reads_only_the_project_asked_for(gateway, admin):
    await create_section(gateway, admin, PROJECT, "mine")
    await create_section(gateway, admin, OTHER_PROJECT, "theirs")

    content = await read_content(gateway, admin, PROJECT)

    assert [s["name"] for s in content["sections"]] == ["mine"]


async def test_two_readings_of_unchanged_data_are_equal(gateway, admin):
    await create_section(gateway, admin, PROJECT)
    assert (await read_content(gateway, admin, PROJECT)
            == await read_content(gateway, admin, PROJECT))


async def test_a_reading_differs_once_something_is_added(gateway, admin):
    before = await read_content(gateway, admin, PROJECT)
    await create_section(gateway, admin, PROJECT)
    assert await read_content(gateway, admin, PROJECT) != before


async def test_a_failed_read_says_so(gateway):
    nobody = LoggedIn(email="someone@example.com", token="not-the-token")
    with pytest.raises(AssertionError, match="expected status 200 but got 401"):
        await read_content(gateway, nobody, PROJECT)
