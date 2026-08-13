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
    sanitize_push_content_rich_media,
    any_param_set, EMAIL_CONTENT_PARAMS, PUSH_CONTENT_PARAMS,
    BASIC_DETAILS_PARAMS, SCHEDULING_PARAMS, UTM_PARAMS,
    SEGMENTATION_PARAMS, CONNECTOR_PARAMS,
    _VALID_SCHEDULING_DELIVERY_TYPES,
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

# PERIODIC PUSH demands the same two blocks (verified live 2026-08-10: omitting
# either 400s "value is required but value is passed empty") PLUS
# campaign_throttle_rpm, which lives INSIDE delivery_controls — passing it in
# scheduling_details 400s "['campaign_throttle_rpm'] are not expected in this
# request", omitting it 400s "campaign_throttle_rpm is mandatory field for this
# campaign type". EMAIL PERIODIC is unverified and keeps the old behavior.
_REQUIRES_PUSH_ADVANCED = _TRIGGERED_DELIVERY_TYPES | {"PERIODIC"}
_DEFAULT_CAMPAIGN_THROTTLE_RPM = 100000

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

    # Defuse the create-side rich_media landmine on any PUSH content shape
    # (flat-built, plain override, or locale-keyed override).
    _content_warnings: list = []
    if channel_upper == "PUSH":
        _content, _content_warnings = sanitize_push_content_rich_media(_content)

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
        if not _platforms_upper:
            # No flat platforms with a content override — derive from the
            # content block's own platform keys, else the payload would carry
            # neither platforms nor platform_specific_details and 400.
            _platforms_upper = _derive_platforms_from_content(_content)
            if _platforms_upper:
                _content_warnings.append(
                    "Derived platforms "
                    f"{_platforms_upper} from the campaign_content override — "
                    "pass the flat platforms param to control this explicitly."
                )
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
        # The server requires basic_details.platform_specific_details.ios to carry
        # one of the three device-eligibility booleans (400 "At least one option
        # must be selected …", verified live 2026-08-10) — and on this path the
        # flat ios_* params would otherwise be silently dropped, because the
        # push-content builder that normally emits platform_specific_details
        # never ran. Fold the flat params in using the same priority chain as
        # build_push_content (the three flags are mutually exclusive); default
        # iOS to all-eligible (the setting every observed live campaign uses)
        # when none is given.
        _psd = {}
        if "ANDROID" in _platforms_upper:
            _psd["android"] = {
                "push_amp_plus_enabled": bool(android_push_amp_plus_enabled),
            }
        if "IOS" in _platforms_upper:
            if ios_exclude_provisional:
                _psd["ios"] = {
                    "send_to_all_eligible_device": False,
                    "exclude_provisional_push_devices": True,
                    "send_to_only_provisional_push_enabled_devices": False,
                }
            elif ios_send_to_only_provisional:
                _psd["ios"] = {
                    "send_to_all_eligible_device": False,
                    "exclude_provisional_push_devices": False,
                    "send_to_only_provisional_push_enabled_devices": True,
                }
            else:
                if ios_send_to_all_eligible_device is None:
                    _content_warnings.append(
                        "Defaulted ios platform_specific_details to "
                        "send_to_all_eligible_device=true — the create schema requires "
                        "one of the three iOS eligibility options and none was given."
                    )
                _psd["ios"] = {
                    "send_to_all_eligible_device": (
                        ios_send_to_all_eligible_device
                        if ios_send_to_all_eligible_device is not None else True
                    ),
                    "exclude_provisional_push_devices": False,
                    "send_to_only_provisional_push_enabled_devices": False,
                }
        if _psd:
            _basic["platform_specific_details"] = _psd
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
    _create_warnings: list = []
    if scheduling_details is not None:
        _sched = dict(scheduling_details)
        if scheduling_delivery_type is not None:
            _sched.setdefault("delivery_type", scheduling_delivery_type)
        if start_time is not None:
            _sched.setdefault("start_time", start_time)
        if end_time is not None:
            _sched.setdefault("expiry_time", end_time)
        # SEND_IN_USER_TIMEZONE creates REQUIRE user_timezone_details INSIDE
        # scheduling_details (400 "Field is required", live 2026-08-13); a
        # caller passing a scheduling_details override plus the top-level
        # param otherwise loses the block silently. The strip below still
        # removes it for scheduling types that reject it.
        if user_timezone_details is not None:
            _sched.setdefault("user_timezone_details", user_timezone_details)
    else:
        _sched, _sched_err = build_scheduling_details(
            scheduling_delivery_type=scheduling_delivery_type,
            start_time=start_time, end_time=end_time,
            periodic_details=periodic_details, bts_details=bts_details,
            user_timezone_details=user_timezone_details,
        )
        if _sched_err:
            return {"success": False, "error": _sched_err}

    # CREATE rejects user_timezone_details inside scheduling_details on the
    # verified path (400 "Extra key passed in schema", live 2026-08-10 on a
    # PERIODIC AT_FIXED_TIME PUSH create) even though readbacks show the server
    # storing it there. Scope the strip to non-user-timezone scheduling: for
    # SEND_IN_USER_TIMEZONE the block is the delivery type's own configuration
    # and stripping it would gut the caller's intent.
    _sched_dt_raw = str(_sched.get("delivery_type") or "")
    if "user_timezone_details" in _sched and _sched_dt_raw.upper() != "SEND_IN_USER_TIMEZONE":
        _sched = {k: v for k, v in _sched.items() if k != "user_timezone_details"}
        _create_warnings.append(
            "Stripped user_timezone_details from scheduling_details — the create "
            "endpoint rejects it there for this scheduling type ('Extra key "
            "passed in schema'); the server applies its own default. Timezone "
            "behavior is editable post-create."
        )

    # campaign_throttle_rpm belongs in delivery_controls, not scheduling_details
    # (verified live on PERIODIC PUSH: rejected in scheduling, mandatory in
    # delivery_controls). Relocate ONLY on that verified path — elsewhere leave
    # the misplaced key alone so the server rejects it loudly rather than the
    # tool silently deleting a throttle the caller asked for.
    _relocated_throttle = None
    if "campaign_throttle_rpm" in _sched and delivery_type_upper == "PERIODIC" \
            and channel_upper == "PUSH":
        _sched = dict(_sched)
        _relocated_throttle = _sched.pop("campaign_throttle_rpm")
        _create_warnings.append(
            "Moved campaign_throttle_rpm from scheduling_details into "
            "delivery_controls — that is where the create schema expects it."
        )

    # PERIODIC PUSH hard requirements the server only reveals one 400 at a time
    # (verified live 2026-08-10): scheduling delivery_type from a fixed enum,
    # and periodic_details.sending_frequency. EMAIL PERIODIC is unverified —
    # let the server decide there rather than hard-blocking locally.
    if delivery_type_upper == "PERIODIC" and channel_upper == "PUSH":
        _sched_dt = _sched_dt_raw.strip().upper()
        if _sched_dt not in _VALID_SCHEDULING_DELIVERY_TYPES:
            return {
                "success": False,
                "error": (
                    "PERIODIC campaigns require scheduling_details.delivery_type "
                    f"(got: {_sched.get('delivery_type')!r}). Allowed values: "
                    f"{', '.join(sorted(_VALID_SCHEDULING_DELIVERY_TYPES))}. "
                    "Use AT_FIXED_TIME with start_time for a fixed schedule."
                ),
            }
        # Normalize to the canonical uppercase form — a lowercase value passes
        # the comparison above but the server enum is uppercase.
        _sched = dict(_sched)
        _sched["delivery_type"] = _sched_dt
        _periodic = _sched.get("periodic_details") or {}
        if not isinstance(_periodic, dict) or not _periodic.get("sending_frequency"):
            return {
                "success": False,
                "error": (
                    "PERIODIC campaigns require scheduling_details.periodic_details."
                    "sending_frequency (e.g. 'DAILY') alongside repeat_frequency — "
                    "the server 400s 'sending_frequency is required for periodic "
                    "campaigns' without it."
                ),
            }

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
    _trig_warnings: list = []
    if trigger_condition is not None:
        trigger_condition, _trig_err, _trig_warnings = sanitize_trigger_condition(
            trigger_condition
        )
        if _trig_err:
            return {"success": False, "error": _trig_err}
        payload["trigger_condition"] = trigger_condition
    if delivery_controls is not None:
        payload["delivery_controls"] = dict(delivery_controls)
    elif delivery_type_upper in _TRIGGERED_DELIVERY_TYPES:
        payload["delivery_controls"] = dict(_DEFAULT_DELIVERY_CONTROLS)
    elif delivery_type_upper == "PERIODIC" and channel_upper == "PUSH":
        # PERIODIC PUSH requires the block (verified live 2026-08-10); EMAIL
        # PERIODIC is left as-is — unverified, and the default block carries
        # push-flavored keys.
        payload["delivery_controls"] = dict(_DEFAULT_DELIVERY_CONTROLS)
    # PERIODIC PUSH additionally requires campaign_throttle_rpm inside
    # delivery_controls (mandatory there, rejected in scheduling_details —
    # verified live 2026-08-10).
    if delivery_type_upper == "PERIODIC" and channel_upper == "PUSH" \
            and "delivery_controls" in payload \
            and "campaign_throttle_rpm" not in payload["delivery_controls"]:
        payload["delivery_controls"]["campaign_throttle_rpm"] = (
            _relocated_throttle if _relocated_throttle is not None
            else _DEFAULT_CAMPAIGN_THROTTLE_RPM
        )
    if conversion_goal_details is not None:
        payload["conversion_goal_details"] = conversion_goal_details
    if control_group_details is not None:
        payload["control_group_details"] = control_group_details
    if _utm is not None:
        payload["utm_params"] = _utm
    if advanced is not None and channel_upper == "PUSH":
        payload["advanced"] = advanced
    elif channel_upper == "PUSH" and delivery_type_upper in _REQUIRES_PUSH_ADVANCED:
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
        # Surface payload mutations on failure too — when debugging a 400 the
        # caller must know what the tool changed under them.
        _fail_warnings = _create_warnings + _content_warnings
        if _fail_warnings:
            error_resp["create_warnings"] = _fail_warnings
        return error_resp

    # --- Success response ---
    campaign_id = _extract_campaign_id(result)
    response: dict = {"success": True, "campaign_id": campaign_id}
    if _trig_warnings:
        response["trigger_warnings"] = _trig_warnings
    _all_create_warnings = _create_warnings + _content_warnings
    if _all_create_warnings:
        response["create_warnings"] = _all_create_warnings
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


def _derive_platforms_from_content(content) -> list:
    """Collect platform keys (ANDROID/IOS/WEB) from a push campaign_content dict.

    Handles the full campaign_content wrapper ({"content": {...}}), plain
    ({"push": {platform: ...}}) and locale-keyed ({"<Locale>": {"push":
    {platform: ...}}}) shapes. Returns uppercased platform names in a stable
    order, or [] when nothing recognizable is found.
    """
    known = ("android", "ios", "web")
    if not isinstance(content, dict):
        return []
    target = content.get("content") if isinstance(content.get("content"), dict) else content
    found = []

    def _collect(push_block):
        if isinstance(push_block, dict):
            for platform in known:
                if platform in push_block and platform.upper() not in found:
                    found.append(platform.upper())

    if isinstance(target.get("push"), dict):
        _collect(target["push"])
    else:
        for locale_block in target.values():
            if isinstance(locale_block, dict):
                _collect(locale_block.get("push"))
    return found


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
