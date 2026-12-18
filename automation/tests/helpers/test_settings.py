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

Reading the stack's address and the administrator from the environment.
"""
import pytest
from items_helpers import load_settings


def test_with_nothing_set_the_defaults_are_used():
    settings = load_settings({})
    assert settings.gateway_url == "http://127.0.0.1:7050/"
    assert settings.admin_email == "admin@localhost"
    assert settings.admin_password is None
    assert settings.has_admin_password is False


def test_every_setting_can_be_changed():
    settings = load_settings({
        "ITEMS_GATEWAY_URL": "http://test-server:9000/",
        "ITEMS_ADMIN_EMAIL": "boss@example.com",
        "ITEMS_ADMIN_PASSWORD": "s3cret-value"})
    assert settings.gateway_url == "http://test-server:9000/"
    assert settings.admin_email == "boss@example.com"
    assert settings.admin_password == "s3cret-value"
    assert settings.has_admin_password is True


@pytest.mark.parametrize("name, field, default", [
    ("ITEMS_GATEWAY_URL", "gateway_url", "http://127.0.0.1:7050/"),
    ("ITEMS_ADMIN_EMAIL", "admin_email", "admin@localhost"),
    ("ITEMS_ADMIN_PASSWORD", "admin_password", None)])
def test_an_empty_setting_counts_as_not_set(name, field, default):
    assert getattr(load_settings({name: ""}), field) == default


def test_the_real_environment_is_read_when_none_is_given(monkeypatch):
    monkeypatch.setenv("ITEMS_ADMIN_EMAIL", "from-the-environment@example.com")
    assert (load_settings().admin_email
            == "from-the-environment@example.com")


def test_settings_cannot_be_changed_by_accident():
    settings = load_settings({})
    with pytest.raises(AttributeError):
        settings.gateway_url = "http://somewhere-else/"
