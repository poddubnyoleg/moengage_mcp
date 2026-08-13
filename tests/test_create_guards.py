"""Unit tests for the create-side guards learned live 2026-08-10.

Covers: PERIODIC required-block pre-validation and auto-supply, the
scheduling_details create-schema quirks (user_timezone_details rejection,
campaign_throttle_rpm relocation), the create-path rich_media landmine
sanitizer, iOS eligibility defaulting under a campaign_content override,
and the flow-push-step update refusal.
"""

import copy

import pytest

from moengage_mcp.campaigns.tool_impl._builders import sanitize_push_content_rich_media
from moengage_mcp.campaigns.tool_impl import create as create_mod
from moengage_mcp.campaigns.tool_impl import update as update_mod


# ---------------------------------------------------------------------------
# sanitize_push_content_rich_media
# ---------------------------------------------------------------------------

def _plain_content(rich_media_value=None):
    ios_bd = {"title": "t", "message": "m", "rich_media_type": "Image"}
    if rich_media_value is not None:
        ios_bd["rich_media_value"] = rich_media_value
    return {
        "push": {
            "android": {"basic_details": {"title": "t", "message": "m"}},
            "ios": {"basic_details": ios_bd},
        }
    }


def _locale_content():
    def block():
        return {
            "push": {
                "ios": {"basic_details": {"title": "t", "message": "m",
                                          "rich_media_type": "Image"}},
            }
        }
    return {"default": block(), "German_": block()}


def test_plain_valueless_rich_media_stripped():
    content = _plain_content()
    out, warnings = sanitize_push_content_rich_media(content)
    assert "rich_media_type" not in out["push"]["ios"]["basic_details"]
    assert len(warnings) == 1
    # input not mutated
    assert "rich_media_type" in content["push"]["ios"]["basic_details"]


def test_plain_rich_media_kept_when_value_present():
    out, warnings = sanitize_push_content_rich_media(_plain_content("https://x/img.png"))
    assert out["push"]["ios"]["basic_details"]["rich_media_type"] == "Image"
    assert warnings == []


def test_locale_keyed_rich_media_stripped_per_locale():
    out, warnings = sanitize_push_content_rich_media(_locale_content())
    for locale in ("default", "German_"):
        assert "rich_media_type" not in out[locale]["push"]["ios"]["basic_details"]
    assert len(warnings) == 2
    assert any("German_" in w for w in warnings)


def test_non_dict_passthrough():
    out, warnings = sanitize_push_content_rich_media(None)
    assert out is None and warnings == []


# ---------------------------------------------------------------------------
# create_campaign PERIODIC guards
# ---------------------------------------------------------------------------

_MINIMAL_LOCALE_CONTENT = {
    "locales": ["default"],
    "content": {
        "default": {
            "push": {
                "android": {
                    "template_type": "BASIC",
                    "basic_details": {"title": "t", "message": "m"},
                },
                "ios": {
                    "template_type": "BASIC",
                    "basic_details": {"title": "t", "message": "m",
                                      "rich_media_type": "Image"},
                },
            }
        }
    },
}


def _periodic_kwargs(**overrides):
    kwargs = dict(
        channel="PUSH",
        campaign_delivery_type="PERIODIC",
        created_by="test@example.com",
        campaign_name="guard test",
        platforms=["ANDROID", "IOS"],
        campaign_content=copy.deepcopy(_MINIMAL_LOCALE_CONTENT),
        scheduling_details={
            "delivery_type": "AT_FIXED_TIME",
            "start_time": "2030-01-01T18:00:00",
            "periodic_details": {"sending_frequency": "DAILY", "repeat_frequency": 30},
        },
    )
    kwargs.update(overrides)
    return kwargs


@pytest.fixture()
def captured_create(monkeypatch):
    captured = {}

    def fake_create(payload):
        captured["payload"] = payload
        return {"success": True, "response": {"campaign_id": "abc123"}}

    monkeypatch.setattr(create_mod._api, "create", fake_create)
    return captured


def test_periodic_missing_sending_frequency_rejected_locally(captured_create):
    kwargs = _periodic_kwargs()
    kwargs["scheduling_details"]["periodic_details"] = {"repeat_frequency": 30}
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is False
    assert "sending_frequency" in result["error"]
    assert "payload" not in captured_create  # rejected before the API call


def test_periodic_missing_scheduling_delivery_type_rejected_locally(captured_create):
    kwargs = _periodic_kwargs()
    del kwargs["scheduling_details"]["delivery_type"]
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is False
    assert "AT_FIXED_TIME" in result["error"]
    assert "payload" not in captured_create


def test_periodic_autosupplies_delivery_controls_advanced_and_throttle(captured_create):
    result = create_mod.create_campaign(**_periodic_kwargs())
    assert result["success"] is True
    payload = captured_create["payload"]
    assert payload["delivery_controls"]["campaign_throttle_rpm"] == 100000
    assert "advanced" in payload


