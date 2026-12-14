"""Actions of the Somtoday integration."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import homeassistant.helpers.config_validation as cv

from .api import SomtodayApiError
from .const import DOMAIN
from .export import item_id

SERVICE_SET_HOMEWORK_DONE = "set_homework_done"
SET_HOMEWORK_DONE_SCHEMA = vol.Schema({
    vol.Required("assignment_id"): vol.All(vol.Coerce(str), vol.Match(r"^\d+$")),
    vol.Required("done"): cv.boolean,
    vol.Optional("student_id"): vol.All(vol.Coerce(str), vol.Match(r"^\d+$")),
})


def _owners(hass: HomeAssistant, assignment: str, student: str | None):
    """(coordinator, pupil) pairs whose current homework holds this assignment."""
    found = []
    for coordinator in hass.data.get(DOMAIN, {}).values():
        assignments = getattr(coordinator, "_assessment_assignments", None) or {}
        for pupil, items in assignments.items():
            if student and pupil != student:
                continue
            if items and any(item_id(item) == assignment for item in items):
                found.append((coordinator, pupil))
    return found


async def _set_homework_done(call: ServiceCall) -> None:
    """Set the pupil's own "gemaakt" tick of one homework item in Somtoday.

    Only homework the integration has read for that pupil can be changed, so
    the action cannot reach other pupils or arbitrary ids. After the write the
    data is refreshed, so calendars and sensors show the new state.
    """
    assignment = call.data["assignment_id"]
    owners = _owners(call.hass, assignment, call.data.get("student_id"))
    if not owners:
        raise ServiceValidationError(f"Homework {assignment} is not in the current Somtoday data")
    if len(owners) > 1:
        raise ServiceValidationError(
            f"Homework {assignment} belongs to more than one pupil; add student_id")
    coordinator, pupil = owners[0]
    try:
        await coordinator.client.set_homework_done(pupil, assignment, call.data["done"])
    except SomtodayApiError as err:
        raise HomeAssistantError(f"Somtoday did not accept the change: {err}") from err
    await coordinator.async_request_refresh()


def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions once, for all config entries."""
    if hass.services.has_service(DOMAIN, SERVICE_SET_HOMEWORK_DONE):
        return
    hass.services.async_register(
        DOMAIN, SERVICE_SET_HOMEWORK_DONE, _set_homework_done, schema=SET_HOMEWORK_DONE_SCHEMA)
