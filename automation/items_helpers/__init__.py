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

It knows how ITEMS works (where the Gateway is, how to log in, and later how
to build a project, a role or a user) so that tests stay short. Like the
tests, it is black-box: it sends literal URLs and bodies and never imports
anything from ``items``.
"""
from .login import LoggedIn, log_in
from .settings import Settings, load_settings

__all__ = ["LoggedIn", "Settings", "load_settings", "log_in"]
