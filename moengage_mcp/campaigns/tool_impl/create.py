"""create_campaign implementation — flat scalar params with dict overrides."""

import copy
import time
import uuid
from typing import Optional, List

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._builders import (
    build_email_content, build_push_content,
    build_email_basic_details, build_push_basic_details,
    build_scheduling_details, build_connector, build_segmentation, build_utm,
    build_error_response, sanitize_trigger_condition,
    any_param_set, EMAIL_CONTENT_PARAMS, PUSH_CONTENT_PARAMS,
    BASIC_DETAILS_PARAMS, SCHEDULING_PARAMS, UTM_PARAMS,
    SEGMENTATION_PARAMS, CONNECTOR_PARAMS,
)


# Delivery types supported by MoEngage (per API docs)
_VALID_DELIVERY_TYPES = {
    "ONE_TIME", "PERIODIC", "EVENT_TRIGGERED",
    "BUSINESS_EVENT_TRIGGERED", "DEVICE_TRIGGERED",
    "LOCATION_TRIGGERED", "BROADCAST_LIVE_ACTIVITY",
}

# Push-only delivery types (cannot be used with EMAIL)
_PUSH_ONLY_DELIVERY_TYPES = {
    "DEVICE_TRIGGERED", "LOCATION_TRIGGERED", "BROADCAST_LIVE_ACTIVITY",
}

_VALID_CHANNELS = {"PUSH", "EMAIL"}

# Delivery types where MoEngage's validator REQUIRES delivery_controls and (for PUSH)
# advanced blocks — verified live: omitting either 400s with "value is required".
_TRIGGERED_DELIVERY_TYPES = {
    "EVENT_TRIGGERED", "BUSINESS_EVENT_TRIGGERED", "DEVICE_TRIGGERED", "LOCATION_TRIGGERED",
}

# Delivery types MoEngage allows to PAUSE (see change_status.py). ONE_TIME has no
# resumable hold (STOP is terminal), and business-event/broadcast support neither —
# create_paused is refused up-front for those rather than silently leaving an armed
# campaign behind a false paused=True.
_PAUSABLE_DELIVERY_TYPES = {
    "PERIODIC", "EVENT_TRIGGERED", "DEVICE_TRIGGERED", "LOCATION_TRIGGERED",
}

# Delivery types where a pre-start PAUSE is a no-op: the API returns success but
# the campaign stays Scheduled and arms at start_time anyway (verified live —
# PERIODIC pauses correctly, these do not). We still issue the pause, but warn.
_PRE_START_PAUSE_NOOP_TYPES = {
    "EVENT_TRIGGERED", "DEVICE_TRIGGERED", "LOCATION_TRIGGERED",
}

# Neutral defaults mirroring live workspace campaigns. Only injected when the
# caller omitted the block AND the delivery type requires it.
_DEFAULT_DELIVERY_CONTROLS = {
    "expiry_time_of_sync_data_in_hour": 0,
    "send_message_in_offline_mode": False,
    "bypass_dnd": False,
    "ignore_frequency_capping": False,
    "count_for_frequency_capping": False,
    "minimum_delay_between_two_notification_in_hour": 0,
}

_DEFAULT_PUSH_ADVANCED = {
    "expiration_settings": {
        "expire_notification_after_value": 72,
        "expire_notification_after_type": "HOUR",
        "remove_from_inbox_after_value": 30,
        "remove_from_inbox_after_type": "DAY",
    },
    "platform_level_priority": {
        "android_specific_priority": {"send_with_priority": False},
        "ios_specific_priority": {
            "apns_priority": 10,
            "interruption_level": "ACTIVE",
            "relevance_score": 0.5,
        },
    },
    "send_to_last_active_device": False,
}


