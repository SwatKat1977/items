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

The section and test case builders, against a real stack.

Each one is checked by asking the Gateway what the project now holds, not by
trusting what the builder returned.
"""
import asyncio
import pytest
from api_core import expect_json, expect_status
from items_helpers import (
    create_case, create_project, create_section, create_sections)

pytestmark = pytest.mark.stack


async def _held(gateway, admin, project) -> dict:
    """What the Gateway holds for a project: its sections and test cases."""
    reply = await gateway.get(f"web/{project.id}/testcases",
                              headers=admin.headers)
    expect_status(reply, 200)
    return reply.body


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------

async def test_a_tree_of_sections_is_what_the_project_then_holds(
        gateway, admin_session):
    project = await create_project(gateway, admin_session)

    sections = await create_sections(
        gateway, admin_session, project,
        {"A": {"B": {"C": {}}, "D": {}}, "E": {}})

    held = await _held(gateway, admin_session, project)
    assert sorted(held["folders"], key=lambda f: f["id"]) == sorted(
        [{"id": s.id, "name": s.name, "parent_id": s.parent_id}
         for s in sections.values()], key=lambda f: f["id"])
    assert sections["A/B/C"].parent_id == sections["A/B"].id
    assert sections["A/D"].parent_id == sections["A"].id
    assert sections["E"].parent_id is None


async def test_a_section_without_a_name_gets_a_unique_one(
        gateway, admin_session):
    project = await create_project(gateway, admin_session)
    first = await create_section(gateway, admin_session, project)
    second = await create_section(gateway, admin_session, project)
    assert first.name != second.name
    assert first.id != second.id


async def test_a_section_name_already_used_by_a_sibling_is_refused(
        gateway, admin_session):
    project = await create_project(gateway, admin_session)
    await create_section(gateway, admin_session, project, "A")
    with pytest.raises(AssertionError, match="expected status 200 but got 409"):
        await create_section(gateway, admin_session, project, "A")


async def test_the_same_name_may_be_used_under_different_parents(
        gateway, admin_session):
    project = await create_project(gateway, admin_session)
    sections = await create_sections(
        gateway, admin_session, project,
        {"A": {"Tests": {}}, "B": {"Tests": {}}})
    assert sections["A/Tests"].id != sections["B/Tests"].id


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------

async def test_a_test_case_is_in_the_section_it_was_put_in(
        gateway, admin_session):
    project = await create_project(gateway, admin_session)
    sections = await create_sections(
        gateway, admin_session, project, {"A": {"B": {"C": {}}}})
    case = await create_case(gateway, admin_session, project,
                             sections["A/B/C"])

    held = await _held(gateway, admin_session, project)

    found = [c for c in held["test_cases"] if c["id"] == case.id]
    assert len(found) == 1
    assert found[0]["name"] == case.name
    assert found[0]["folder_id"] == sections["A/B/C"].id
    assert case.section_id == sections["A/B/C"].id


async def test_a_test_case_can_be_at_the_top_level(gateway, admin_session):
    project = await create_project(gateway, admin_session)
    case = await create_case(gateway, admin_session, project)

    held = await _held(gateway, admin_session, project)

    assert case.section_id is None
    assert [(c["id"], c["folder_id"]) for c in held["test_cases"]] == [
        (case.id, None)]


async def test_a_test_case_keeps_its_description(gateway, admin_session):
    project = await create_project(gateway, admin_session)
    case = await create_case(gateway, admin_session, project,
                             description="what it checks")

    reply = await gateway.get(
        f"web/testcases/{case.id}?project_id={project.id}",
        headers=admin_session.headers)

    expect_status(reply, 200)
    expect_json(reply, "description", "what it checks")


async def test_two_test_cases_never_share_a_name(gateway, admin_session):
    project = await create_project(gateway, admin_session)
    first = await create_case(gateway, admin_session, project)
    second = await create_case(gateway, admin_session, project)
    assert first.name != second.name
    assert first.id != second.id


async def test_a_test_case_name_already_used_in_a_section_is_refused(
        gateway, admin_session):
    project = await create_project(gateway, admin_session)
    section = await create_section(gateway, admin_session, project, "A")
    await create_case(gateway, admin_session, project, section, name="same")
    with pytest.raises(AssertionError, match="expected status 200 but got 409"):
        await create_case(gateway, admin_session, project, section,
                          name="same")


# ---------------------------------------------------------------------------
# What one test needs, in a line or two
# ---------------------------------------------------------------------------

async def test_a_project_with_a_chain_of_sections_and_a_test_case_in_the_last(
        gateway, admin_session):
    """The example in the README: keep the two the same."""
    project = await create_project(gateway, admin_session)
    sections = await create_sections(gateway, admin_session, project,
                                     {"A": {"B": {"C": {}}}})
    case = await create_case(gateway, admin_session, project,
                             sections["A/B/C"])

    assert case.section_id == sections["A/B/C"].id


# ---------------------------------------------------------------------------
# Tests do not interfere
# ---------------------------------------------------------------------------

async def _a_project_with_the_same_names_as_every_other(
        gateway, admin, label: str):
    """Every call uses the same section names and test case name."""
    project = await create_project(gateway, admin)
    sections = await create_sections(gateway, admin, project,
                                     {"A": {"B": {}}})
    case = await create_case(gateway, admin, project, sections["A/B"],
                             name="the same case")
    return label, project, sections, case


async def test_two_projects_built_at_the_same_moment_do_not_mix(
        gateway, admin_session):
    """The same names, built together: each project holds only its own."""
    built = await asyncio.gather(*[
        _a_project_with_the_same_names_as_every_other(
            gateway, admin_session, label)
        for label in ("first", "second")])

    assert len({project.id for _, project, _, _ in built}) == 2
    for _, project, sections, case in built:
        held = await _held(gateway, admin_session, project)
        assert sorted(f["id"] for f in held["folders"]) == sorted(
            s.id for s in sections.values())
        assert [c["id"] for c in held["test_cases"]] == [case.id]


@pytest.mark.parametrize("which", ["one", "two"])
async def test_the_same_test_twice_in_a_row_does_not_clash(
        gateway, admin_session, which):
    """Same names, one after the other, in the one database."""
    _, project, sections, case = (
        await _a_project_with_the_same_names_as_every_other(
            gateway, admin_session, which))

    held = await _held(gateway, admin_session, project)

    assert len(held["folders"]) == 2
    assert [c["id"] for c in held["test_cases"]] == [case.id]
    assert case.section_id == sections["A/B"].id
