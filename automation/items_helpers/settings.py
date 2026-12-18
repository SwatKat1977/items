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

Where the stack is and who the administrator is, read from the environment.

Nothing is hard-coded in a test: the same tests run against a developer's
machine, a throwaway stack in CI, or a shared test server by changing these.

    ITEMS_GATEWAY_URL      default http://127.0.0.1:7050/
    ITEMS_ADMIN_EMAIL      default admin@localhost
    ITEMS_ADMIN_PASSWORD   no default: tests that need it are skipped
"""
from collections.abc import Mapping
from dataclasses import dataclass
import os

DEFAULT_GATEWAY_URL = "http://127.0.0.1:7050/"
DEFAULT_ADMIN_EMAIL = "admin@localhost"


@dataclass(frozen=True)
class Settings:
    """What the tests need to know about the stack they run against."""
    gateway_url: str
    admin_email: str
    admin_password: str | None

    @property
    def has_admin_password(self) -> bool:
        """Whether the stack tests can log in as the administrator."""
        return not bool(self.admin_password)


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Read the settings from the environment.

    Args:
        environ: The values to read, for a test of this function. The real
            environment when omitted.

    Returns:
        The settings. An empty setting counts as not set, so an empty
        ``ITEMS_ADMIN_PASSWORD`` is the same as none.
    """
    env = os.environ if environ is None else environ
    return Settings(
        gateway_url=env.get("ITEMS_GATEWAY_URL") or DEFAULT_GATEWAY_URL,
        admin_email=env.get("ITEMS_ADMIN_EMAIL") or DEFAULT_ADMIN_EMAIL,
        admin_password=env.get("ITEMS_ADMIN_PASSWORD") or None)
