"""Unit tests for the push content fetch-merge logic (_merge.py)."""
import copy

from moengage_mcp.campaigns.tool_impl._merge import (
    merge_push_update,
    strip_ids,
    extract_stored_push,
    is_multi_locale_push,
)


def _stored_campaign():
    """A stored push campaign as returned by the search endpoint (trimmed)."""
    return {
        "campaign_id": "cmp1",
        "campaign_delivery_type": "PERIODIC",
        "basic_details": {
            "name": "Daily digest",
            "tags": ["lifecycle", "digest"],
            "platforms": ["ANDROID", "IOS"],
            "platform_specific_details": {
                "android": {"push_amp_plus_enabled": False, "_id": "a1"},
                "ios": {
                    "send_to_all_eligible_device": True,
                    "exclude_provisional_push_devices": False,
                    "send_to_only_provisional_push_enabled_devices": False,
                    "_id": "a2",
                },
            },
            "_id": "b1",
        },
        "campaign_content": {
            "locales": [],
            "content": {
                "push": {
                    "android": {
                        "template_type": "BASIC",
                        "basic_details": {
                            "notification_channel": "news",
                            "title": "Old title",
                            "message": "Old message",
                            "default_click_action": "DEEPLINKING",
                            "default_click_action_value": "myapp:///home",
                            "key_value_pairs": [],
                            "_id": "c1",
                        },
                        "buttons": [],
                        "advanced": {"icon_type_in_notification": "app_icon", "_id": "c2"},
                    },
                    "ios": {
                        "template_type": "BASIC",
                        "basic_details": {
                            "title": "Old title",
                            "message": "Old message",
                            "rich_media_type": "Image",
                            "default_click_action": "DEEPLINKING",
                            "default_click_action_value": "myapp://home",
                            "_id": "c3",
                        },
                        "buttons": [{"_id": "c4"}],
                        "advanced": {"enable_ios_badge": True, "_id": "c5"},
                    },
                }
            },
        },
    }


def _params(**overrides):
    base = {}
    base.update(overrides)
    return base


def test_single_field_change_preserves_everything_else():
    content, basic, platforms = merge_push_update(
        _stored_campaign(),
        _params(ios_default_click_action_value="myapp://home/inbox"),
    )
    ios = content["content"]["push"]["ios"]["basic_details"]
    android = content["content"]["push"]["android"]["basic_details"]
    assert ios["default_click_action_value"] == "myapp://home/inbox"
    assert ios["title"] == "Old title"
    assert android["default_click_action_value"] == "myapp:///home"
    assert android["notification_channel"] == "news"
    assert content["content"]["push"]["ios"]["advanced"] == {"enable_ios_badge": True}
    assert basic["name"] == "Daily digest"
    assert basic["tags"] == ["lifecycle", "digest"]
    assert basic["platforms"] == ["ANDROID", "IOS"]
    assert basic["platform_specific_details"]["ios"]["send_to_all_eligible_device"] is True
    assert platforms == ["ANDROID", "IOS"]


def test_rich_media_landmine_defused():
    content, _, _ = merge_push_update(_stored_campaign(), _params(push_title="New"))
    ios = content["content"]["push"]["ios"]["basic_details"]
    assert "rich_media_type" not in ios
    assert ios["title"] == "New"


def test_rich_media_kept_when_value_present():
    stored = _stored_campaign()
    stored["campaign_content"]["content"]["push"]["ios"]["basic_details"][
        "rich_media_value"
    ] = "https://example.com/pic.png"
    content, _, _ = merge_push_update(stored, _params())
    ios = content["content"]["push"]["ios"]["basic_details"]
    assert ios["rich_media_type"] == "Image"


def test_shared_title_overlays_both_platforms_ios_param_wins():
    content, _, _ = merge_push_update(
        _stored_campaign(), _params(push_title="Both", ios_title="iOS only")
    )
    assert content["content"]["push"]["android"]["basic_details"]["title"] == "Both"
    assert content["content"]["push"]["ios"]["basic_details"]["title"] == "iOS only"


def test_team_dropped_for_periodic():
    stored = _stored_campaign()
    stored["basic_details"]["team"] = "growth"
    _, basic, _ = merge_push_update(stored, _params())
    assert "team" not in basic


def test_team_kept_for_event_triggered():
    stored = _stored_campaign()
    stored["campaign_delivery_type"] = "EVENT_TRIGGERED"
    stored["basic_details"]["team"] = "growth"
    _, basic, _ = merge_push_update(stored, _params())
    assert basic["team"] == "growth"


