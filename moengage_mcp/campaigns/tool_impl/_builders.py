"""Shared builder functions for campaign create/update/test tools.

Each builder constructs a nested sub-object from flat scalar params.
Only fields with non-None values are included in the output.
"""

from typing import Optional, List


# ---------------------------------------------------------------------------
# Email content builder
# ---------------------------------------------------------------------------

def build_email_content(
    campaign_name: str,
    subject: Optional[str] = None,
    sender_name: Optional[str] = None,
    from_address: Optional[str] = None,
    reply_to_address: Optional[str] = None,
    html_content: Optional[str] = None,
    template_id: Optional[str] = None,
    preview_text: Optional[str] = None,
    cc_ids: Optional[List[str]] = None,
    bcc_ids: Optional[List[str]] = None,
    custom_template_version: Optional[int] = None,
    attachments: Optional[List[dict]] = None,
) -> dict:
    """Build campaign_content.content.email from flat params.

    Returns:
        {"content": {"email": {...}}}
    """
    email = {}
    if from_address is not None:
        email["from_address"] = from_address
        email["reply_to_address"] = reply_to_address or from_address
    if subject is not None:
        email["subject"] = subject
    if subject or not template_id:
        email["sender_name"] = sender_name or campaign_name
    if preview_text is not None:
        email["preview_text"] = preview_text
    if template_id is not None:
        email["custom_template_id"] = template_id
        # MoEngage requires custom_template_version alongside custom_template_id
        email["custom_template_version"] = custom_template_version if custom_template_version is not None else 1
    elif html_content is not None:
        email["html_content"] = html_content
    if cc_ids is not None:
        email["cc_ids"] = cc_ids
    if bcc_ids is not None:
        email["bcc_ids"] = bcc_ids
    if attachments is not None:
        email["attachments"] = attachments
    return {"content": {"email": email}}


# ---------------------------------------------------------------------------
# Push content builder
# ---------------------------------------------------------------------------

