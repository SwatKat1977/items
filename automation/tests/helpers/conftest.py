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

It does only what the helpers rely on: ``POST /web/sessions`` takes an email
address and password and returns a token, and a request is accepted only with
the matching ``X-Items-User`` and ``X-Items-Token`` headers. Like the real
Gateway, logging in again replaces the earlier token.
"""
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from api_core import ApiClient

EMAIL = "someone@example.com"
PASSWORD = "the-right-password"


class _Sessions:
    """The one session the pretend Gateway keeps, as the real one does."""

    def __init__(self) -> None:
        self.logins = 0
        self.token = None

    async def login(self, request: web.Request) -> web.Response:
        body = await request.json()
        if (body.get("email_address") != EMAIL
                or body.get("password") != PASSWORD):
            return web.json_response({"status": 0}, status=401)
        self.logins += 1
        self.token = f"token-{self.logins}"
        return web.json_response({"status": 1, "token": self.token})

    async def projects(self, request: web.Request) -> web.Response:
        same_person = request.headers.get("X-Items-User") == EMAIL
        same_token = request.headers.get("X-Items-Token") == self.token
        if not (same_person and same_token):
            return web.json_response({"error": "Unauthorised"}, status=401)
        return web.json_response({"projects": []})


@pytest.fixture
async def gateway():
    """A client for the pretend Gateway."""
    sessions = _Sessions()
    app = web.Application()
    app.add_routes([web.post("/web/sessions", sessions.login),
                    web.get("/web/projects", sessions.projects)])
    async with TestServer(app) as server:
        async with ApiClient(str(server.make_url("/"))) as client:
            yield client