def create_campaign(
    channel: str,
    campaign_delivery_type: str,
    created_by: str,
    # --- Required scalars ---
    campaign_name: str = "",
    # --- Email content flat params ---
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
    # --- Push content flat params ---
    platforms: Optional[List[str]] = None,
    push_title: Optional[str] = None,
    push_message: Optional[str] = None,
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
    ios_title: Optional[str] = None,
    ios_message: Optional[str] = None,
    ios_default_click_action: Optional[str] = None,
    ios_default_click_action_value: Optional[str] = None,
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
    ios_send_to_all_eligible_device: Optional[bool] = None,
    ios_exclude_provisional: Optional[bool] = None,
    ios_send_to_only_provisional: Optional[bool] = None,
    ios_buttons: Optional[List[dict]] = None,
    ios_advanced: Optional[dict] = None,
    ios_push_content_override: Optional[dict] = None,
    web_redirect_url: Optional[str] = None,
    web_image_url: Optional[str] = None,
    web_auto_dismiss_notification: Optional[bool] = None,
    web_buttons: Optional[List[dict]] = None,
    web_advanced: Optional[dict] = None,
    web_icon_image_type: Optional[str] = None,
    web_icon_url: Optional[str] = None,
    web_push_content_override: Optional[dict] = None,
    # --- Basic details flat params ---
    content_type: Optional[str] = None,
    subscription_category: Optional[str] = None,
    tags: Optional[List[str]] = None,
    team: Optional[str] = None,
    business_event: Optional[str] = None,
    send_to_triggered_platform_only: Optional[bool] = None,
    broadcast_live_activity_id: Optional[str] = None,
    geofences: Optional[dict] = None,
    # --- Scheduling flat params ---
    scheduling_delivery_type: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    periodic_details: Optional[dict] = None,
    bts_details: Optional[dict] = None,
    user_timezone_details: Optional[dict] = None,
    # --- Connector flat params ---
    connector_type: Optional[str] = None,
    connector_name: Optional[str] = None,
    # --- Segmentation shortcuts ---
    is_all_user_campaign: Optional[bool] = None,
    custom_segment_id: Optional[str] = None,
    # --- UTM flat params ---
    utm_source: Optional[str] = None,
    utm_medium: Optional[str] = None,
    utm_campaign: Optional[str] = None,
    utm_term: Optional[str] = None,
    utm_content: Optional[str] = None,
    utm_custom: Optional[str] = None,
    # --- Dict overrides (Tier 2) ---
    basic_details: Optional[dict] = None,
    campaign_content: Optional[dict] = None,
    scheduling_details: Optional[dict] = None,
    segmentation_details: Optional[dict] = None,
    connector: Optional[dict] = None,
    trigger_condition: Optional[dict] = None,
    delivery_controls: Optional[dict] = None,
    conversion_goal_details: Optional[dict] = None,
    control_group_details: Optional[dict] = None,
    utm_params: Optional[dict] = None,
    advanced: Optional[dict] = None,
    campaign_audience_limit: Optional[dict] = None,
    locales: Optional[List[str]] = None,
    variation_details: Optional[dict] = None,
    create_paused: bool = False,
) -> dict:
    """Create an Email or Push campaign in MoEngage.

    Accepts flat scalar params (Tier 1) which are auto-assembled into nested
    API structures. Optional dict overrides (Tier 2) replace the auto-built
    sub-objects when provided.
    """
    # --- Local validation ---
    if not created_by or "@" not in created_by:
        return {"success": False, "error": "created_by must be a valid email address"}

    channel_upper = channel.strip().upper()
    if channel_upper not in _VALID_CHANNELS:
        return {"success": False, "error": f"Invalid channel: '{channel}'. Valid: {', '.join(sorted(_VALID_CHANNELS))}"}

    delivery_type_upper = campaign_delivery_type.strip().upper()
    if delivery_type_upper not in _VALID_DELIVERY_TYPES:
        return {"success": False, "error": f"Invalid campaign_delivery_type: '{campaign_delivery_type}'. Valid: {', '.join(sorted(_VALID_DELIVERY_TYPES))}"}

    if channel_upper == "EMAIL" and delivery_type_upper in _PUSH_ONLY_DELIVERY_TYPES:
        return {"success": False, "error": f"Delivery type '{delivery_type_upper}' is only valid for PUSH campaigns"}

    if not campaign_name:
        return {"success": False, "error": "campaign_name is required"}

    # Collect all local vars for param-set detection
    _locals = locals()

    # --- Build campaign_content ---
    if campaign_content is not None:
        _content = campaign_content
    elif channel_upper == "EMAIL":
        if not from_address and not template_id:
            return {"success": False, "error": "EMAIL requires from_address + (html_content or template_id), or campaign_content dict override"}
        if not html_content and not template_id:
            return {"success": False, "error": "EMAIL requires html_content or template_id, or campaign_content dict override"}
        _content = build_email_content(
            campaign_name=campaign_name, subject=subject, sender_name=sender_name,
            from_address=from_address, reply_to_address=reply_to_address,
            html_content=html_content, template_id=template_id,
            preview_text=preview_text, cc_ids=cc_ids, bcc_ids=bcc_ids,
            custom_template_version=custom_template_version, attachments=attachments,
        )
    elif channel_upper == "PUSH":
        if not platforms:
            return {"success": False, "error": "PUSH requires platforms list, or campaign_content dict override"}
        if not push_title or not push_message:
            return {"success": False, "error": "PUSH requires push_title and push_message, or campaign_content dict override"}
        platforms_upper = [p.strip().upper() for p in platforms]
        push_result = build_push_content(
            platforms_upper=platforms_upper, push_title=push_title, push_message=push_message,
            android_notification_channel=android_notification_channel,
            android_default_click_action=android_default_click_action,
            android_default_click_action_value=android_default_click_action_value,
            android_image_url=android_image_url, android_input_gif_url=android_input_gif_url,
            android_key_value_pairs=android_key_value_pairs, android_buttons=android_buttons,
            android_advanced=android_advanced,
            android_push_content_override=android_push_content_override,
            android_summary=android_summary,
            android_push_amp_plus_enabled=android_push_amp_plus_enabled,
            android_template_type=android_template_type,
            android_custom_template_id=android_custom_template_id,
            android_custom_template_version=android_custom_template_version,
            android_timer=android_timer, android_template_backup=android_template_backup,
            android_carousel_content=android_carousel_content,
            android_background_color_code=android_background_color_code,
            android_app_name_color_code=android_app_name_color_code,
            android_notification_control_color=android_notification_control_color,
            android_include_app_name_and_time=android_include_app_name_and_time,
            android_include_title_and_message=android_include_title_and_message,
            android_apply_background_color_in_text_editor=android_apply_background_color_in_text_editor,
            android_image_scaling=android_image_scaling,
            android_banner_image_url=android_banner_image_url,
            android_collapsed_push_notification=android_collapsed_push_notification,
            ios_title=ios_title, ios_message=ios_message,
            ios_default_click_action=ios_default_click_action,
            ios_default_click_action_value=ios_default_click_action_value,
            ios_push_content_override=ios_push_content_override,
            ios_subtitle=ios_subtitle, ios_allow_bg_refresh=ios_allow_bg_refresh,
            ios_rich_media_type=ios_rich_media_type, ios_rich_media_value=ios_rich_media_value,
            ios_image_url=ios_image_url, ios_input_gif_url=ios_input_gif_url,
            ios_key_value_pairs=ios_key_value_pairs,
            ios_background_color_code=ios_background_color_code,
            ios_apply_background_color_in_text_editor=ios_apply_background_color_in_text_editor,
            ios_template_type=ios_template_type,
            ios_custom_template_id=ios_custom_template_id,
            ios_custom_template_version=ios_custom_template_version,
            ios_template_backup=ios_template_backup,
            ios_carousel_content=ios_carousel_content, ios_buttons=ios_buttons,
            ios_advanced=ios_advanced,
            ios_send_to_all_eligible_device=ios_send_to_all_eligible_device,
            ios_exclude_provisional=ios_exclude_provisional,
            ios_send_to_only_provisional=ios_send_to_only_provisional,
            web_redirect_url=web_redirect_url, web_image_url=web_image_url,
            web_auto_dismiss_notification=web_auto_dismiss_notification,
            web_buttons=web_buttons, web_advanced=web_advanced,
            web_icon_image_type=web_icon_image_type, web_icon_url=web_icon_url,
            web_push_content_override=web_push_content_override,
        )
        _content, _platform_specific_details = push_result
    else:
        _content = {}

    # --- Build basic_details ---
    if basic_details is not None:
        _basic = dict(basic_details)
        # Merge flat scalars into dict override
        if campaign_name:
            _basic.setdefault("name", campaign_name)
        if tags is not None:
            _basic.setdefault("tags", tags)
        if team is not None:
            _basic.setdefault("team", team)
        if business_event is not None:
            _basic.setdefault("business_event", business_event)
    elif channel_upper == "EMAIL":
        _basic = build_email_basic_details(
            campaign_name=campaign_name, content_type=content_type,
            subscription_category=subscription_category, tags=tags,
            team=team, business_event=business_event,
        )
    elif channel_upper == "PUSH" and campaign_content is None:
        # platforms_upper was set above when building push content
        _basic = build_push_basic_details(
            campaign_name=campaign_name, platforms_upper=platforms_upper,
            platform_specific_details=_platform_specific_details,
            tags=tags, team=team, business_event=business_event,
            send_to_triggered_platform_only=send_to_triggered_platform_only,
            broadcast_live_activity_id=broadcast_live_activity_id,
            geofences=geofences,
        )
    elif channel_upper == "PUSH" and campaign_content is not None:
        # campaign_content override provided — still need basic_details with name + platforms
        _platforms_upper = [p.strip().upper() for p in platforms] if platforms else []
        _basic = {"name": campaign_name}
        if _platforms_upper:
            _basic["platforms"] = _platforms_upper
        if tags is not None:
            _basic["tags"] = tags
        if team is not None:
            _basic["team"] = team
        if business_event is not None:
            _basic["business_event"] = business_event
        if send_to_triggered_platform_only is not None:
            _basic["send_to_triggered_platform_only"] = send_to_triggered_platform_only
        if broadcast_live_activity_id is not None:
            _basic["broadcast_live_activity_id"] = broadcast_live_activity_id
        if geofences is not None:
            _basic["geofences"] = geofences
    else:
        _basic = {"name": campaign_name}

    # --- Validate conditional required fields based on delivery type ---
    if create_paused and delivery_type_upper not in _PAUSABLE_DELIVERY_TYPES:
        return {
            "success": False,
            "error": (
                f"create_paused is not supported for {delivery_type_upper} campaigns — "
                "MoEngage only allows PAUSE on PERIODIC/EVENT_TRIGGERED/DEVICE_TRIGGERED/"
                "LOCATION_TRIGGERED (ONE_TIME's STOP is terminal, not a hold). "
                "Create with a future start_time instead."
            ),
        }
    if delivery_type_upper == "BUSINESS_EVENT_TRIGGERED" and not business_event:
        return {"success": False, "error": "business_event is required for BUSINESS_EVENT_TRIGGERED campaigns"}
    if delivery_type_upper == "BROADCAST_LIVE_ACTIVITY" and not broadcast_live_activity_id:
        return {"success": False, "error": "broadcast_live_activity_id is required for BROADCAST_LIVE_ACTIVITY campaigns"}
    if delivery_type_upper == "LOCATION_TRIGGERED" and not geofences:
        return {"success": False, "error": "geofences is required for LOCATION_TRIGGERED campaigns"}

    # --- Validate subscription_category for PROMOTIONAL emails ---
    if channel_upper == "EMAIL" and basic_details is None:
        _content_type = (content_type or "PROMOTIONAL").upper()
        if _content_type == "PROMOTIONAL" and not subscription_category:
            return {"success": False, "error": "subscription_category is required for PROMOTIONAL email campaigns"}

    # --- Validate web redirect_url for PUSH with WEB platform ---
    if channel_upper == "PUSH" and campaign_content is None and platforms:
        _platforms_check = [p.strip().upper() for p in platforms]
        if "WEB" in _platforms_check and not web_redirect_url and not web_push_content_override:
            return {"success": False, "error": "web_redirect_url is required when targeting WEB platform"}

    # --- Build scheduling_details ---
    if scheduling_details is not None:
        _sched = dict(scheduling_details)
        if scheduling_delivery_type is not None:
            _sched.setdefault("delivery_type", scheduling_delivery_type)
        if start_time is not None:
            _sched.setdefault("start_time", start_time)
        if end_time is not None:
            _sched.setdefault("expiry_time", end_time)
    else:
        _sched, _sched_err = build_scheduling_details(
            scheduling_delivery_type=scheduling_delivery_type,
            start_time=start_time, end_time=end_time,
            periodic_details=periodic_details, bts_details=bts_details,
            user_timezone_details=user_timezone_details,
        )
        if _sched_err:
            return {"success": False, "error": _sched_err}

    # --- Build segmentation ---
    if segmentation_details is not None:
        _seg = segmentation_details
    elif any_param_set(_locals, SEGMENTATION_PARAMS):
        _seg, _seg_err = build_segmentation(
            is_all_user_campaign=is_all_user_campaign,
            custom_segment_id=custom_segment_id,
        )
        if _seg_err:
            return {"success": False, "error": _seg_err}
    else:
        _seg = {"is_all_user_campaign": True}

    # --- Build connector ---
    if connector is not None:
        _connector = connector
    elif channel_upper == "EMAIL":
        _connector = build_connector(connector_type=connector_type, connector_name=connector_name)
    else:
        _connector = None

    # --- Build UTM ---
    if utm_params is not None:
        _utm = utm_params
    else:
        _utm, _utm_err = build_utm(
            utm_source=utm_source, utm_medium=utm_medium,
            utm_campaign=utm_campaign, utm_term=utm_term,
            utm_content=utm_content, utm_custom=utm_custom,
        )
        if _utm_err:
            return {"success": False, "error": _utm_err}

    # --- Build payload ---
    payload = {
        "request_id": str(uuid.uuid4()),
        "channel": channel_upper,
        "campaign_delivery_type": delivery_type_upper,
        "created_by": created_by,
        "basic_details": _basic,
        "campaign_content": _content,
        "scheduling_details": _sched,
    }

    if _seg is not None:
        payload["segmentation_details"] = _seg
    if _connector is not None:
        payload["connector"] = _connector
    if trigger_condition is not None:
        trigger_condition, _trig_err = sanitize_trigger_condition(trigger_condition)
        if _trig_err:
            return {"success": False, "error": _trig_err}
        # An empty intelligent_delay_optimization alongside a plain DELAY trigger flips
        # MoEngage's validator into demanding the INTELLIGENT_DELAY-only min/max fields
        # (verified live). Strip it unless the trigger actually uses INTELLIGENT_DELAY.
        if (
            not trigger_condition.get("intelligent_delay_optimization")
            and trigger_condition.get("trigger_delay_type") != "INTELLIGENT_DELAY"
            and "intelligent_delay_optimization" in trigger_condition
        ):
            trigger_condition = {
                k: v for k, v in trigger_condition.items()
                if k != "intelligent_delay_optimization"
            }
        payload["trigger_condition"] = trigger_condition
    if delivery_controls is not None:
        payload["delivery_controls"] = delivery_controls
    elif delivery_type_upper in _TRIGGERED_DELIVERY_TYPES:
        payload["delivery_controls"] = dict(_DEFAULT_DELIVERY_CONTROLS)
    if conversion_goal_details is not None:
        payload["conversion_goal_details"] = conversion_goal_details
    if control_group_details is not None:
        payload["control_group_details"] = control_group_details
    if _utm is not None:
        payload["utm_params"] = _utm
    if advanced is not None and channel_upper == "PUSH":
        payload["advanced"] = advanced
    elif channel_upper == "PUSH" and delivery_type_upper in _TRIGGERED_DELIVERY_TYPES:
        payload["advanced"] = copy.deepcopy(_DEFAULT_PUSH_ADVANCED)
    if campaign_audience_limit is not None and channel_upper == "EMAIL":
        payload["campaign_audience_limit"] = campaign_audience_limit
    if locales is not None:
        payload["campaign_content"]["locales"] = locales
    if variation_details is not None:
        payload["campaign_content"]["variation_details"] = variation_details

    # --- API call ---
    result = _api.create(payload)
    if not result["success"]:
        error_resp = build_error_response(result)
        if "Wrong tag names" in str(error_resp.get("error", "")):
            error_resp["hint"] = (
                "Tags are a closed catalog with no enumeration API — reuse tags from "
                "existing campaigns (search_campaigns) instead of inventing new ones."
            )
        return error_resp

    # --- Success response ---
    campaign_id = _extract_campaign_id(result)
    response: dict = {"success": True, "campaign_id": campaign_id}
    if campaign_id:
        response["dashboard_url"] = f"{_api.dashboard_base_url}/campaigns/{campaign_id}"
    else:
        response["warning"] = (
            "Campaign created but the API response carried no recognizable campaign id — "
            "recover it via search_campaigns filtered by this campaign_name."
        )

    if create_paused:
        if campaign_id:
            from moengage_mcp.campaigns.tool_impl.change_status import change_campaign_status

            pause_result = change_campaign_status("PAUSE", [campaign_id])
            if not pause_result.get("success"):
                # One retry after a short beat — a just-created id can lag into the
                # status service. A campaign left armed is the failure that matters.
                time.sleep(2)
                pause_result = change_campaign_status("PAUSE", [campaign_id])
            response["paused"] = bool(pause_result.get("success"))
            if not pause_result.get("success"):
                response["pause_error"] = pause_result.get("error", "unknown")
                response["warning"] = (
                    "PAUSE failed — the campaign is SCHEDULED and WILL ARM at start_time. "
                    "Pause it in the dashboard or via change_campaign_status."
                )
            elif delivery_type_upper in _PRE_START_PAUSE_NOOP_TYPES:
                # PAUSE reported success but does not take hold before start_time
                # for these triggered types (verified live).
                response["pause_warning"] = (
                    "PAUSE does not take effect before start_time for "
                    f"{delivery_type_upper} campaigns — the campaign stays Scheduled "
                    "and will activate at start_time regardless. To hold it, keep or "
                    "move start_time into the future via update_campaign."
                )
        else:
            response["paused"] = False
            response["pause_error"] = "no campaign id in create response — pause skipped"

    return response


def _extract_campaign_id(result: dict) -> str:
    """Pull the campaign id out of MoEngage's create response.

    The body shape is not stable across the API surface — probe the known layouts
    ({campaign_id}, {data: {campaign_id|id|_id}}, {campaign: {...}}) before giving up.
    """
    body = result.get("response") or {}
    candidates = [body]
    for key in ("data", "campaign", "campaign_details"):
        nested = body.get(key)
        if isinstance(nested, dict):
            candidates.append(nested)
    for candidate in candidates:
        for key in ("campaign_id", "id", "_id"):
            value = candidate.get(key)
            if isinstance(value, str) and value:
                return value
    return ""