def build_push_content(
    platforms_upper: List[str],
    push_title: str,
    push_message: str,
    # Android params
    android_notification_channel: Optional[str] = None,
    android_default_click_action: Optional[str] = None,
    android_default_click_action_value: Optional[str] = None,
    android_image_url: Optional[str] = None,
    android_input_gif_url: Optional[str] = None,
    android_key_value_pairs: Optional[List[dict]] = None,
    android_buttons: Optional[List[dict]] = None,
    android_advanced: Optional[dict] = None,
    android_push_content_override: Optional[dict] = None,
    android_summary: Optional[str] = None,
    android_push_amp_plus_enabled: Optional[bool] = None,
    android_template_type: Optional[str] = None,
    android_custom_template_id: Optional[str] = None,
    android_custom_template_version: Optional[int] = None,
    android_timer: Optional[dict] = None,
    android_template_backup: Optional[dict] = None,
    android_carousel_content: Optional[dict] = None,
    android_background_color_code: Optional[str] = None,
    android_app_name_color_code: Optional[str] = None,
    android_notification_control_color: Optional[str] = None,
    android_include_app_name_and_time: Optional[bool] = None,
    android_include_title_and_message: Optional[bool] = None,
    android_apply_background_color_in_text_editor: Optional[bool] = None,
    android_image_scaling: Optional[str] = None,
    android_banner_image_url: Optional[str] = None,
    android_collapsed_push_notification: Optional[str] = None,
    # iOS params
    ios_title: Optional[str] = None,
    ios_message: Optional[str] = None,
    ios_default_click_action: Optional[str] = None,
    ios_default_click_action_value: Optional[str] = None,
    ios_push_content_override: Optional[dict] = None,
    ios_subtitle: Optional[str] = None,
    ios_allow_bg_refresh: Optional[bool] = None,
    ios_rich_media_type: Optional[str] = None,
    ios_rich_media_value: Optional[str] = None,
    ios_image_url: Optional[str] = None,
    ios_input_gif_url: Optional[str] = None,
    ios_key_value_pairs: Optional[List[dict]] = None,
    ios_background_color_code: Optional[str] = None,
    ios_apply_background_color_in_text_editor: Optional[bool] = None,
    ios_template_type: Optional[str] = None,
    ios_custom_template_id: Optional[str] = None,
    ios_custom_template_version: Optional[int] = None,
    ios_template_backup: Optional[dict] = None,
    ios_carousel_content: Optional[dict] = None,
    ios_buttons: Optional[List[dict]] = None,
    ios_advanced: Optional[dict] = None,
    ios_send_to_all_eligible_device: Optional[bool] = None,
    ios_exclude_provisional: Optional[bool] = None,
    ios_send_to_only_provisional: Optional[bool] = None,
    # Web params
    web_redirect_url: Optional[str] = None,
    web_image_url: Optional[str] = None,
    web_auto_dismiss_notification: Optional[bool] = None,
    web_buttons: Optional[List[dict]] = None,
    web_advanced: Optional[dict] = None,
    web_icon_image_type: Optional[str] = None,
    web_icon_url: Optional[str] = None,
    web_push_content_override: Optional[dict] = None,
) -> tuple:
    """Build push content and platform_specific_details from flat params.

    Returns:
        (campaign_content, platform_specific_details) where:
        - campaign_content = {"content": {"push": {...}}}
        - platform_specific_details = {"android": {...}, "ios": {...}}
    """
    push_content = {}
    platform_specific_details = {}

    if "ANDROID" in platforms_upper:
        if android_push_content_override is not None:
            push_content["android"] = android_push_content_override
        else:
            android_basic = {
                "notification_channel": android_notification_channel or "default",
                "title": push_title,
                "message": push_message,
                "default_click_action": android_default_click_action or "DEEPLINKING",
                "default_click_action_value": android_default_click_action_value or "",
            }
            if android_image_url is not None:
                android_basic["image_url"] = android_image_url
            if android_input_gif_url is not None:
                android_basic["input_gif_url"] = android_input_gif_url
            if android_key_value_pairs:
                android_basic["key_value_pairs"] = android_key_value_pairs
            if android_summary is not None:
                android_basic["summary"] = android_summary
            if android_background_color_code is not None:
                android_basic["background_color_code"] = android_background_color_code
            if android_app_name_color_code is not None:
                android_basic["app_name_color_code"] = android_app_name_color_code
            if android_notification_control_color is not None:
                android_basic["notification_control_color"] = android_notification_control_color
            if android_include_app_name_and_time is not None:
                android_basic["include_app_name_and_time"] = android_include_app_name_and_time
            if android_include_title_and_message is not None:
                android_basic["include_title_and_message"] = android_include_title_and_message
            if android_apply_background_color_in_text_editor is not None:
                android_basic["apply_background_color_in_text_editor"] = android_apply_background_color_in_text_editor
            if android_image_scaling is not None:
                android_basic["image_scaling"] = android_image_scaling
            if android_banner_image_url is not None:
                android_basic["banner_image_url"] = android_banner_image_url
            if android_collapsed_push_notification is not None:
                android_basic["collapsed_push_notification"] = android_collapsed_push_notification
            android_block = {
                "template_type": android_template_type or "BASIC",
                "basic_details": android_basic,
            }
            if android_custom_template_id is not None:
                android_block["custom_template_id"] = android_custom_template_id
            if android_custom_template_version is not None:
                android_block["custom_template_version"] = android_custom_template_version
            if android_timer is not None:
                android_block["timer"] = android_timer
            if android_template_backup is not None:
                android_block["template_backup"] = android_template_backup
            if android_carousel_content is not None:
                android_basic["carousel_content"] = android_carousel_content
            if android_buttons:
                android_block["buttons"] = android_buttons
            if android_advanced:
                android_block["advanced"] = android_advanced
            push_content["android"] = android_block
        platform_specific_details["android"] = {
            "push_amp_plus_enabled": android_push_amp_plus_enabled if android_push_amp_plus_enabled is not None else False
        }

    if "IOS" in platforms_upper:
        if ios_push_content_override is not None:
            push_content["ios"] = ios_push_content_override
        else:
            ios_basic = {
                "title": ios_title or push_title,
                "message": ios_message or push_message,
            }
            if ios_default_click_action is not None:
                ios_basic["default_click_action"] = ios_default_click_action
            if ios_default_click_action_value is not None:
                ios_basic["default_click_action_value"] = ios_default_click_action_value
            if ios_subtitle is not None:
                ios_basic["subtitle"] = ios_subtitle
            if ios_rich_media_type is not None:
                ios_basic["rich_media_type"] = ios_rich_media_type
            if ios_rich_media_value is not None:
                ios_basic["rich_media_value"] = ios_rich_media_value
            if ios_image_url is not None:
                ios_basic["image_url"] = ios_image_url
            if ios_input_gif_url is not None:
                ios_basic["input_gif_url"] = ios_input_gif_url
            if ios_key_value_pairs:
                ios_basic["key_value_pairs"] = ios_key_value_pairs
            if ios_background_color_code is not None:
                ios_basic["background_color_code"] = ios_background_color_code
            if ios_apply_background_color_in_text_editor is not None:
                ios_basic["apply_background_color_in_text_editor"] = ios_apply_background_color_in_text_editor
            ios_block = {
                "template_type": ios_template_type or "BASIC",
                "basic_details": ios_basic,
            }
            if ios_custom_template_id is not None:
                ios_block["custom_template_id"] = ios_custom_template_id
            if ios_custom_template_version is not None:
                ios_block["custom_template_version"] = ios_custom_template_version
            if ios_template_backup is not None:
                ios_block["template_backup"] = ios_template_backup
            if ios_carousel_content is not None:
                ios_basic["carousel_content"] = ios_carousel_content
            if ios_allow_bg_refresh is not None:
                ios_basic["allow_bg_refresh"] = ios_allow_bg_refresh
            if ios_buttons:
                ios_block["buttons"] = ios_buttons
            if ios_advanced:
                ios_block["advanced"] = ios_advanced
            push_content["ios"] = ios_block
        ios_platform = {}
        if ios_exclude_provisional:
            ios_platform["send_to_all_eligible_device"] = False
            ios_platform["exclude_provisional_push_devices"] = True
            ios_platform["send_to_only_provisional_push_enabled_devices"] = False
        elif ios_send_to_only_provisional:
            ios_platform["send_to_all_eligible_device"] = False
            ios_platform["exclude_provisional_push_devices"] = False
            ios_platform["send_to_only_provisional_push_enabled_devices"] = True
        else:
            send_all = ios_send_to_all_eligible_device if ios_send_to_all_eligible_device is not None else True
            ios_platform["send_to_all_eligible_device"] = send_all
            ios_platform["exclude_provisional_push_devices"] = False
            ios_platform["send_to_only_provisional_push_enabled_devices"] = False
        platform_specific_details["ios"] = ios_platform

    if "WEB" in platforms_upper:
        if web_push_content_override is not None:
            push_content["web"] = web_push_content_override
        else:
            web_basic = {
                "title": push_title,
                "message": push_message,
                "redirect_url": web_redirect_url or "",
            }
            if web_image_url is not None:
                web_basic["image_url"] = web_image_url
            if web_auto_dismiss_notification is not None:
                web_basic["auto_dismiss_notification"] = web_auto_dismiss_notification
            web_block = {
                "template_type": "BASIC",
                "basic_details": web_basic,
            }
            if web_buttons:
                web_block["buttons"] = web_buttons
            web_adv = dict(web_advanced) if web_advanced else {}
            if web_icon_image_type is not None:
                web_adv["icon_image_type"] = web_icon_image_type
            if web_icon_url is not None:
                web_adv["icon_url"] = web_icon_url
            if web_adv:
                web_block["advanced"] = web_adv
            push_content["web"] = web_block

    campaign_content = {"content": {"push": push_content}}
    return campaign_content, platform_specific_details