def test_ids_stripped_everywhere():
    content, basic, _ = merge_push_update(_stored_campaign(), _params())
    def assert_no_ids(obj):
        if isinstance(obj, dict):
            assert "_id" not in obj
            for v in obj.values():
                assert_no_ids(v)
        elif isinstance(obj, list):
            for v in obj:
                assert_no_ids(v)
    assert_no_ids(content)
    assert_no_ids(basic)


def test_multi_locale_returns_none():
    stored = _stored_campaign()
    push = stored["campaign_content"]["content"].pop("push")
    stored["campaign_content"]["content"]["default"] = {"push": push}
    stored["campaign_content"]["content"]["fr"] = {"push": copy.deepcopy(push)}
    assert merge_push_update(stored, _params(push_title="x")) is None


def test_platform_without_stored_content_returns_none():
    assert (
        merge_push_update(_stored_campaign(), _params(platforms=["ANDROID", "IOS", "WEB"]))
        is None
    )


def test_platform_subset_narrows_output():
    content, basic, platforms = merge_push_update(
        _stored_campaign(), _params(platforms=["ANDROID"])
    )
    assert platforms == ["ANDROID"]
    assert basic["platforms"] == ["ANDROID"]
    assert list(content["content"]["push"].keys()) == ["android"]


def test_platform_override_replaces_block():
    override = {"template_type": "BASIC", "basic_details": {"title": "X", "message": "Y"}}
    content, _, _ = merge_push_update(
        _stored_campaign(), _params(ios_push_content_override=override)
    )
    assert content["content"]["push"]["ios"] == override


def test_provisional_switch_rebuilds_ios_psd():
    _, basic, _ = merge_push_update(
        _stored_campaign(), _params(ios_exclude_provisional=True)
    )
    ios_psd = basic["platform_specific_details"]["ios"]
    assert ios_psd == {
        "send_to_all_eligible_device": False,
        "exclude_provisional_push_devices": True,
        "send_to_only_provisional_push_enabled_devices": False,
    }


def test_stored_input_not_mutated():
    stored = _stored_campaign()
    snapshot = copy.deepcopy(stored)
    merge_push_update(stored, _params(push_title="New", tags=["x"]))
    assert stored == snapshot


def test_strip_ids_and_extract_helpers():
    assert strip_ids({"_id": "x", "a": [{"_id": "y", "b": 1}]}) == {"a": [{"b": 1}]}
    assert extract_stored_push({"campaign_content": {"content": {}}}) is None
    assert extract_stored_push({}) is None


def test_is_multi_locale_push():
    stored = _stored_campaign()
    assert is_multi_locale_push(stored) is False
    push = stored["campaign_content"]["content"].pop("push")
    stored["campaign_content"]["content"]["default"] = {"push": push}
    stored["campaign_content"]["content"]["fr"] = {"push": copy.deepcopy(push)}
    assert is_multi_locale_push(stored) is True
    assert is_multi_locale_push({"campaign_content": {"content": {}}}) is False


def test_param_for_absent_platform_returns_none():
    stored = _stored_campaign()
    del stored["campaign_content"]["content"]["push"]["ios"]
    stored["basic_details"]["platforms"] = ["ANDROID"]
    del stored["basic_details"]["platform_specific_details"]["ios"]
    assert (
        merge_push_update(stored, _params(ios_default_click_action_value="myapp://x"))
        is None
    )
    # web params on an android+ios campaign are equally unmergeable
    assert (
        merge_push_update(_stored_campaign(), _params(web_redirect_url="https://e.com"))
        is None
    )
    # narrowing platforms while passing a param for the dropped platform too
    assert (
        merge_push_update(
            _stored_campaign(), _params(platforms=["ANDROID"], ios_title="x")
        )
        is None
    )


def test_provisional_false_rebuilds_to_send_all():
    stored = _stored_campaign()
    stored["basic_details"]["platform_specific_details"]["ios"] = {
        "send_to_all_eligible_device": False,
        "exclude_provisional_push_devices": True,
        "send_to_only_provisional_push_enabled_devices": False,
    }
    _, basic, _ = merge_push_update(stored, _params(ios_exclude_provisional=False))
    assert basic["platform_specific_details"]["ios"] == {
        "send_to_all_eligible_device": True,
        "exclude_provisional_push_devices": False,
        "send_to_only_provisional_push_enabled_devices": False,
    }


def test_only_provisional_mode():
    _, basic, _ = merge_push_update(
        _stored_campaign(), _params(ios_send_to_only_provisional=True)
    )
    assert basic["platform_specific_details"]["ios"] == {
        "send_to_all_eligible_device": False,
        "exclude_provisional_push_devices": False,
        "send_to_only_provisional_push_enabled_devices": True,
    }
