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

Names that cannot clash.

Every test makes its own data, with names nobody else will use, so tests do
not depend on each other, on the order they run in, or on a clean database.
"""
import uuid


def unique_name(prefix: str) -> str:
    """A name that is, for all practical purposes, used only once.

    Args:
        prefix: What it is, so a person reading a database or a failure can
            tell: ``unique_name("project")`` gives ``project-3f9a1c7b02``.
    """
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def unique_email(prefix: str = "user") -> str:
    """An email address that is, for all practical purposes, used only once."""
    return f"{unique_name(prefix)}@example.com"


def unique_password() -> str:
    """A password that meets the rules (at least 8 characters) and is not
    reused."""
    return f"Pw-{uuid.uuid4().hex[:12]}!"
