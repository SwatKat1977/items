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

The automation stays black-box.

Nothing here may import from ``items``: the library, the helpers and the tests
all send literal URLs and bodies. If a test shared code with a service, a
change to the service could change the test with it, and an accidental change
to what the service accepts or returns would go unnoticed.
"""
import ast
import pathlib
import pytest

AUTOMATION = pathlib.Path(__file__).resolve().parents[1]


def _imported_modules(source: pathlib.Path) -> list[str]:
    names = []
    for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


@pytest.mark.parametrize("folder", ["api_core", "items_helpers", "tests"])
def test_nothing_imports_from_items(folder):
    sources = sorted((AUTOMATION / folder).rglob("*.py"))
    assert sources, f"no Python files found in {folder}"
    for source in sources:
        for name in _imported_modules(source):
            assert name.split(".")[0] != "items", (
                f"{source.relative_to(AUTOMATION)} imports {name}: the "
                f"automation must stay black-box")


def test_the_check_does_notice_an_import_from_items(tmp_path):
    """The check above is only worth having if it can fail."""
    source = tmp_path / "offender.py"
    source.write_text("from items.shared import VERSION\n", encoding="utf-8")
    assert "items.shared" in _imported_modules(source)
