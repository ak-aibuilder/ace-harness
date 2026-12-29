"""Check that the installed workspace packages can be imported."""

from importlib import import_module

import pytest


@pytest.mark.parametrize("package", ["ace_platform", "concierge"])
def test_workspace_package_imports(package: str) -> None:
    assert import_module(package).__file__ is not None
