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

Creating a project. The Gateway answers a new project with no id, so the
helper has to find its own project in the list: this is the logic worth
checking without a stack.
"""
import pytest
from items_helpers import LoggedIn, Project, create_project

# The person the pretend Gateway in conftest.py knows.
EMAIL = "someone@example.com"


async def test_the_project_comes_back_with_its_name_and_id(gateway, admin):
    project = await create_project(gateway, admin, name="Apollo")
    assert project == Project(id=10, name="Apollo")


async def test_a_project_without_a_name_gets_a_unique_one(gateway, admin):
    first = await create_project(gateway, admin)
    second = await create_project(gateway, admin)
    assert first.name.startswith("project-")
    assert first.name != second.name
    assert first.id != second.id


async def test_the_project_found_is_the_one_just_made(gateway, admin, pretend):
    """With others already there, the helper must pick its own by name."""
    pretend.projects.extend([{"id": 3, "name": "older"},
                             {"id": 4, "name": "older still"}])
    project = await create_project(gateway, admin, name="the new one")
    assert project.name == "the new one"
    assert project.id == 12
    assert [p["name"] for p in pretend.projects] == [
        "older", "older still", "the new one"]


async def test_a_name_already_in_use_fails_the_test_and_says_why(
        gateway, admin):
    await create_project(gateway, admin, name="taken")
    with pytest.raises(AssertionError) as failure:
        await create_project(gateway, admin, name="taken")
    message = str(failure.value)
    assert "expected status 200 but got 400" in message
    assert "Project name already exists" in message


async def test_a_project_missing_from_the_list_fails_the_test_and_says_so(
        gateway, admin, pretend):
    pretend.hide_projects_from_the_list = True
    with pytest.raises(AssertionError) as failure:
        await create_project(gateway, admin, name="vanished")
    message = str(failure.value)
    assert "'vanished' was created but is not in the project list" in message
    assert "GET" in message and "web/projects" in message


async def test_it_sends_as_the_administrator_it_was_given(gateway):
    stranger = LoggedIn(email=EMAIL, token="not-a-real-token")
    with pytest.raises(AssertionError, match="got 401"):
        await create_project(gateway, stranger, name="no way in")
