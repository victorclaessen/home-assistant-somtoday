"""Shared fixtures."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

MANIFEST = Path(__file__).resolve().parents[1] / "custom_components" / "somtoday" / "manifest.json"


@pytest.fixture(autouse=True)
def integration_from_manifest(monkeypatch):
    """Diagnostics ask Home Assistant for the integration; the tests have no real one."""
    version = json.loads(MANIFEST.read_text())["version"]
    monkeypatch.setattr(
        "custom_components.somtoday.diagnostics.async_get_integration",
        AsyncMock(return_value=SimpleNamespace(version=version)),
    )
    return version
