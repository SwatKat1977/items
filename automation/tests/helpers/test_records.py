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

What the builders hand back: small records that a test can compare and print.
"""
import dataclasses
import pytest
from items_helpers import Project, Role, User


def test_a_users_password_is_not_in_what_a_failure_would_print():
    user = User(id="1", email="a@example.com", password="s3cret-value")
    assert "s3cret-value" not in repr(user)
    assert "s3cret-value" not in str(user)
    assert "a@example.com" in repr(user)


def test_the_password_is_still_there_to_log_in_with():
    assert User("1", "a@example.com", "s3cret-value").password == "s3cret-value"


@pytest.mark.parametrize("record", [
    Project(id=1, name="p"),
    Role(id=1, name="r", read=True, add_modify=False, delete=False),
    User(id="1", email="a@example.com", password="x")])
def test_a_record_cannot_be_changed_by_accident(record):
    with pytest.raises(dataclasses.FrozenInstanceError):
        record.id = 2


def test_a_role_prints_what_it_allows():
    role = Role(id=4, name="reader", read=True, add_modify=False, delete=False)
    assert "read=True" in repr(role)
    assert "add_modify=False" in repr(role)
    assert "delete=False" in repr(role)
