"""The set_homework_done action only touches homework the integration knows."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.somtoday.api import SomtodayApiError
from custom_components.somtoday.const import DOMAIN
from custom_components.somtoday.services import SET_HOMEWORK_DONE_SCHEMA, _set_homework_done


def coordinator(assignments):
    return SimpleNamespace(_assessment_assignments=assignments,
                           client=SimpleNamespace(set_homework_done=AsyncMock()),
                           async_request_refresh=AsyncMock())


def call(hass_data, **data):
    return SimpleNamespace(hass=SimpleNamespace(data={DOMAIN: hass_data}),
                           data=SET_HOMEWORK_DONE_SCHEMA(data))


def hw(identifier):
    return {"links": [{"id": identifier}]}


@pytest.mark.asyncio
async def test_ticks_the_owning_pupil_and_refreshes():
    c = coordinator({"11": [hw("500"), hw("501")], "12": [hw("600")]})
    await _set_homework_done(call({"e": c}, assignment_id=501, done="true"))
    c.client.set_homework_done.assert_awaited_once_with("11", "501", True)
    c.async_request_refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_undo_sends_false():
    c = coordinator({"11": [hw("500")]})
    await _set_homework_done(call({"e": c}, assignment_id="500", done=False))
    c.client.set_homework_done.assert_awaited_once_with("11", "500", False)


@pytest.mark.asyncio
async def test_unknown_homework_is_refused_without_a_write():
    c = coordinator({"11": [hw("500")], "12": None})
    with pytest.raises(ServiceValidationError):
        await _set_homework_done(call({"e": c}, assignment_id="999", done=True))
    c.client.set_homework_done.assert_not_awaited()


@pytest.mark.asyncio
async def test_shared_homework_needs_a_pupil():
    c = coordinator({"11": [hw("500")], "12": [hw("500")]})
    with pytest.raises(ServiceValidationError):
        await _set_homework_done(call({"e": c}, assignment_id="500", done=True))
    await _set_homework_done(call({"e": c}, assignment_id="500", done=True, student_id="12"))
    c.client.set_homework_done.assert_awaited_once_with("12", "500", True)


@pytest.mark.asyncio
async def test_somtoday_refusal_becomes_an_action_error():
    c = coordinator({"11": [hw("500")]})
    c.client.set_homework_done.side_effect = SomtodayApiError("forbidden")
    with pytest.raises(HomeAssistantError):
        await _set_homework_done(call({"e": c}, assignment_id="500", done=True))
    c.async_request_refresh.assert_not_awaited()


def test_ids_must_be_numeric():
    import voluptuous as vol
    with pytest.raises(vol.Invalid):
        SET_HOMEWORK_DONE_SCHEMA({"assignment_id": "../x", "done": True})
