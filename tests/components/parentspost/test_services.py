import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.parentspost.const import DOMAIN

from . import BASE_URL, SCHOOL, setup_entry

LETTER_KEY = "letter-uuid:recipient-uuid"
LETTER = {
    "title": "Wandertag",
    "text": "Am Freitag ist Wandertag.",
    "attachments": [],
    "confirmation": {"required": True, "done": False, "type": "read", "needs_choice": False},
}


async def test_get_letter_answers_the_letter_of_the_app(hass, aioclient_mock, frozen_now):
    await setup_entry(hass, aioclient_mock)
    aioclient_mock.get(f"{BASE_URL}/api/integration/letter?school={SCHOOL}&id={LETTER_KEY}", json=LETTER)

    response = await hass.services.async_call(
        DOMAIN, "get_letter", {"school_id": SCHOOL, "id": LETTER_KEY}, blocking=True, return_response=True
    )

    assert response["title"] == "Wandertag"
    assert response["text"] == "Am Freitag ist Wandertag."
    assert response["confirmation"]["required"] is True
    assert response["id"] == LETTER_KEY
    assert response["school_id"] == SCHOOL


async def test_confirm_letter_posts_to_the_app(hass, aioclient_mock, frozen_now):
    await setup_entry(hass, aioclient_mock)
    aioclient_mock.post(
        f"{BASE_URL}/api/integration/letter/confirm", json={"ok": True, "message_key": "k", "message": "Bestätigt"}
    )

    response = await hass.services.async_call(
        DOMAIN, "confirm_letter", {"school_id": SCHOOL, "id": LETTER_KEY}, blocking=True, return_response=True
    )

    assert response["ok"] is True
    assert response["message"] == "Bestätigt"
    sent = [call for call in aioclient_mock.mock_calls if str(call[1]).endswith("/letter/confirm")]
    assert sent[-1][2] == {"school": SCHOOL, "id": LETTER_KEY}


async def test_an_unknown_school_is_refused(hass, aioclient_mock, frozen_now):
    await setup_entry(hass, aioclient_mock)

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "get_letter", {"school_id": "nope", "id": LETTER_KEY}, blocking=True, return_response=True
        )


async def test_a_bad_letter_id_is_refused(hass, aioclient_mock, frozen_now):
    await setup_entry(hass, aioclient_mock)

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "get_letter", {"school_id": SCHOOL, "id": "only-one-part"}, blocking=True, return_response=True
        )


async def test_an_app_error_becomes_a_home_assistant_error(hass, aioclient_mock, frozen_now):
    await setup_entry(hass, aioclient_mock)
    aioclient_mock.get(f"{BASE_URL}/api/integration/letter?school={SCHOOL}&id={LETTER_KEY}", status=502)

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN, "get_letter", {"school_id": SCHOOL, "id": LETTER_KEY}, blocking=True, return_response=True
        )