# ---------------------------------------------------------------------------
# Basic details builders
# ---------------------------------------------------------------------------

def build_email_basic_details(
    campaign_name: str,
    content_type: Optional[str] = None,
    subscription_category: Optional[str] = None,
    tags: Optional[List[str]] = None,
    team: Optional[str] = None,
    business_event: Optional[str] = None,
) -> dict:
    """Build basic_details for an EMAIL campaign."""
    content_type_value = content_type or "PROMOTIONAL"
    basic = {
        "name": campaign_name,
        "content_type": content_type_value,
        "user_attribute_identifier": "MOE_EMAIL_ID",
    }
    if content_type_value == "PROMOTIONAL" and subscription_category is not None:
        basic["subscription_category"] = subscription_category
    if tags is not None:
        basic["tags"] = tags
    if team is not None:
        basic["team"] = team
    if business_event is not None:
        basic["business_event"] = business_event
    return basic


def build_push_basic_details(
    campaign_name: str,
    platforms_upper: List[str],
    platform_specific_details: dict,
    tags: Optional[List[str]] = None,
    team: Optional[str] = None,
    business_event: Optional[str] = None,
    send_to_triggered_platform_only: Optional[bool] = None,
    broadcast_live_activity_id: Optional[str] = None,
    geofences: Optional[dict] = None,
) -> dict:
    """Build basic_details for a PUSH campaign."""
    basic = {
        "name": campaign_name,
        "platforms": platforms_upper,
        "platform_specific_details": platform_specific_details,
    }
    if tags is not None:
        basic["tags"] = tags
    if team is not None:
        basic["team"] = team
    if business_event is not None:
        basic["business_event"] = business_event
    if send_to_triggered_platform_only is not None:
        basic["send_to_triggered_platform_only"] = send_to_triggered_platform_only
    if broadcast_live_activity_id is not None:
        basic["broadcast_live_activity_id"] = broadcast_live_activity_id
    if geofences is not None:
        basic["geofences"] = geofences
    return basic


