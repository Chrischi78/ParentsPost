"""Actions for automations: read a parent letter and send its read confirmation."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .api import AuthError, ConnectionError as AppConnectionError
from .const import ATTR_ENTRY_ID, ATTR_ID, ATTR_SCHOOL_ID, DOMAIN

SERVICE_GET_LETTER = "get_letter"
SERVICE_CONFIRM_LETTER = "confirm_letter"

SERVICE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_SCHOOL_ID): cv.string,
        vol.Required(ATTR_ID): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)


def _letter_key(value: str) -> str:
    letter_id, _, recipient_id = str(value or "").strip().partition(":")
    if not letter_id or not recipient_id:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="letter_id_invalid", translation_placeholders={"id": str(value)}
        )
    return f"{letter_id}:{recipient_id}"


def _coordinator(hass: HomeAssistant, entry_id: str | None, school_id: str) -> Any:
    entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED and (not entry_id or entry.entry_id == entry_id)
    ]
    for entry in entries:
        coordinator = entry.runtime_data
        schools = {school.id for school in coordinator.data.info.schools}
        if school_id in schools:
            return coordinator
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="school_not_found", translation_placeholders={"school": school_id}
    )


async def _call(coroutine: Any) -> dict[str, Any]:
    try:
        return await coroutine
    except AuthError as err:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="app_token_rejected") from err
    except AppConnectionError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="app_unreachable", translation_placeholders={"error": str(err)}
        ) from err


@callback
def async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_GET_LETTER):
        return

    async def get_letter(call: ServiceCall) -> ServiceResponse:
        school_id = call.data[ATTR_SCHOOL_ID]
        key = _letter_key(call.data[ATTR_ID])
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY_ID), school_id)
        letter = await _call(coordinator.api.letter(school_id, key))
        return {**letter, ATTR_ID: key, ATTR_SCHOOL_ID: school_id}

    async def confirm_letter(call: ServiceCall) -> ServiceResponse:
        school_id = call.data[ATTR_SCHOOL_ID]
        key = _letter_key(call.data[ATTR_ID])
        coordinator = _coordinator(hass, call.data.get(ATTR_ENTRY_ID), school_id)
        outcome = await _call(coordinator.api.confirm_letter(school_id, key))
        return {
            "ok": bool(outcome.get("ok")),
            "message": str(outcome.get("message") or ""),
            "message_key": str(outcome.get("message_key") or ""),
            ATTR_ID: key,
            ATTR_SCHOOL_ID: school_id,
        }

    hass.services.async_register(
        DOMAIN, SERVICE_GET_LETTER, get_letter, schema=SERVICE_SCHEMA, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_CONFIRM_LETTER,
        confirm_letter,
        schema=SERVICE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
