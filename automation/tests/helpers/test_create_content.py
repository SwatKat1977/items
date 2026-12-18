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

Building sections and test cases: what is sent, in what order, and what comes
back. The tree builder's logic (order, parents, paths) is what is worth
checking without a stack.
"""
import pytest
from items_helpers import (
    Case, LoggedIn, Project, Section, create_case, create_section,
    create_sections)

PROJECT = Project(id=7, name="a project")


# ---------------------------------------------------------------------------
# One section
# ---------------------------------------------------------------------------

async def test_a_top_level_section_is_made_in_the_project(
        gateway, admin, pretend):
    section = await create_section(gateway, admin, PROJECT, "A")

    assert section == Section(id=101, name="A", parent_id=None)
    assert pretend.folders == [
        {"project_id": 7, "parent_id": None, "name": "A"}]


async def test_a_section_can_be_made_inside_another(gateway, admin, pretend):
    outer = await create_section(gateway, admin, PROJECT, "A")
    inner = await create_section(gateway, admin, PROJECT, "B", parent=outer)

    assert inner == Section(id=102, name="B", parent_id=101)
    assert pretend.folders[1]["parent_id"] == 101


async def test_a_section_without_a_name_gets_a_unique_one(gateway, admin):
    first = await create_section(gateway, admin, PROJECT)
    second = await create_section(gateway, admin, PROJECT)
    assert first.name.startswith("section-")
    assert first.name != second.name


# ---------------------------------------------------------------------------
# A tree of sections
# ---------------------------------------------------------------------------

async def test_a_chain_of_sections_is_found_by_its_path(
        gateway, admin, pretend):
    sections = await create_sections(
        gateway, admin, PROJECT, {"A": {"B": {"C": {}}}})

    assert list(sections) == ["A", "A/B", "A/B/C"]
    assert sections["A"].parent_id is None
    assert sections["A/B"].parent_id == sections["A"].id
    assert sections["A/B/C"].parent_id == sections["A/B"].id
    assert [f["name"] for f in pretend.folders] == ["A", "B", "C"]


async def test_a_tree_with_branches_is_made_parents_first(
        gateway, admin, pretend):
    sections = await create_sections(
        gateway, admin, PROJECT, {"A": {"B": {}, "C": {}}, "D": {}})

    assert list(sections) == ["A", "A/B", "A/C", "D"]
    assert sections["A/B"].parent_id == sections["A"].id
    assert sections["A/C"].parent_id == sections["A"].id
    assert sections["D"].parent_id is None
    assert [f["name"] for f in pretend.folders] == ["A", "B", "C", "D"]


async def test_the_same_names_can_be_used_under_different_parents(
        gateway, admin):
    sections = await create_sections(
        gateway, admin, PROJECT,
        {"A": {"Tests": {}}, "B": {"Tests": {}}})

    assert sections["A/Tests"].id != sections["B/Tests"].id
    assert sections["A/Tests"].parent_id == sections["A"].id
    assert sections["B/Tests"].parent_id == sections["B"].id


async def test_a_section_with_nothing_inside_may_say_none(gateway, admin):
    sections = await create_sections(
        gateway, admin, PROJECT, {"A": None, "B": {}})
    assert list(sections) == ["A", "B"]


async def test_an_empty_tree_makes_nothing(gateway, admin, pretend):
    assert await create_sections(gateway, admin, PROJECT, {}) == {}
    assert not pretend.folders


async def test_a_name_with_a_slash_is_refused_before_anything_is_made(
        gateway, admin, pretend):
    with pytest.raises(ValueError, match="contains '/'"):
        await create_sections(gateway, admin, PROJECT, {"A/B": {}})
    assert not pretend.folders


async def test_the_sections_go_into_the_project_given(gateway, admin, pretend):
    await create_sections(gateway, admin, Project(id=3, name="x"), {"A": {}})
    await create_sections(gateway, admin, Project(id=4, name="y"), {"A": {}})
    assert [f["project_id"] for f in pretend.folders] == [3, 4]


async def test_a_refused_section_fails_the_test(gateway):
    stranger = LoggedIn(email="someone@example.com", token="not-a-token")
    with pytest.raises(AssertionError, match="got 401"):
        await create_sections(gateway, stranger, PROJECT, {"A": {}})


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------

async def test_a_test_case_at_the_top_level(gateway, admin, pretend):
    case = await create_case(gateway, admin, PROJECT, name="first")

    assert case == Case(id=201, name="first", section_id=None)
    assert pretend.testcases == [{"project_id": 7, "folder_id": None,
                                  "name": "first", "description": ""}]


async def test_a_test_case_in_a_section(gateway, admin, pretend):
    sections = await create_sections(gateway, admin, PROJECT,
                                     {"A": {"B": {}}})
    case = await create_case(gateway, admin, PROJECT, sections["A/B"],
                             name="deep", description="what it checks")

    assert case.section_id == sections["A/B"].id
    assert pretend.testcases[0]["folder_id"] == sections["A/B"].id
    assert pretend.testcases[0]["description"] == "what it checks"


async def test_a_test_case_without_a_name_gets_a_unique_one(gateway, admin):
    first = await create_case(gateway, admin, PROJECT)
    second = await create_case(gateway, admin, PROJECT)
    assert first.name.startswith("case-")
    assert first.name != second.name
    assert first.id != second.id


async def test_a_refused_test_case_fails_the_test(gateway):
    stranger = LoggedIn(email="someone@example.com", token="not-a-token")
    with pytest.raises(AssertionError, match="got 401"):
        await create_case(gateway, stranger, PROJECT)