# ---------------------------------------------------------------------------
# Scheduling builder
# ---------------------------------------------------------------------------

_VALID_SCHEDULING_DELIVERY_TYPES = {
    "ASAP", "AT_FIXED_TIME", "SEND_IN_BTS", "SEND_IN_USER_TIMEZONE",
}


def build_scheduling_details(
    scheduling_delivery_type: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    periodic_details: Optional[dict] = None,
    bts_details: Optional[dict] = None,
    user_timezone_details: Optional[dict] = None,
    include_expiry: bool = False,
) -> tuple:
    """Build scheduling_details from flat params.

    include_expiry: emit end_time as expiry_time. False on create (expiry is not
        accepted there — MoEngage manages it). True on update, where the API
        DEMANDS expiry_time whenever scheduling_details carries start_time
        (400 "expiry_time value is required but value is passed empty").

    Returns:
        (sched_dict, error_string_or_None)
    """
    sched = {}
    if scheduling_delivery_type is not None:
        dt_upper = scheduling_delivery_type.strip().upper()
        if dt_upper not in _VALID_SCHEDULING_DELIVERY_TYPES:
            return {}, f"Invalid scheduling delivery_type: '{scheduling_delivery_type}'. Valid: {', '.join(sorted(_VALID_SCHEDULING_DELIVERY_TYPES))}"
        sched["delivery_type"] = dt_upper
    if start_time is not None:
        sched["start_time"] = start_time
    if include_expiry and end_time is not None:
        sched["expiry_time"] = end_time
    if periodic_details is not None:
        sched["periodic_details"] = periodic_details
    if bts_details is not None:
        sched["bts_details"] = bts_details
    if user_timezone_details is not None:
        sched["user_timezone_details"] = user_timezone_details
    return sched, None


# ---------------------------------------------------------------------------
# Push content sanitizer (create-path rich_media landmine)
# ---------------------------------------------------------------------------

