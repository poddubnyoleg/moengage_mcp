"""Update-side scheduling guard: compare against stored, not key presence —
the API requires delivery_type on every scheduling update, so an unchanged
pass-through must be allowed or Scheduled campaigns can't be rescheduled."""

import pytest

from moengage_mcp.campaigns.tool_impl import update as update_mod


_STORED = {
    "campaign_id": "c1",
    "scheduling_details": {"delivery_type": "AT_FIXED_TIME", "start_time": "2026-08-13T10:00:00"},
}


@pytest.fixture
def captured_update(monkeypatch):
    calls = []
    monkeypatch.setattr(update_mod._api, "update",
                        lambda cid, payload: calls.append(payload) or {"success": True, "response": None})
    monkeypatch.setattr(update_mod, "_fetch_stored_campaign", lambda _id: _STORED)
    return calls


def _reschedule(delivery_type="AT_FIXED_TIME", start_time="2036-08-13T10:00:00"):
    return update_mod.update_campaign(
        campaign_id="c1", updated_by="qa@example.com", channel="push",
        campaign_status="Scheduled",
        scheduling_details={"delivery_type": delivery_type, "start_time": start_time},
    )


def test_reschedule_with_unchanged_delivery_type_allowed(captured_update):
    result = _reschedule()
    assert result["success"] is True
    assert captured_update[0]["scheduling_details"]["start_time"] == "2036-08-13T10:00:00"


def test_delivery_type_change_still_rejected(captured_update):
    result = _reschedule(delivery_type="ASAP")
    assert result["success"] is False
    assert "Cannot change 'scheduling_details.delivery_type' for SCHEDULED" in result["error"]
    assert captured_update == []


def test_fail_safe_reject_when_stored_fetch_fails(captured_update, monkeypatch):
    monkeypatch.setattr(update_mod, "_fetch_stored_campaign", lambda _id: None)
    result = _reschedule()
    assert result["success"] is False
    assert captured_update == []
