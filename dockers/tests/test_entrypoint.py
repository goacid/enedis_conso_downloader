"""Test container environment validation without Chrome or network access."""

import importlib.util
import sys
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "docker_entrypoint", Path(__file__).parents[1] / "entrypoint.py"
)
assert spec is not None and spec.loader is not None
entrypoint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entrypoint)


@pytest.fixture
def environment() -> dict[str, str]:
    """Supply synthetic credentials, never real account configuration."""
    return {
        "ACCOUNT_EMAIL": "test@example.com",
        "ACCOUNT_PASSWORD": "test-only",
    }


def test_defaults(environment: dict[str, str]) -> None:
    """Default to a single headless run without passing secrets as arguments."""
    assert entrypoint.build_command(environment) == [
        sys.executable, "/app/conso_downloader.py", "--headless",
    ]


def test_period_and_loop(environment: dict[str, str]) -> None:
    """Translate explicit period and loop settings to the existing CLI."""
    environment.update({
        "START_DATE": "01/01/2025",
        "END_DATE": "31/01/2025",
        "LOOP": "true",
        "INTERVAL": "60",
    })
    assert entrypoint.build_command(environment)[2:] == [
        "--headless", "--start-date", "01/01/2025",
        "--end-date", "31/01/2025", "--loop", "--interval", "60",
    ]


@pytest.mark.parametrize(
    "updates",
    [
        {"ACCOUNT_EMAIL": ""},
        {"ACCOUNT_PASSWORD": ""},
        {"LOOP": "maybe"},
        {"INTERVAL": "0"},
        {"INTERVAL": "-1"},
        {"INTERVAL": "invalid"},
        {"START_DATE": "2025-01-01"},
        {"END_DATE": "31/02/2025"},
        {"START_DATE": "02/01/2025", "END_DATE": "01/01/2025"},
        {"END_DATE": "01/01/2999"},
        {"START_DATE": "01/01/2024", "END_DATE": "31/12/2025"},
    ],
)
def test_invalid_environment(
    environment: dict[str, str], updates: dict[str, str]
) -> None:
    """Reject missing credentials and malformed settings before launching."""
    environment.update(updates)
    with pytest.raises(ValueError):
        entrypoint.build_command(environment)