def sanitize_push_content_rich_media(content) -> tuple:
    """Strip valueless rich_media_type from push content blocks.

    MoEngage's CREATE endpoint rejects a basic_details carrying rich_media_type
    without rich_media_value (400 "rich_media_value is mandatory when
    rich_media_type is passed in locale: <name>", verified live 2026-08-10) —
    yet the server itself re-adds rich_media_type="Image" to the stored
    campaign afterwards, which is the same landmine the update merge path
    defuses (_merge.py). Callers copying content from a live campaign readback
    therefore always trip this; stripping is safe because the field carried no
    value to lose.

    Handles both content shapes: plain ({"push": {platform: {...}}}) and
    locale-keyed ({"<Locale>": {"push": {platform: {...}}}}).

    Returns (sanitized_content, warnings). Input is not mutated; non-dict
    shapes pass through unchanged.
    """
    if not isinstance(content, dict):
        return content, []

    import copy as _copy
    sanitized = _copy.deepcopy(content)
    warnings = []

    def _strip_in_push_block(push_block, label):
        if not isinstance(push_block, dict):
            return
        for platform, pblock in push_block.items():
            if not isinstance(pblock, dict):
                continue
            bd = pblock.get("basic_details")
            if isinstance(bd, dict) and "rich_media_type" in bd and not bd.get("rich_media_value"):
                bd.pop("rich_media_type", None)
                warnings.append(
                    f"Stripped valueless rich_media_type from {label}.{platform} — "
                    "MoEngage rejects it on create without rich_media_value "
                    "(the server re-adds its own default after creation)."
                )

    # A full campaign_content dict wraps the locale/platform map under "content"
    # (alongside "locales" / "variation_details") — descend into it; a bare
    # content map is handled as-is.
    target = sanitized
    if isinstance(sanitized.get("content"), dict):
        target = sanitized["content"]

    if isinstance(target.get("push"), dict):
        _strip_in_push_block(target["push"], "push")
    else:
        for locale_key, locale_block in target.items():
            if isinstance(locale_block, dict) and isinstance(locale_block.get("push"), dict):
                _strip_in_push_block(locale_block["push"], locale_key)

    return sanitized, warnings


# ---------------------------------------------------------------------------
# Connector builder
# ---------------------------------------------------------------------------

def build_connector(
    connector_type: Optional[str] = None,
    connector_name: Optional[str] = None,
) -> dict:
    """Build connector sub-object."""
    return {
        "connector_type": connector_type or "AMAZON_SES",
        "connector_name": connector_name or "default",
    }


# ---------------------------------------------------------------------------
# Segmentation builder
# ---------------------------------------------------------------------------

def _resolve_segment_name(segment_id: str) -> tuple:
    """Resolve a custom segment's name from its id via the Segments Data API.

    The campaign segmentation validator needs BOTH id and name in a
    custom_segments filter; the name is not derivable from the id offline.

    Returns (name_or_None, error_string_or_None).
    """
    _override_hint = (
        "Pass a full segmentation_details override with both 'id' and 'name' in "
        "the custom_segments filter instead."
    )
    try:
        from moengage_mcp.segments.segment_api import SegmentAPI

        result = SegmentAPI().get(segment_id)
    except Exception as e:
        # Missing MOENGAGE_DATA_API_KEY, bad workspace, network, etc.
        return None, (
            f"Cannot resolve name for segment '{segment_id}' ({e}). {_override_hint}"
        )
    if not result.get("success"):
        return None, (
            f"Cannot resolve name for segment '{segment_id}': "
            f"{result.get('error', 'not found')}. {_override_hint}"
        )
    body = result.get("response") or {}
    data = body.get("data") if isinstance(body.get("data"), dict) else body
    name = data.get("name") if isinstance(data, dict) else None
    if not name:
        return None, (
            f"Segment '{segment_id}' resolved but carries no name. {_override_hint}"
        )
    return name, None


def build_segmentation(
    is_all_user_campaign: Optional[bool] = None,
    custom_segment_id: Optional[str] = None,
) -> tuple:
    """Build segmentation_details from shortcuts.

    The custom_segments filter needs BOTH id and name — the campaign validator
    400s ("Segmentation validator is failing") on an id-only filter — so the name
    is resolved live via the Segments Data API.

    Returns:
        (seg_dict_or_None, error_string_or_None)
    """
    if custom_segment_id is not None:
        name, err = _resolve_segment_name(custom_segment_id)
        if err:
            return None, err
        return {
            "is_all_user_campaign": False,
            "included_filters": {
                "filter_operator": "and",
                "filters": [{
                    "filter_type": "custom_segments",
                    "id": custom_segment_id,
                    "name": name,
                }],
            },
            "excluded_filters": {},
        }, None
    return {"is_all_user_campaign": is_all_user_campaign if is_all_user_campaign is not None else True}, None


# ---------------------------------------------------------------------------
# UTM builder
# ---------------------------------------------------------------------------