def test_periodic_caller_delivery_controls_gets_throttle_injected(captured_create):
    result = create_mod.create_campaign(
        **_periodic_kwargs(delivery_controls={"bypass_dnd": False})
    )
    assert result["success"] is True
    dc = captured_create["payload"]["delivery_controls"]
    assert dc["campaign_throttle_rpm"] == 100000
    assert dc["bypass_dnd"] is False


def test_throttle_relocated_from_scheduling_details(captured_create):
    kwargs = _periodic_kwargs()
    kwargs["scheduling_details"]["campaign_throttle_rpm"] = 5000
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is True
    payload = captured_create["payload"]
    assert "campaign_throttle_rpm" not in payload["scheduling_details"]
    assert payload["delivery_controls"]["campaign_throttle_rpm"] == 5000
    assert any("campaign_throttle_rpm" in w for w in result["create_warnings"])


def test_user_timezone_details_stripped_from_scheduling(captured_create):
    kwargs = _periodic_kwargs()
    kwargs["scheduling_details"]["user_timezone_details"] = {
        "send_in_user_timezone": False,
    }
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is True
    assert "user_timezone_details" not in captured_create["payload"]["scheduling_details"]
    assert any("user_timezone_details" in w for w in result["create_warnings"])


def test_ios_eligibility_defaulted_with_content_override(captured_create):
    result = create_mod.create_campaign(**_periodic_kwargs())
    assert result["success"] is True
    psd = captured_create["payload"]["basic_details"]["platform_specific_details"]
    assert psd["ios"]["send_to_all_eligible_device"] is True
    assert any("send_to_all_eligible_device" in w for w in result["create_warnings"])


def test_ios_eligibility_flat_param_respected(captured_create):
    result = create_mod.create_campaign(
        **_periodic_kwargs(ios_exclude_provisional=True)
    )
    assert result["success"] is True
    psd = captured_create["payload"]["basic_details"]["platform_specific_details"]
    assert psd["ios"]["exclude_provisional_push_devices"] is True
    assert psd["ios"]["send_to_all_eligible_device"] is False


def test_rich_media_stripped_from_content_override(captured_create):
    result = create_mod.create_campaign(**_periodic_kwargs())
    assert result["success"] is True
    ios_bd = captured_create["payload"]["campaign_content"]["content"]["default"]["push"]["ios"]["basic_details"]
    assert "rich_media_type" not in ios_bd
    assert any("rich_media_type" in w for w in result["create_warnings"])


def test_basic_details_override_untouched(captured_create):
    """An explicit basic_details override must win over the auto-built one."""
    override = {
        "name": "guard test",
        "platforms": ["ANDROID", "IOS"],
        "platform_specific_details": {
            "ios": {"send_to_all_eligible_device": True,
                    "exclude_provisional_push_devices": False,
                    "send_to_only_provisional_push_enabled_devices": False},
        },
    }
    result = create_mod.create_campaign(
        **_periodic_kwargs(basic_details=override)
    )
    assert result["success"] is True
    assert captured_create["payload"]["basic_details"]["platform_specific_details"] \
        == override["platform_specific_details"]


# ---------------------------------------------------------------------------
# update_campaign flow-step guards
# ---------------------------------------------------------------------------

def test_update_refuses_flow_step_preflight(monkeypatch):
    monkeypatch.setattr(
        update_mod, "_fetch_stored_campaign",
        lambda _cid: {"flow_id": "f1", "flow_name": "Some Flow",
                      "campaign_delivery_type": "ONE_TIME"},
    )
    result = update_mod.update_campaign(
        campaign_id="c1", updated_by="test@example.com", channel="PUSH",
        push_title="t", push_message="m", platforms=["ANDROID"],
    )
    assert result["success"] is False
    assert "Flow push step" in result["error"]
    assert "Import data from another campaign" in result["error"]


def test_update_one_time_server_error_gets_hint(monkeypatch):
    def fake_update(_cid, _payload):
        return {
            "success": False,
            "error": "Updation of only one time scheduled campaign is allowed",
            "status_code": 400,
            "api_response": '{"error": {"message": "Updation of only one time '
                            'scheduled campaign is allowed"}}',
        }

    monkeypatch.setattr(update_mod._api, "update", fake_update)
    result = update_mod.update_campaign(
        campaign_id="c1", updated_by="test@example.com", channel="PUSH",
        campaign_content={"locales": [], "content": {}},
    )
    assert result["success"] is False
    assert "Import data from another campaign" in result.get("hint", "")


# ---------------------------------------------------------------------------
# Panel-review regression tests (cross-model assess, 2026-08-10)
# ---------------------------------------------------------------------------

