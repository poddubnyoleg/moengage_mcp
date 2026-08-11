"""Update an existing campaign via PATCH.

Supports flat scalar params with dict overrides. All flat params are optional
(PATCH semantics — only build a sub-object when at least one param is set).

Push content updates are fetch-merge: the stored campaign is fetched and caller
params are overlaid on it, because the API revalidates campaign_content and
basic_details wholesale — sending only the changed field would wipe everything
else in those blocks (and 400 on the first missing mandatory key).
"""
import uuid
from typing import Optional, List

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._merge import merge_push_update, is_multi_locale_push
from moengage_mcp.campaigns.tool_impl._builders import (
    build_email_content, build_push_content,
    build_email_basic_details, build_push_basic_details,
    build_scheduling_details, build_connector, build_segmentation, build_utm,
    build_error_response, sanitize_trigger_condition,
    any_param_set, EMAIL_CONTENT_PARAMS, PUSH_CONTENT_PARAMS,
    BASIC_DETAILS_PARAMS, SCHEDULING_PARAMS, UTM_PARAMS,
    SEGMENTATION_PARAMS, CONNECTOR_PARAMS,
)


# ---------------------------------------------------------------------------
# Enum & status restriction constants
# ---------------------------------------------------------------------------

_VALID_CHANNELS = {"PUSH", "EMAIL"}

_BLOCKED_STATES = {"STOPPED", "ARCHIVED"}

# Fields that cannot be updated for ACTIVE campaigns
_ACTIVE_BLOCKED_FIELDS = {
    "trigger_condition",
    "segmentation_details",
    "conversion_goal_details",
}

# scheduling_details sub-fields that cannot be updated for ACTIVE campaigns
_ACTIVE_BLOCKED_SCHEDULING_FIELDS = {"delivery_type", "start_time"}

# scheduling_details sub-fields that cannot be updated for SCHEDULED campaigns
_SCHEDULED_BLOCKED_SCHEDULING_FIELDS = {"delivery_type"}


# ---------------------------------------------------------------------------
# Validation helper
# ---------------------------------------------------------------------------

def _scheduling_field_changes(
    sched: dict, stored_scheduling: Optional[dict], field: str
) -> bool:
    """True when the payload actually changes `field` (fail-safe True when the
    stored value is unknown). Presence alone is legal: the API requires
    delivery_type on every scheduling update, so a Scheduled campaign is
    unreschedulable unless the unchanged pass-through is allowed (verified
    live 2026-08-11: pass-through PATCH returns 204)."""
    if not isinstance(stored_scheduling, dict) or field not in stored_scheduling:
        return True
    return sched[field] != stored_scheduling[field]


def _validate_update_restrictions(
    campaign_status: Optional[str],
    campaign_delivery_type_upper: str,
    payload: dict,
    stored_scheduling: Optional[dict] = None,
) -> Optional[str]:
    """Return error string if the update should be rejected; None if allowed."""
    if not campaign_status:
        return None

    status_upper = campaign_status.upper()

    if status_upper in _BLOCKED_STATES:
        return (
            f"Cannot update campaign in {campaign_status} state. "
            "Campaigns in STOPPED or ARCHIVED state cannot be modified."
        )

    if status_upper == "ACTIVE":
        for blocked in _ACTIVE_BLOCKED_FIELDS:
            if blocked in payload:
                return (
                    f"Cannot update '{blocked}' for ACTIVE campaigns. "
                    "Active campaigns cannot have their segmentation, "
                    "trigger condition, or conversion goals changed. "
                    "To retarget a live campaign use dashboard Campaign "
                    "Versioning, or stop it and create a duplicate."
                )
        sched = payload.get("scheduling_details")
        if isinstance(sched, dict):
            for blocked in _ACTIVE_BLOCKED_SCHEDULING_FIELDS:
                if blocked in sched and _scheduling_field_changes(sched, stored_scheduling, blocked):
                    return (
                        f"Cannot change 'scheduling_details.{blocked}' for ACTIVE campaigns "
                        "(unchanged pass-through is allowed; this request changes it, or the "
                        "stored campaign could not be fetched to verify)."
                    )

    if status_upper == "SCHEDULED":
        sched = payload.get("scheduling_details")
        if isinstance(sched, dict):
            for blocked in _SCHEDULED_BLOCKED_SCHEDULING_FIELDS:
                if blocked in sched and _scheduling_field_changes(sched, stored_scheduling, blocked):
                    return (
                        f"Cannot change 'scheduling_details.{blocked}' for SCHEDULED campaigns "
                        "(unchanged pass-through is allowed — the API requires the field; this "
                        "request changes it, or the stored campaign could not be fetched to verify)."
                    )

    return None


