"""Shared fixtures."""
import pytest


@pytest.fixture(autouse=True)
def mock_bluetooth():
    """Not needed here; the original breaks when habluetooth is newer than the test package."""


@pytest.fixture(name="mock_bluetooth_adapters", autouse=True)
def mock_bluetooth_adapters_fixture():
    """See above."""
