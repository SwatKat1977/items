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

Logging in, and sending requests as the person who logged in.
"""
import ast
import pathlib
import pytest
from api_core import expect_status
from items_helpers import LoggedIn, log_in

# The person the pretend Gateway in conftest.py knows.
EMAIL = "someone@example.com"
PASSWORD = "the-right-password"


async def test_logging_in_returns_who_and_the_token(gateway):
    person = await log_in(gateway, EMAIL, PASSWORD)
    assert person == LoggedIn(email=EMAIL, token="token-1")


async def test_the_headers_make_a_request_come_from_that_person(gateway):
    person = await log_in(gateway, EMAIL, PASSWORD)
    assert person.headers == {"X-Items-User": EMAIL,
                              "X-Items-Token": "token-1"}
    expect_status(await gateway.get("web/projects", headers=person.headers),
                  200)


async def test_changing_the_headers_returned_does_not_change_the_person(
        gateway):
    person = await log_in(gateway, EMAIL, PASSWORD)
    person.headers["X-Items-Token"] = "tampered"
    assert person.headers["X-Items-Token"] == "token-1"


async def test_a_wrong_password_fails_the_test_and_hides_the_password(gateway):
    with pytest.raises(AssertionError) as failure:
        await log_in(gateway, EMAIL, "a-wrong-password")
    message = str(failure.value)
    assert "expected status 200 but got 401" in message
    assert "web/sessions" in message
    assert "a-wrong-password" not in message
    assert "***" in message


async def test_an_unknown_email_fails_the_test(gateway):
    with pytest.raises(AssertionError, match="got 401"):
        await log_in(gateway, "nobody@example.com", PASSWORD)


async def test_logging_in_again_ends_the_earlier_session(gateway):
    """The Gateway allows one session per email: the helper must not hide it."""
    first = await log_in(gateway, EMAIL, PASSWORD)
    second = await log_in(gateway, EMAIL, PASSWORD)
    assert second.token != first.token
    expect_status(await gateway.get("web/projects", headers=first.headers),
                  401)
    expect_status(await gateway.get("web/projects", headers=second.headers),
                  200)


def test_the_helpers_import_nothing_from_items():
    helpers = pathlib.Path(__file__).resolve().parents[2] / "items_helpers"
    modules = sorted(helpers.glob("*.py"))
    assert modules, "items_helpers not found"
    for module in modules:
        for node in ast.walk(ast.parse(module.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                assert name.split(".")[0] != "items", (
                    f"{module.name} imports {name}: the helpers are "
                    f"black-box")