# ---------------------------------------------------------------------------
# Stored-campaign fetch (for push content merge)
# ---------------------------------------------------------------------------

def _fetch_stored_campaign(campaign_id: str) -> Optional[dict]:
    """Fetch the full stored campaign object, or None if unavailable.

    Failure is non-fatal by design: the caller falls back to explicit params,
    so a search outage degrades to the old strict behavior instead of blocking
    the update.
    """
    try:
        result = _api.search({
            "request_id": str(uuid.uuid4()),
            "page": 1,
            "limit": 1,
            "include_child_campaigns": True,
            "campaign_fields": {"id": campaign_id},
        })
    except Exception:
        return None
    if not result.get("success"):
        return None
    raw = result.get("response")
    campaigns = raw if isinstance(raw, list) else (raw.get("campaigns") or [] if isinstance(raw, dict) else [])
    return campaigns[0] if campaigns else None


# ---------------------------------------------------------------------------
# Main function
# ---------------------------------------------------------------------------

def update_campaign(
    campaign_id: str,
    updated_by: str,
    channel: str,
    campaign_status: Optional[str] = None,
    campaign_delivery_type: Optional[str] = None,
    # --- Flat content params (EMAIL) ---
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
    # --- Flat content params (PUSH) ---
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
    campaign_name: Optional[str] = None,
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
    locales: Optional[List[str]] = None,
    variation_details: Optional[dict] = None,
) -> dict:
    """Update an existing campaign. PATCH semantics — only provided fields are sent."""
    # Validate updated_by email
    if not updated_by or "@" not in updated_by:
        return {"success": False, "error": "updated_by must be a valid email address"}

    # Validate channel enum
    channel_upper = channel.strip().upper()
    if channel_upper not in _VALID_CHANNELS:
        return {"success": False, "error": f"Invalid channel: '{channel}'. Valid: {', '.join(sorted(_VALID_CHANNELS))}"}

    # Collect all local vars for param-set detection
    _locals = locals()

    # Build base payload.
    # NOTE: channel is a create-only, immutable field — the update PATCH rejects a
    # top-level channel with 400 "['channel'] are not expected in this request."
    # (confirmed live + docs). channel_upper is still used below for content-branch
    # selection and the PUSH-only `advanced` gate, just not emitted in the payload.
    payload = {
        "request_id": str(uuid.uuid4()),
        "updated_by": updated_by,
    }

    # --- campaign_content (PATCH: only if content params or override provided) ---
    _content_changed = False
    _basic_handled = False  # set when the push merge path emits basic_details itself
    _stored = None  # fetched lazily; shared by the push merge path and the scheduling guard
    if campaign_content is not None:
        payload["campaign_content"] = campaign_content
        _content_changed = True
    elif channel_upper == "EMAIL" and any_param_set(_locals, EMAIL_CONTENT_PARAMS):
        # For PATCH, we need campaign_name for sender_name fallback
        _name = campaign_name or "Campaign"
        payload["campaign_content"] = build_email_content(
            campaign_name=_name, subject=subject, sender_name=sender_name,
            from_address=from_address, reply_to_address=reply_to_address,
            html_content=html_content, template_id=template_id,
            preview_text=preview_text, cc_ids=cc_ids, bcc_ids=bcc_ids,
            custom_template_version=custom_template_version, attachments=attachments,
        )
        _content_changed = True
    elif channel_upper == "PUSH" and any_param_set(_locals, PUSH_CONTENT_PARAMS):
        # Fetch-merge: overlay caller params on the stored campaign so a
        # single-field change doesn't wipe the rest of the content block or
        # basic_details (the API revalidates both wholesale). Falls back to
        # the explicit-params path when the stored campaign can't be fetched
        # or merged (e.g. multi-locale content).
        _stored = _fetch_stored_campaign(campaign_id)
        if _stored and _stored.get("flow_id"):
            # Flow push steps are ONE_TIME campaigns the API refuses to update
            # once the flow is live ("Updation of only one time scheduled
            # campaign is allowed", verified live 2026-08-10). Refuse pre-flight
            # with the working alternative instead of burning the call.
            return {
                "success": False,
                "error": (
                    "This campaign is a Flow push step (flow_id "
                    f"{_stored.get('flow_id')}, flow \"{_stored.get('flow_name', '?')}\") — "
                    "flow steps are not updatable via the API once the flow is "
                    "live (this guard fires on any flow membership; a step of a "
                    "never-published flow may still accept a full "
                    "campaign_content override, which bypasses this pre-flight). "
                    "Working alternative for content/locale changes on a live "
                    "flow step: create a paused donor campaign carrying the "
                    "desired campaign_content (create_campaign with a far-future "
                    "start_time + create_paused), then use the flow editor's "
                    "'Import data from another campaign' on the step and "
                    "republish. Note the campaigns API cannot read flow-step "
                    "locales back — verify in the composer or via delivery "
                    "locale codes."
                ),
                "campaign_id": campaign_id,
            }
        if _stored and is_multi_locale_push(_stored):
            # Flat params build a single-locale content block; the API would
            # replace the whole sub-object and silently destroy every other
            # locale. Refuse rather than fall through to that.
            return {
                "success": False,
                "error": (
                    "This campaign has multi-locale push content; a flat-param "
                    "update would wipe all locales but one. Pass a full "
                    "campaign_content override carrying every locale instead."
                ),
                "campaign_id": campaign_id,
            }
        _merged = merge_push_update(_stored, _locals) if _stored else None
        if _merged is not None:
            payload["campaign_content"], _merged_basic, _ = _merged
            _content_changed = True
            _is_periodic = (_stored.get("campaign_delivery_type") or "").upper() == "PERIODIC"
            for _key, _val in (
                ("name", campaign_name), ("content_type", content_type),
                ("subscription_category", subscription_category), ("tags", tags),
                # team is API-rejected for PERIODIC — don't fold it back in
                # after the merge dropped it
                ("team", None if _is_periodic else team),
                ("business_event", business_event),
                ("send_to_triggered_platform_only", send_to_triggered_platform_only),
                ("broadcast_live_activity_id", broadcast_live_activity_id),
                ("geofences", geofences),
            ):
                if _val is not None:
                    _merged_basic[_key] = _val
            if basic_details is not None:
                _merged_basic.update(basic_details)
            payload["basic_details"] = _merged_basic
            _basic_handled = True
    if channel_upper == "PUSH" and any_param_set(_locals, PUSH_CONTENT_PARAMS) \
            and not _content_changed and campaign_content is None:
        _merge_hint = (
            " (the stored campaign could not be fetched, or the given params "
            "could not be merged onto it — e.g. they reference a platform the "
            "campaign has no content for; supply the full content explicitly)"
        )
        if not platforms:
            return {"success": False, "error": "PUSH content update requires platforms list" + _merge_hint}
        if not push_title or not push_message:
            return {"success": False, "error": "PUSH content update requires push_title and push_message" + _merge_hint}
        platforms_upper = [p.strip().upper() for p in platforms]
        _push_content, _platform_specific_details = build_push_content(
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
        payload["campaign_content"] = _push_content
        _content_changed = True
        # Also update basic_details with platform_specific_details if push content changed
        if basic_details is None and not any_param_set(_locals, BASIC_DETAILS_PARAMS - {"campaign_name"}):
            # Need to send platform_specific_details via basic_details
            _basic_for_push = {"platforms": platforms_upper, "platform_specific_details": _platform_specific_details}
            if campaign_name is not None:
                _basic_for_push["name"] = campaign_name
            payload["basic_details"] = _basic_for_push

    # --- basic_details (PATCH: only if basic params or override provided;
    #     the push merge path above already folded these in when it ran) ---
    if _basic_handled:
        pass
    elif basic_details is not None:
        _basic = dict(basic_details)
        if campaign_name is not None:
            _basic.setdefault("name", campaign_name)
        if tags is not None:
            _basic.setdefault("tags", tags)
        if team is not None:
            _basic.setdefault("team", team)
        if business_event is not None:
            _basic.setdefault("business_event", business_event)
        payload["basic_details"] = _basic
    elif any_param_set(_locals, BASIC_DETAILS_PARAMS) and "basic_details" not in payload:
        _basic = {}
        if campaign_name is not None:
            _basic["name"] = campaign_name
        if content_type is not None:
            _basic["content_type"] = content_type
        if subscription_category is not None:
            _basic["subscription_category"] = subscription_category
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
        if _basic:
            payload["basic_details"] = _basic

    # --- scheduling_details (PATCH: only if scheduling params or override provided) ---
    if scheduling_details is not None:
        _sched = dict(scheduling_details)
        if scheduling_delivery_type is not None:
            _sched.setdefault("delivery_type", scheduling_delivery_type)
        if start_time is not None:
            _sched.setdefault("start_time", start_time)
        if end_time is not None:
            _sched.setdefault("expiry_time", end_time)
        payload["scheduling_details"] = _sched
    elif any_param_set(_locals, SCHEDULING_PARAMS):
        # include_expiry=True: on update the API demands expiry_time whenever
        # scheduling_details carries start_time (400 otherwise).
        _sched, _sched_err = build_scheduling_details(
            scheduling_delivery_type=scheduling_delivery_type,
            start_time=start_time, end_time=end_time,
            periodic_details=periodic_details, bts_details=bts_details,
            user_timezone_details=user_timezone_details,
            include_expiry=True,
        )
        if _sched_err:
            return {"success": False, "error": _sched_err}
        if _sched:
            payload["scheduling_details"] = _sched

    # --- segmentation_details ---
    if segmentation_details is not None:
        payload["segmentation_details"] = segmentation_details
    elif any_param_set(_locals, SEGMENTATION_PARAMS):
        _seg, _seg_err = build_segmentation(
            is_all_user_campaign=is_all_user_campaign,
            custom_segment_id=custom_segment_id,
        )
        if _seg_err:
            return {"success": False, "error": _seg_err}
        payload["segmentation_details"] = _seg

    # --- connector ---
    if connector is not None:
        payload["connector"] = connector
    elif any_param_set(_locals, CONNECTOR_PARAMS):
        payload["connector"] = build_connector(
            connector_type=connector_type, connector_name=connector_name,
        )

    # --- UTM ---
    if utm_params is not None:
        payload["utm_params"] = utm_params
    elif any_param_set(_locals, UTM_PARAMS):
        _utm, _utm_err = build_utm(
            utm_source=utm_source, utm_medium=utm_medium,
            utm_campaign=utm_campaign, utm_term=utm_term,
            utm_content=utm_content, utm_custom=utm_custom,
        )
        if _utm_err:
            return {"success": False, "error": _utm_err}
        if _utm:
            payload["utm_params"] = _utm

    # --- Direct dict passthrough params ---
    _trig_warnings: list = []
    if trigger_condition is not None:
        trigger_condition, _trig_err, _trig_warnings = sanitize_trigger_condition(
            trigger_condition
        )
        if _trig_err:
            return {"success": False, "error": _trig_err}
        payload["trigger_condition"] = trigger_condition
    if delivery_controls is not None:
        payload["delivery_controls"] = delivery_controls
    if conversion_goal_details is not None:
        payload["conversion_goal_details"] = conversion_goal_details
    if control_group_details is not None:
        payload["control_group_details"] = control_group_details
    if advanced is not None and channel_upper == "PUSH":
        payload["advanced"] = advanced
    if locales is not None:
        if "campaign_content" not in payload:
            payload["campaign_content"] = {}
        payload["campaign_content"]["locales"] = locales
    if variation_details is not None:
        if "campaign_content" not in payload:
            payload["campaign_content"] = {}
        payload["campaign_content"]["variation_details"] = variation_details

    # --- Pre-call status restriction validation ---
    delivery_upper = (campaign_delivery_type or "").upper()
    # Blocked-scheduling-field checks compare against the stored campaign;
    # fetch it (reusing the push-merge fetch) only when such a check can fire.
    _stored_sched = None
    if (campaign_status or "").upper() in ("ACTIVE", "SCHEDULED") \
            and isinstance(payload.get("scheduling_details"), dict):
        _stored = _stored or _fetch_stored_campaign(campaign_id)
        _stored_sched = (_stored or {}).get("scheduling_details")
    error = _validate_update_restrictions(campaign_status, delivery_upper, payload, _stored_sched)
    if error:
        return {"success": False, "error": error, "campaign_id": campaign_id}

    # --- API call ---
    result = _api.update(campaign_id, payload)
    if not result["success"]:
        err = build_error_response(result)
        # Once a campaign has passed start_time the API rejects targeting fields
        # in ANY state — pausing does not restore editability. The bare 400 gives
        # no way forward, so attach the sanctioned alternatives.
        _locked = {"segmentation_details", "trigger_condition", "conversion_goal_details"}
        _api_msg = str(err.get("api_response", "")) + str(err.get("error_details", ""))
        if "are not expected in this request" in _api_msg and any(
            f in _api_msg for f in _locked
        ):
            err["hint"] = (
                "MoEngage locks segmentation_details, trigger_condition and "
                "conversion_goal_details once a campaign has gone live — even "
                "when PAUSED past its start_time; audience is editable only in "
                "the pre-start Scheduled window. To retarget a live campaign: "
                "dashboard Campaign Versioning (no API surface), or stop it and "
                "create a duplicate with the new targeting."
            )
        elif "only one time scheduled campaign" in _api_msg:
            # Flow push steps and past-start ONE_TIME campaigns both die here.
            err["hint"] = (
                "ONE_TIME campaigns are updatable only in the pre-start Scheduled "
                "window — and every Flow push step IS a ONE_TIME campaign, so live "
                "flow steps are never API-updatable. For flow-step content/locale "
                "changes: create a paused donor campaign with the desired "
                "campaign_content, then use the flow editor's 'Import data from "
                "another campaign' on the step and republish (verified working "
                "2026-08-10)."
            )
        elif "rich_media_value" in _api_msg:
            # MoEngage's create endpoint stores ios rich_media_type="Image"
            # WITHOUT rich_media_value on API-created push campaigns; every
            # later update then fails wholesale revalidation (500 KeyError
            # 'rich_media_value', or 400 if an empty value is supplied).
            err["hint"] = (
                "API-created push campaigns are stored with ios "
                "rich_media_type='Image' and no rich_media_value (a MoEngage "
                "server-side default), which breaks wholesale revalidation on "
                "any update. Retry with a full campaign_content override whose "
                "ios basic_details OMITS rich_media_type entirely (an empty "
                "rich_media_value is rejected too)."
            )
        return err

    # --- Success response ---
    response = {
        "success": True,
        "campaign_id": campaign_id,
        "dashboard_url": f"{_api.dashboard_base_url}/campaigns/{campaign_id}",
    }
    if _trig_warnings:
        response["trigger_warnings"] = _trig_warnings

    # EVENT_TRIGGERED content changes take up to 30 minutes to propagate
    if delivery_upper == "EVENT_TRIGGERED" and _content_changed:
        response["cache_warning"] = (
            "Content changes for EVENT_TRIGGERED campaigns may take up to "
            "30 minutes to take effect due to MoEngage caching."
        )

    return response
