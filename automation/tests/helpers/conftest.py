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

A tiny pretend Gateway, so the helpers can be tested without a stack.

It does only what the helpers rely on:

* ``POST /web/sessions`` takes an email address and password and returns a
  token. Like the real Gateway, logging in again replaces the earlier token.
* Every other request is accepted only with the matching ``X-Items-User`` and
  ``X-Items-Token`` headers.
* ``POST /web/projects`` creates a project and, like the real one, answers
  only ``{"status": 1}`` (no id). Names must be unique. ``GET /web/projects``
  lists them.
* ``POST /web/<project>/folders`` and ``/testcases`` answer with an id and
  keep what they were asked for, so a test can see the order and the parents.
* ``GET /web/<project>/testcases`` lists what was made, in the shape the real
  one uses (``folders`` and ``test_cases``), newest last.

The builders that talk to Identity (roles, users, membership) are checked
against a real stack instead: a pretend Identity would only repeat what the
builders already say.
"""
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from api_core import ApiClient
from items_helpers import LoggedIn, log_in

EMAIL = "someone@example.com"
PASSWORD = "the-right-password"

# A fixture asks for another by naming it as a parameter, which pylint reads as
# hiding the fixture function of the same name.
# pylint: disable=redefined-outer-name


class PretendGateway:
    """The state of the pretend Gateway, for a test to look at or change."""

    def __init__(self) -> None:
        self.logins = 0
        self.token = None
        self.projects = []
        self.hide_projects_from_the_list = False
        self.folders = []     # what each section request asked for, in order
        self.testcases = []   # the same for test cases
        self.client = None

    def _is_logged_in(self, request: web.Request) -> bool:
        return (request.headers.get("X-Items-User") == EMAIL
                and request.headers.get("X-Items-Token") == self.token)

    async def login(self, request: web.Request) -> web.Response:
        body = await request.json()
        if (body.get("email_address") != EMAIL
                or body.get("password") != PASSWORD):
            return web.json_response({"status": 0}, status=401)
        self.logins += 1
        self.token = f"token-{self.logins}"
        return web.json_response({"status": 1, "token": self.token})

    async def list_projects(self, request: web.Request) -> web.Response:
        if not self._is_logged_in(request):
            return web.json_response({"error": "Unauthorised"}, status=401)
        shown = [] if self.hide_projects_from_the_list else self.projects
        return web.json_response({"projects": shown})

    async def add_project(self, request: web.Request) -> web.Response:
        if not self._is_logged_in(request):
            return web.json_response({"error": "Unauthorised"}, status=401)
        body = await request.json()
        if any(project["name"] == body["name"] for project in self.projects):
            return web.json_response(
                {"status": 0, "error": "Project name already exists"},
                status=400)
        self.projects.append({"id": len(self.projects) + 10,
                              "name": body["name"]})
        return web.json_response({"status": 1})

    async def add_folder(self, request: web.Request) -> web.Response:
        if not self._is_logged_in(request):
            return web.json_response({"error": "Unauthorised"}, status=401)
        body = await request.json()
        self.folders.append({"project_id": int(request.match_info["project"]),
                             **body})
        return web.json_response({"folder_id": 100 + len(self.folders)})

    async def add_testcase(self, request: web.Request) -> web.Response:
        if not self._is_logged_in(request):
            return web.json_response({"error": "Unauthorised"}, status=401)
        body = await request.json()
        self.testcases.append({"project_id": int(request.match_info["project"]),
                               **body})
        return web.json_response({"testcase_id": 200 + len(self.testcases)})


    async def list_content(self, request: web.Request) -> web.Response:
        if not self._is_logged_in(request):
            return web.json_response({"error": "Unauthorised"}, status=401)
        project_id = int(request.match_info["project"])
        # Ids are handed out as 101, 102... and 201, 202... in the order the
        # requests came in, whatever their project.
        folders = [{"id": 101 + index, "name": asked["name"],
                    "parent_id": asked["parent_id"]}
                   for index, asked in enumerate(self.folders)
                   if asked["project_id"] == project_id]
        cases = [{"id": 201 + index, "folder_id": asked["folder_id"],
                  "name": asked["name"]}
                 for index, asked in enumerate(self.testcases)
                 if asked["project_id"] == project_id]
        return web.json_response({"folders": folders, "test_cases": cases})


@pytest.fixture
async def pretend():
    """The pretend Gateway, running, with a client for it in ``.client``."""
    state = PretendGateway()
    app = web.Application()
    app.add_routes([web.post("/web/sessions", state.login),
                    web.get("/web/projects", state.list_projects),
                    web.post("/web/projects", state.add_project),
                    web.post("/web/{project}/folders", state.add_folder),
                    web.post("/web/{project}/testcases", state.add_testcase),
                    web.get("/web/{project}/testcases", state.list_content)])
    async with TestServer(app) as server:
        async with ApiClient(str(server.make_url("/"))) as client:
            state.client = client
            yield state


@pytest.fixture
def gateway(pretend):
    """A client for the pretend Gateway."""
    return pretend.client


@pytest.fixture
async def admin(gateway) -> LoggedIn:
    """The one person the pretend Gateway knows, logged in."""
    return await log_in(gateway, EMAIL, PASSWORD)
