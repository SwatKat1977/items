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

The administrator login fixture, against a real stack.
"""
import pytest
from api_core import expect_json, expect_status
from items_helpers import log_in

pytestmark = pytest.mark.stack


async def test_the_administrator_can_send_requests(gateway, admin_session):
    projects = await gateway.get("web/projects",
                                 headers=admin_session.headers)
    expect_status(projects, 200)
    assert isinstance(expect_json(projects, "projects"), list)


async def test_the_administrator_is_the_one_in_the_settings(
        admin_session, settings):
    assert admin_session.email == settings.admin_email


async def test_the_administrator_may_do_what_only_administrators_may(
        gateway, admin_session):
    """Listing users is an administrator-only route."""
    expect_status(await gateway.get("web/users",
                                    headers=admin_session.headers), 200)


async def test_logging_in_again_ends_the_earlier_session(
        gateway, admin, admin_session):
    """Why a login is not shared between tests (see items_helpers/login.py)."""
    expect_status(await gateway.get("web/projects",
                                    headers=admin_session.headers), 200)

    later = await log_in(gateway, admin["email_address"], admin["password"])

    expect_status(await gateway.get("web/projects",
                                    headers=admin_session.headers), 401)
    expect_status(await gateway.get("web/projects", headers=later.headers),
                  200)


async def test_the_next_test_gets_a_working_login_again(
        gateway, admin_session):
    """The test above ended the previous session: this one is a fresh login."""
    expect_status(await gateway.get("web/projects",
                                    headers=admin_session.headers), 200)