def build_utm(
    utm_source: Optional[str] = None,
    utm_medium: Optional[str] = None,
    utm_campaign: Optional[str] = None,
    utm_term: Optional[str] = None,
    utm_content: Optional[str] = None,
    utm_custom: Optional[str] = None,
) -> tuple:
    """Build utm_params from flat params.

    Returns:
        (utm_dict_or_None, error_string_or_None)
    """
    utm = {}
    if utm_source is not None:
        utm["utm_source"] = utm_source
    if utm_medium is not None:
        utm["utm_medium"] = utm_medium
    if utm_campaign is not None:
        utm["utm_campaign"] = utm_campaign
    if utm_term is not None:
        utm["utm_term"] = utm_term
    if utm_content is not None:
        utm["utm_content"] = utm_content
    if utm_custom is not None:
        utm["utm_custom"] = utm_custom
    if not utm:
        return None, None
    if "utm_source" not in utm or "utm_medium" not in utm:
        return None, "Both utm_source and utm_medium are required when using UTM parameters"
    return utm, None


# ---------------------------------------------------------------------------
# Helpers for checking if any flat param in a group is set
# ---------------------------------------------------------------------------

# All push flat param names (for detecting "any push content param set")
PUSH_CONTENT_PARAMS = {
    "push_title", "push_message", "platforms",
    "android_notification_channel", "android_default_click_action",
    "android_default_click_action_value", "android_image_url",
    "android_input_gif_url", "android_key_value_pairs", "android_buttons",
    "android_advanced", "android_push_content_override", "android_summary",
    "android_push_amp_plus_enabled", "android_template_type",
    "android_custom_template_id", "android_custom_template_version",
    "android_timer", "android_template_backup", "android_carousel_content",
    "android_background_color_code", "android_app_name_color_code",
    "android_notification_control_color", "android_include_app_name_and_time",
    "android_include_title_and_message",
    "android_apply_background_color_in_text_editor", "android_image_scaling",
    "android_banner_image_url", "android_collapsed_push_notification",
    "ios_title", "ios_message", "ios_default_click_action",
    "ios_default_click_action_value", "ios_push_content_override",
    "ios_subtitle", "ios_allow_bg_refresh", "ios_rich_media_type",
    "ios_rich_media_value", "ios_image_url", "ios_input_gif_url",
    "ios_key_value_pairs", "ios_background_color_code",
    "ios_apply_background_color_in_text_editor", "ios_template_type",
    "ios_custom_template_id", "ios_custom_template_version",
    "ios_template_backup", "ios_carousel_content", "ios_buttons",
    "ios_advanced", "ios_send_to_all_eligible_device",
    "ios_exclude_provisional", "ios_send_to_only_provisional",
    "web_redirect_url", "web_image_url", "web_auto_dismiss_notification",
    "web_buttons", "web_advanced", "web_icon_image_type", "web_icon_url",
    "web_push_content_override",
}

EMAIL_CONTENT_PARAMS = {
    "subject", "sender_name", "from_address", "reply_to_address",
    "html_content", "template_id", "preview_text", "cc_ids", "bcc_ids",
    "custom_template_version", "attachments",
}

BASIC_DETAILS_PARAMS = {
    "campaign_name", "content_type", "subscription_category", "tags", "team",
    "business_event", "send_to_triggered_platform_only",
    "broadcast_live_activity_id", "geofences",
}

SCHEDULING_PARAMS = {
    "scheduling_delivery_type", "start_time", "end_time",
    "periodic_details", "bts_details", "user_timezone_details",
}

UTM_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term",
    "utm_content", "utm_custom",
}

SEGMENTATION_PARAMS = {"is_all_user_campaign", "custom_segment_id"}

CONNECTOR_PARAMS = {"connector_type", "connector_name"}

# Rejected by the create API for trigger_delay_type "ASAP" (400 "not valid for
# ASAP triggered campaigns") — yet readbacks of live ASAP campaigns include all
# four, because the server adds them. Copying an exemplar therefore fails.
_ASAP_REJECTED_TRIGGER_FIELDS = (
    "trigger_delay_value",
    "trigger_relation",
    "trigger_attr",
    "trigger_delay_granularity",
)


def _iter_filter_nodes(node):
    """Yield every dict node in a MoEngage filter tree.

    Trees (segmentation/trigger included_filters, secondary_included_filters)
    nest groups arbitrarily deep: group nodes carry a "filters" list, leaves
    carry the actual condition. Tolerates malformed shapes (lists at any
    level, non-list "filters" values) without raising.
    """
    if isinstance(node, dict):
        yield node
        children = node.get("filters")
        if isinstance(children, list):
            for child in children:
                yield from _iter_filter_nodes(child)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_filter_nodes(item)


