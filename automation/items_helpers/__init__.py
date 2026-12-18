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

The ITEMS-specific layer between the generic ``api_core`` and the tests.

It knows how ITEMS works (where the Gateway is, how to log in, how to build a
project, a role or a user) so that tests stay short. Like the
tests, it is black-box: it sends literal URLs and bodies and never imports
anything from ``items``.
"""
from .builders import (
    Project, Role, User, add_member, create_member, create_project,
    create_role, create_user, log_in_as)
from .content import (
    Case, Section, create_case, create_section, create_sections, read_content)
from .login import LoggedIn, log_in
from .names import unique_email, unique_name, unique_password
from .settings import Settings, load_settings

__all__ = ["Case", "LoggedIn", "Project", "Role", "Section", "Settings",
           "User", "add_member", "create_case", "create_member",
           "create_project", "create_role", "create_section",
           "create_sections", "create_user", "load_settings", "log_in",
           "log_in_as", "read_content", "unique_email", "unique_name",
           "unique_password"]
