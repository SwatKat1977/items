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

Logging in to the Gateway, and what to send afterwards.

One thing to know: the Gateway keeps **one session per email address**, and
logging in again ends the earlier session. So a login is not something to
share between tests that might log in themselves. Log in as the person the
test is about, once, and use that session for the test.
"""
from dataclasses import dataclass
from api_core import ApiClient, expect_json, expect_status


@dataclass(frozen=True)
class LoggedIn:
    """Someone logged in to the Gateway."""
    email: str
    token: str

    @property
    def headers(self) -> dict:
        """The headers that make a request come from this person."""
        return {"X-Items-User": self.email, "X-Items-Token": self.token}


async def log_in(gateway: ApiClient, email: str, password: str) -> LoggedIn:
    """Log in and return what is needed to send requests as that person.

    Args:
        gateway: A client for the Gateway.
        email: The person's email address.
        password: Their password.

    Returns:
        The person, ready to send as: ``headers=person.headers``.

    Raises:
        AssertionError: If the login is refused, saying what was sent and
            received (the password and token are hidden).
    """
    reply = await gateway.post(
        "web/sessions",
        json={"email_address": email, "password": password})
    expect_status(reply, 200)
    return LoggedIn(email=email, token=expect_json(reply, "token"))
