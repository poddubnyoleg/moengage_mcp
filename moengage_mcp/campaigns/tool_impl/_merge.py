"""Fetch-merge support for push content updates.

MoEngage's update endpoint revalidates every provided sub-object wholesale, so
a PATCH that touches any push-content field must resend a complete, valid
campaign_content block — and a complete basic_details block (name, platforms,
platform_specific_details; tags too, or they are silently wiped). Requiring
callers to resupply all of that to change one field is error-prone, so
update_campaign fetches the stored campaign and overlays only the caller's
params on top of it. This module holds the pure merge logic.
"""
from typing import List, Optional, Tuple

# Flat param name -> key inside <platform>.basic_details
_ANDROID_BASIC = {
    "android_notification_channel": "notification_channel",
    "android_default_click_action": "default_click_action",
    "android_default_click_action_value": "default_click_action_value",
    "android_image_url": "image_url",
    "android_input_gif_url": "input_gif_url",
    "android_key_value_pairs": "key_value_pairs",
    "android_summary": "summary",
    "android_background_color_code": "background_color_code",
    "android_app_name_color_code": "app_name_color_code",
    "android_notification_control_color": "notification_control_color",
    "android_include_app_name_and_time": "include_app_name_and_time",
    "android_include_title_and_message": "include_title_and_message",
    "android_apply_background_color_in_text_editor": "apply_background_color_in_text_editor",
    "android_image_scaling": "image_scaling",
    "android_banner_image_url": "banner_image_url",
    "android_collapsed_push_notification": "collapsed_push_notification",
    "android_carousel_content": "carousel_content",
}
# Flat param name -> key on the <platform> block itself
_ANDROID_BLOCK = {
    "android_template_type": "template_type",
    "android_custom_template_id": "custom_template_id",
    "android_custom_template_version": "custom_template_version",
    "android_timer": "timer",
    "android_template_backup": "template_backup",
    "android_buttons": "buttons",
    "android_advanced": "advanced",
}
_IOS_BASIC = {
    "ios_title": "title",
    "ios_message": "message",
    "ios_default_click_action": "default_click_action",
    "ios_default_click_action_value": "default_click_action_value",
    "ios_subtitle": "subtitle",
    "ios_allow_bg_refresh": "allow_bg_refresh",
    "ios_rich_media_type": "rich_media_type",
    "ios_rich_media_value": "rich_media_value",
    "ios_image_url": "image_url",
    "ios_input_gif_url": "input_gif_url",
    "ios_key_value_pairs": "key_value_pairs",
    "ios_background_color_code": "background_color_code",
    "ios_apply_background_color_in_text_editor": "apply_background_color_in_text_editor",
    "ios_carousel_content": "carousel_content",
}
_IOS_BLOCK = {
    "ios_template_type": "template_type",
    "ios_custom_template_id": "custom_template_id",
    "ios_custom_template_version": "custom_template_version",
    "ios_template_backup": "template_backup",
    "ios_buttons": "buttons",
    "ios_advanced": "advanced",
}
_WEB_BASIC = {
    "web_redirect_url": "redirect_url",
    "web_image_url": "image_url",
    "web_auto_dismiss_notification": "auto_dismiss_notification",
}
_WEB_BLOCK = {
    "web_buttons": "buttons",
    "web_advanced": "advanced",
}

_PLATFORM_MAPS = {
    "android": (_ANDROID_BASIC, _ANDROID_BLOCK, "android_push_content_override"),
    "ios": (_IOS_BASIC, _IOS_BLOCK, "ios_push_content_override"),
    "web": (_WEB_BASIC, _WEB_BLOCK, "web_push_content_override"),
}


def strip_ids(obj):
    """Recursively drop `_id` keys — MoEngage returns them on read but regenerates
    them on write; resending stale ones is at best noise."""
    if isinstance(obj, dict):
        return {k: strip_ids(v) for k, v in obj.items() if k != "_id"}
    if isinstance(obj, list):
        return [strip_ids(item) for item in obj]
    return obj


def extract_stored_push(stored_campaign: dict) -> Optional[dict]:
    """Return the single-locale push content block ({platform: block}), or None.

    Multi-locale campaigns key content by locale (content.{locale}.push); merging
    only one locale would wipe the others on write, so those return None and the
    caller falls back to explicit params.
    """
    content = ((stored_campaign.get("campaign_content") or {}).get("content")) or {}
    push = content.get("push")
    return push if isinstance(push, dict) else None


def is_multi_locale_push(stored_campaign: dict) -> bool:
    """True when push content is locale-keyed (content.{locale}.push).

    Such campaigns must not be updated via flat params at all: the built
    content block would replace every locale with a single one.
    """
    content = ((stored_campaign.get("campaign_content") or {}).get("content")) or {}
    if "push" in content:
        return False
    return any(isinstance(v, dict) and "push" in v for v in content.values())