def test_throttle_not_deleted_outside_periodic_push(captured_create):
    """Misplaced throttle on a non-PERIODIC-PUSH create must stay in place
    (fail-loud at the server), never be silently deleted."""
    kwargs = _periodic_kwargs(campaign_delivery_type="ONE_TIME")
    kwargs["scheduling_details"]["campaign_throttle_rpm"] = 500
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is True
    payload = captured_create["payload"]
    assert payload["scheduling_details"]["campaign_throttle_rpm"] == 500
    assert not any(
        "campaign_throttle_rpm" in w for w in result.get("create_warnings", [])
    )


def test_user_timezone_details_kept_for_send_in_user_timezone(captured_create):
    kwargs = _periodic_kwargs()
    kwargs["scheduling_details"]["delivery_type"] = "SEND_IN_USER_TIMEZONE"
    kwargs["scheduling_details"]["user_timezone_details"] = {
        "send_in_user_timezone": True,
    }
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is True
    sched = captured_create["payload"]["scheduling_details"]
    assert sched["user_timezone_details"] == {"send_in_user_timezone": True}


def test_top_level_user_timezone_details_merged_into_scheduling_override(captured_create):
    # SEND_IN_USER_TIMEZONE requires the block INSIDE scheduling_details
    # (server 400 "Field is required", live 2026-08-13); the top-level param
    # must be merged into a scheduling_details dict override, not dropped.
    kwargs = _periodic_kwargs()
    kwargs["scheduling_details"]["delivery_type"] = "SEND_IN_USER_TIMEZONE"
    kwargs["user_timezone_details"] = {
        "send_in_user_timezone": True,
        "send_if_user_timezone_has_passed": False,
    }
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is True
    sched = captured_create["payload"]["scheduling_details"]
    assert sched["user_timezone_details"] == {
        "send_in_user_timezone": True,
        "send_if_user_timezone_has_passed": False,
    }


def test_top_level_user_timezone_details_still_stripped_for_fixed_time(captured_create):
    # The merge must not resurrect the block for AT_FIXED_TIME creates, where
    # the server rejects it ("Extra key passed in schema", live 2026-08-10).
    kwargs = _periodic_kwargs()
    kwargs["user_timezone_details"] = {"send_in_user_timezone": False}
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is True
    sched = captured_create["payload"]["scheduling_details"]
    assert "user_timezone_details" not in sched
    assert any("Stripped user_timezone_details" in w for w in result.get("create_warnings", []))


def test_platforms_derived_from_content_override(captured_create):
    kwargs = _periodic_kwargs(platforms=None)
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is True
    basic = captured_create["payload"]["basic_details"]
    assert basic["platforms"] == ["ANDROID", "IOS"]
    assert basic["platform_specific_details"]["ios"]["send_to_all_eligible_device"] is True
    assert any("Derived platforms" in w for w in result["create_warnings"])


def test_ios_mutually_exclusive_flags_follow_priority_chain(captured_create):
    result = create_mod.create_campaign(
        **_periodic_kwargs(
            ios_send_to_all_eligible_device=True,
            ios_send_to_only_provisional=True,
        )
    )
    assert result["success"] is True
    ios = captured_create["payload"]["basic_details"]["platform_specific_details"]["ios"]
    assert ios["send_to_only_provisional_push_enabled_devices"] is True
    assert ios["send_to_all_eligible_device"] is False
    assert ios["exclude_provisional_push_devices"] is False


def test_lowercase_scheduling_delivery_type_normalized(captured_create):
    kwargs = _periodic_kwargs()
    kwargs["scheduling_details"]["delivery_type"] = "at_fixed_time"
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is True
    assert captured_create["payload"]["scheduling_details"]["delivery_type"] \
        == "AT_FIXED_TIME"


def test_email_periodic_not_blocked_locally(monkeypatch):
    """EMAIL PERIODIC is unverified territory — no local hard block, no
    push-flavored delivery_controls auto-supply; the server decides."""
    captured = {}

    def fake_create(payload):
        captured["payload"] = payload
        return {"success": True, "response": {"campaign_id": "e1"}}

    monkeypatch.setattr(create_mod._api, "create", fake_create)
    result = create_mod.create_campaign(
        channel="EMAIL",
        campaign_delivery_type="PERIODIC",
        created_by="test@example.com",
        campaign_name="email periodic guard test",
        campaign_content={"content": {"email": {"subject": "s"}}},
        basic_details={"name": "email periodic guard test"},
        scheduling_details={"delivery_type": "AT_FIXED_TIME",
                            "start_time": "2030-01-01T18:00:00"},
    )
    assert result["success"] is True, result
    assert "delivery_controls" not in captured["payload"]


def test_create_warnings_present_on_failure(monkeypatch):
    monkeypatch.setattr(
        create_mod._api, "create",
        lambda _p: {"success": False, "error": "boom", "status_code": 400,
                    "api_response": "{}"},
    )
    kwargs = _periodic_kwargs()
    kwargs["scheduling_details"]["user_timezone_details"] = {
        "send_in_user_timezone": False,
    }
    result = create_mod.create_campaign(**kwargs)
    assert result["success"] is False
    assert any("user_timezone_details" in w for w in result["create_warnings"])