def _filter_leaves(block):
    """Yield leaf filter dicts — nodes with no "filters" key at all.

    Group nodes carry "filters" (a malformed non-list value still marks the
    node as a broken group, not a condition); real conditions never do.
    """
    for node in _iter_filter_nodes(block):
        if "filters" not in node:
            yield node


def sanitize_trigger_condition(trigger_condition: dict) -> tuple:
    """Validate and normalize trigger_condition.

    Returns (dict, error | None, warnings: list[str]).

    Guards learned live (2026-07-26):
    - secondary_included_filters carrying an "executed": false filter at ANY
      nesting depth is REFUSED: MoEngage has no cancel-on-action condition —
      the block is an AND-gate of required follow-up actions and the executed
      flag is inert, so the campaign would target the exact complement of the
      intent.
    - A secondary_included_filters block with no leaf filters 400s ("Secondary
      Trigger Condition validator is failing") — the server writes the empty
      block itself; stripped.
    - ASAP triggers reject the delay-shaped fields present in readbacks — stripped.
    - An empty intelligent_delay_optimization alongside a non-INTELLIGENT_DELAY
      trigger flips the validator into demanding INTELLIGENT_DELAY-only fields —
      stripped (shared by create and update).
    """
    tc = dict(trigger_condition)
    warnings = []
    sec = tc.get("secondary_included_filters")
    if sec is not None:
        leaves = list(_filter_leaves(sec))
        if any(leaf.get("executed") is False for leaf in leaves):
            return tc, (
                "Refused: secondary_included_filters contains an 'executed': "
                "false filter. MoEngage has NO cancel-on-action condition — "
                "secondary trigger events are REQUIRED follow-up actions (an "
                "AND-gate: the user must ALSO do them within the delay to be "
                "eligible) and the 'executed' flag is inert, so this campaign "
                "would send to exactly the users who DID perform the action. "
                "To express 'send only if the user has NOT done X by then', emit "
                "a backend scheduler event for users still in the target state "
                "and trigger on it with no secondary block, or use a MoEngage "
                "Flow (dashboard-only, no API — a Flow's wait-and-branch steps "
                "are the only MoEngage surface with true exit conditions)."
            ), warnings
        if not leaves:
            tc.pop("secondary_included_filters", None)
    if tc.get("trigger_delay_type") == "ASAP":
        stripped = [k for k in _ASAP_REJECTED_TRIGGER_FIELDS if tc.pop(k, None) is not None]
        if stripped:
            warnings.append(
                "ASAP trigger: stripped fields the create API rejects for ASAP "
                f"({', '.join(stripped)}; readbacks show them because the server "
                "adds them). If you wanted a delayed send, use trigger_delay_type "
                "DELAY instead — this campaign will fire immediately on trigger."
            )
    if (
        "intelligent_delay_optimization" in tc
        and not tc.get("intelligent_delay_optimization")
        and tc.get("trigger_delay_type") != "INTELLIGENT_DELAY"
    ):
        tc = {k: v for k, v in tc.items() if k != "intelligent_delay_optimization"}
        warnings.append(
            "Stripped empty intelligent_delay_optimization: alongside a "
            "non-INTELLIGENT_DELAY trigger it flips the validator into demanding "
            "the INTELLIGENT_DELAY-only min/max fields."
        )
    return tc, None, warnings


def any_param_set(params: dict, param_names: set) -> bool:
    """Return True if any param in param_names has a non-None value in params."""
    return any(params.get(k) is not None for k in param_names)


def build_error_response(result: dict) -> dict:
    """Build standardized error response forwarding all base-client fields."""
    resp = {
        "success": False,
        "error": result.get("error", "Unknown error"),
        "status_code": result.get("status_code"),
        "api_response": result.get("api_response", ""),
    }
    if result.get("error_details"):
        resp["error_details"] = result["error_details"]
    if result.get("request_id"):
        resp["request_id"] = result["request_id"]
    if result.get("rate_limited"):
        resp["rate_limited"] = True
        if result.get("retry_after"):
            resp["retry_after"] = result["retry_after"]
    return resp
