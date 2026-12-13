"""Tests for Pyroscope setup and unload."""

from typing import Any
from unittest.mock import MagicMock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    CONF_PASSWORD,
    CONF_URL,
    CONF_USERNAME,
    __version__ as HA_VERSION,
)
from homeassistant.core import HomeAssistant

from custom_components.pyroscope.const import (
    CONF_APPLICATION_NAME,
    CONF_MEMORY_PROFILING,
    CONF_SAMPLE_RATE,
    DOMAIN,
)

DATA = {
    CONF_URL: "https://profiles.example.com",
    CONF_USERNAME: "123456",
    CONF_PASSWORD: "test-token",
    CONF_APPLICATION_NAME: "homeassistant",
}


@pytest.mark.parametrize(
    ("data", "options", "expected"),
    [
        pytest.param(
            DATA,
            {},
            {
                "application_name": "homeassistant",
                "server_address": "https://profiles.example.com",
                "basic_auth_username": "123456",
                "basic_auth_password": "test-token",
                "sample_rate": 100,
                "mem_enabled": False,
            },
            id="defaults",
        ),
        pytest.param(
            {
                CONF_URL: "http://pyroscope.local:4040",
                CONF_APPLICATION_NAME: "homeassistant",
            },
            {},
            {
                "application_name": "homeassistant",
                "server_address": "http://pyroscope.local:4040",
                "basic_auth_username": "",
                "basic_auth_password": "",
                "sample_rate": 100,
                "mem_enabled": False,
            },
            id="without-auth",
        ),
        pytest.param(
            DATA,
            {CONF_SAMPLE_RATE: 50, CONF_MEMORY_PROFILING: True},
            {
                "application_name": "homeassistant",
                "server_address": "https://profiles.example.com",
                "basic_auth_username": "123456",
                "basic_auth_password": "test-token",
                "sample_rate": 50,
                "mem_enabled": True,
            },
            id="with-options",
        ),
    ],
)
async def test_setup_and_unload(
    hass: HomeAssistant,
    mock_pyroscope: MagicMock,
    data: dict[str, Any],
    options: dict[str, Any],
    expected: dict[str, Any],
) -> None:
    """Setup starts the profiler from the entry's data and options, unload stops it."""
    entry = MockConfigEntry(domain=DOMAIN, data=data, options=options)
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    mock_pyroscope.configure.assert_called_once_with(
        **expected, tags={"ha_version": HA_VERSION}
    )

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    mock_pyroscope.shutdown.assert_called_once()
