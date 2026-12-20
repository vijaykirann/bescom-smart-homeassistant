"""Config and options flow for the BESCOM Smart Meter integration."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv

from .api import BescomApi, BescomAuthError
from .const import (
    CONF_KNO,
    CONF_SCAN_MINUTES,
    DEFAULT_SCAN_MINUTES,
    DOMAIN,
    MAX_SCAN_MINUTES,
    MIN_SCAN_MINUTES,
)


async def _validate(hass, username: str, password: str) -> None:
    """Try to log in; raise BescomAuthError on failure."""
    api = BescomApi(username, password)
    await hass.async_add_executor_job(api.login)


class BescomConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the UI configuration."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            await self.async_set_unique_id(username.lower())
            self._abort_if_unique_id_configured()
            try:
                await _validate(self.hass, username, user_input[CONF_PASSWORD])
            except BescomAuthError:
                errors["base"] = "invalid_auth"
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"
            else:
                data = {
                    CONF_USERNAME: username,
                    CONF_PASSWORD: user_input[CONF_PASSWORD],
                }
                kno = (user_input.get(CONF_KNO) or "").strip()
                if kno:
                    data[CONF_KNO] = kno
                return self.async_create_entry(title=f"BESCOM ({username})", data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_USERNAME): cv.string,
                vol.Required(CONF_PASSWORD): cv.string,
                vol.Optional(CONF_KNO, default=""): cv.string,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return BescomOptionsFlow(config_entry)


class BescomOptionsFlow(OptionsFlow):
    """Let the user change the poll interval."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self._entry.options.get(CONF_SCAN_MINUTES, DEFAULT_SCAN_MINUTES)
        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_MINUTES, default=current): vol.All(
                    vol.Coerce(int),
                    vol.Range(min=MIN_SCAN_MINUTES, max=MAX_SCAN_MINUTES),
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
