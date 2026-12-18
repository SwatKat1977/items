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

Names that tests make so that they never clash.
"""
import re
from items_helpers import unique_email, unique_name, unique_password


def test_a_name_says_what_it_is_for():
    assert re.fullmatch(r"project-[0-9a-f]{10}", unique_name("project"))


def test_names_do_not_repeat():
    names = {unique_name("project") for _ in range(2000)}
    assert len(names) == 2000


def test_an_email_is_made_from_a_unique_name():
    email = unique_email("reader")
    assert re.fullmatch(r"reader-[0-9a-f]{10}@example\.com", email)


def test_emails_do_not_repeat():
    assert len({unique_email() for _ in range(2000)}) == 2000


def test_an_email_without_a_prefix_says_it_is_a_user():
    assert unique_email().startswith("user-")


def test_a_password_meets_the_length_rule_and_does_not_repeat():
    passwords = {unique_password() for _ in range(2000)}
    assert len(passwords) == 2000
    assert all(len(password) >= 8 for password in passwords)
