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

What the tests that need a running ITEMS stack share.

This is the ITEMS-specific side: where the Gateway is and who the
administrator is. The generic library (``api_core``) knows neither. The
settings come from the environment (see ``items_helpers/settings.py``).

The Gateway keeps one session per email address and a second login ends the
first, so ``admin_session`` logs in again for every test that asks for it.
Nothing holds on to an administrator login between tests, so one test logging
in cannot quietly end another's session.
"""
import pytest
from api_core import ApiClient
from items_helpers import LoggedIn, Settings, load_settings, log_in

# A fixture asks for another by naming it as a parameter, which pylint reads as
# hiding the fixture function of the same name.
# pylint: disable=redefined-outer-name


@pytest.fixture(scope="session")
def settings() -> Settings:
    """Where the stack is and who the administrator is."""
    return load_settings()


@pytest.fixture(scope="session")
async def gateway(settings):
    """A client for the Gateway, open for the whole test run."""
    async with ApiClient(settings.gateway_url) as client:
        yield client


@pytest.fixture(scope="session")
def admin(settings) -> dict:
    """The administrator's login details, as the login route takes them."""
    if not settings.has_admin_password:
        pytest.skip("set ITEMS_ADMIN_PASSWORD to run the stack tests")
    return {"email_address": settings.admin_email,
            "password": settings.admin_password}


@pytest.fixture
async def admin_session(gateway, admin) -> LoggedIn:
    """The administrator, freshly logged in for this test."""
    return await log_in(gateway, admin["email_address"], admin["password"])