def _params_touch_absent_platform(params: dict, platforms_upper: List[str]) -> bool:
    """True when a set platform-prefixed param targets a platform not being updated.

    Silently succeeding while ignoring e.g. an ios_* param on an Android-only
    update would report success for a change that was never applied.
    """
    extra = {
        "android": ("android_push_amp_plus_enabled",),
        "ios": (
            "ios_send_to_all_eligible_device",
            "ios_exclude_provisional",
            "ios_send_to_only_provisional",
        ),
        "web": (),
    }
    active = {p.lower() for p in platforms_upper}
    for platform, (basic_map, block_map, override_param) in _PLATFORM_MAPS.items():
        if platform in active:
            continue
        names = list(basic_map) + list(block_map) + [override_param] + list(extra[platform])
        if any(params.get(name) is not None for name in names):
            return True
    return False


def merge_push_update(
    stored_campaign: dict, params: dict
) -> Optional[Tuple[dict, dict, List[str]]]:
    """Overlay caller params on a stored campaign's push content.

    params is the flat-param namespace of update_campaign (a name -> value dict);
    only non-None entries are applied. Returns (campaign_content, basic_details,
    platforms_upper), or None when the stored shape cannot be merged safely:
    multi-locale content, missing/empty platforms, or a requested platform the
    stored campaign has no content block for (nothing to merge onto).

    The returned basic_details is the complete stored block (minus `_id`s) with
    platforms / platform_specific_details refreshed — resending it wholesale is
    what stops the API from nulling out name or tags. `team` is dropped for
    PERIODIC campaigns (the update endpoint rejects the key for that delivery
    type). A stored ios rich_media_type without a rich_media_value is dropped
    too: MoEngage stores that combination itself on API-created campaigns, but
    rejects it on write (the "rich_media landmine").
    """
    stored_push = extract_stored_push(stored_campaign)
    if not stored_push:
        return None

    stored_basic = stored_campaign.get("basic_details") or {}
    requested = params.get("platforms")
    platforms_upper = [
        p.strip().upper() for p in (requested or stored_basic.get("platforms") or [])
    ]
    if not platforms_upper:
        return None
    if any(p.lower() not in stored_push for p in platforms_upper):
        return None
    if _params_touch_absent_platform(params, platforms_upper):
        return None

    push_content = {}
    for platform in platforms_upper:
        key = platform.lower()
        basic_map, block_map, override_param = _PLATFORM_MAPS[key]
        override = params.get(override_param)
        if override is not None:
            push_content[key] = override
            continue
        block = strip_ids(stored_push[key])
        basic = dict(block.get("basic_details") or {})
        if params.get("push_title") is not None:
            basic["title"] = params["push_title"]
        if params.get("push_message") is not None:
            basic["message"] = params["push_message"]
        for param_name, basic_key in basic_map.items():
            if params.get(param_name) is not None:
                basic[basic_key] = params[param_name]
        if basic.get("rich_media_type") and not basic.get("rich_media_value"):
            basic.pop("rich_media_type")
        block["basic_details"] = basic
        for param_name, block_key in block_map.items():
            if params.get(param_name) is not None:
                block[block_key] = params[param_name]
        push_content[key] = block

    psd = strip_ids(stored_basic.get("platform_specific_details") or {})
    if "ANDROID" in platforms_upper:
        android_psd = dict(psd.get("android") or {})
        if params.get("android_push_amp_plus_enabled") is not None:
            android_psd["push_amp_plus_enabled"] = params["android_push_amp_plus_enabled"]
        android_psd.setdefault("push_amp_plus_enabled", False)
        psd["android"] = android_psd
    if "IOS" in platforms_upper:
        # The three flags are one mode selector; any of them being passed
        # (True OR False) rebuilds the trio — a False must be able to switch
        # a stored exclude/only mode back to send-to-all.
        _mode_params = (
            "ios_exclude_provisional",
            "ios_send_to_only_provisional",
            "ios_send_to_all_eligible_device",
        )
        if any(params.get(name) is not None for name in _mode_params):
            if params.get("ios_exclude_provisional"):
                ios_psd = {
                    "send_to_all_eligible_device": False,
                    "exclude_provisional_push_devices": True,
                    "send_to_only_provisional_push_enabled_devices": False,
                }
            elif params.get("ios_send_to_only_provisional"):
                ios_psd = {
                    "send_to_all_eligible_device": False,
                    "exclude_provisional_push_devices": False,
                    "send_to_only_provisional_push_enabled_devices": True,
                }
            else:
                send_all = params.get("ios_send_to_all_eligible_device")
                ios_psd = {
                    "send_to_all_eligible_device": True if send_all is None else send_all,
                    "exclude_provisional_push_devices": False,
                    "send_to_only_provisional_push_enabled_devices": False,
                }
        else:
            ios_psd = dict(psd.get("ios") or {}) or {
                "send_to_all_eligible_device": True,
                "exclude_provisional_push_devices": False,
                "send_to_only_provisional_push_enabled_devices": False,
            }
        psd["ios"] = ios_psd

    basic_details = strip_ids(stored_basic)
    basic_details["platforms"] = platforms_upper
    basic_details["platform_specific_details"] = psd
    if (stored_campaign.get("campaign_delivery_type") or "").upper() == "PERIODIC":
        basic_details.pop("team", None)

    return {"content": {"push": push_content}}, basic_details, platforms_upper
