"""MCP tool registrations for the MoEngage Campaigns domain.

All implementations live in tool_impl/. This module contains only the
register() function with thin @mcp.tool() wrappers.

Phase 2-4 populate this module with campaign tool registrations.
Phase 5 uncomments the registration call in server.py.
"""

import os
from typing import Optional, List


def register(mcp) -> None:
    """Register all campaign tools with the MCP server."""

    @mcp.tool()
    def create_campaign(
        channel: str,
        campaign_delivery_type: str,
        created_by: str,
        campaign_name: str = "",
        # --- EMAIL CONTENT ---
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
        # --- PUSH CONTENT ---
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
        # --- BASIC DETAILS ---
        content_type: Optional[str] = None,
        subscription_category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        team: Optional[str] = None,
        business_event: Optional[str] = None,
        send_to_triggered_platform_only: Optional[bool] = None,
        broadcast_live_activity_id: Optional[str] = None,
        geofences: Optional[dict] = None,
        # --- SCHEDULING ---
        scheduling_delivery_type: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        periodic_details: Optional[dict] = None,
        bts_details: Optional[dict] = None,
        user_timezone_details: Optional[dict] = None,
        # --- CONNECTOR ---
        connector_type: Optional[str] = None,
        connector_name: Optional[str] = None,
        # --- SEGMENTATION SHORTCUTS ---
        is_all_user_campaign: Optional[bool] = None,
        custom_segment_id: Optional[str] = None,
        # --- UTM ---
        utm_source: Optional[str] = None,
        utm_medium: Optional[str] = None,
        utm_campaign: Optional[str] = None,
        utm_term: Optional[str] = None,
        utm_content: Optional[str] = None,
        utm_custom: Optional[str] = None,
        # --- DICT OVERRIDES ---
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

        Uses flat scalar params by default. Dict overrides replace auto-built sub-objects.

        --- REQUIRED ---
        channel: EMAIL or PUSH.
        campaign_delivery_type: ONE_TIME, PERIODIC, EVENT_TRIGGERED,
          BUSINESS_EVENT_TRIGGERED, DEVICE_TRIGGERED (Push only),
          LOCATION_TRIGGERED (Push only), BROADCAST_LIVE_ACTIVITY (Push only).
        created_by: Creator email address (must contain @).
        campaign_name: Campaign display name.

        --- EMAIL CONTENT (required for EMAIL unless campaign_content override) ---
        subject: Email subject line (required unless template_id provided).
        sender_name: Display name for sender (defaults to campaign_name).
        from_address: Sending email address (required).
        reply_to_address: Reply-to address (defaults to from_address).
        html_content: Raw HTML body (mutually exclusive with template_id).
        template_id: Saved template ID (mutually exclusive with html_content).
        preview_text: Email preheader text shown in inbox previews.
        cc_ids: CC email addresses list.
        bcc_ids: BCC email addresses list.
        custom_template_version: Template version number override.
        attachments: List of attachment dicts.

        --- PUSH CONTENT (required for PUSH unless campaign_content override) ---
        platforms: Target platforms list — ANDROID, IOS, WEB (required).
        push_title: Notification title (required).
        push_message: Notification body (required).
        android_notification_channel: Android channel ID (default: "default").
        android_default_click_action: Click action type (default: "DEEPLINKING").
        android_default_click_action_value: Deep link URL for DEEPLINKING.
        android_image_url: Android notification image URL.
        android_input_gif_url: Android notification GIF URL.
        android_key_value_pairs: Custom key-value pairs for Android.
        android_buttons: Android push action buttons list.
        android_advanced: Android advanced options dict.
        android_push_content_override: Replaces auto-built Android content block entirely.
        android_summary: Android notification summary text.
        android_push_amp_plus_enabled: Enable Push Amplification Plus (default: False).
        android_template_type: BASIC, STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL,
          IMAGE_BANNER_WITH_TEXT, TIMER, TIMER_WITH_PROGRESS_BAR, or Custom (default: "BASIC").
        android_custom_template_id: Custom template ID (with Custom template_type).
        android_custom_template_version: Custom template version.
        android_timer: Timer config dict for countdown notifications.
        android_template_backup: Fallback template dict for custom templates.
        android_carousel_content: Carousel content dict.
        android_background_color_code: Hex color for notification background.
        android_app_name_color_code: Hex color for app name text.
        android_notification_control_color: LIGHT or DARK control color.
        android_include_app_name_and_time: Show app name and time.
        android_include_title_and_message: Show title and message.
        android_apply_background_color_in_text_editor: Apply bg color in text editor.
        android_image_scaling: FIT_INSIDE_IMAGE_CONTAINER or FILL_IMAGE_CONTAINER.
        android_banner_image_url: Banner image URL (IMAGE_BANNER_WITH_TEXT).
        android_collapsed_push_notification: Collapsed push style.
        ios_title: iOS title (falls back to push_title).
        ios_message: iOS message body (falls back to push_message).
        ios_default_click_action: iOS click action type.
        ios_default_click_action_value: iOS click action URL/value.
        ios_subtitle: iOS notification subtitle.
        ios_allow_bg_refresh: Allow background refresh for iOS push.
        ios_rich_media_type: IMAGE, VIDEO, AUDIO, or GIF.
        ios_rich_media_value: Rich media URL value.
        ios_image_url: iOS notification image URL.
        ios_input_gif_url: iOS notification GIF URL.
        ios_key_value_pairs: Custom key-value pairs for iOS.
        ios_background_color_code: Hex color for notification background.
        ios_apply_background_color_in_text_editor: Apply bg color in text editor.
        ios_template_type: BASIC, STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL, or Custom.
        ios_custom_template_id: Custom template ID.
        ios_custom_template_version: Custom template version.
        ios_template_backup: Fallback template dict.
        ios_carousel_content: Carousel content dict.
        ios_send_to_all_eligible_device: Send to all eligible iOS devices (default True).
        ios_exclude_provisional: Exclude provisional push devices.
        ios_send_to_only_provisional: Send only to provisional push devices.
        ios_buttons: iOS push action buttons list.
        ios_advanced: iOS advanced options dict.
        ios_push_content_override: Replaces auto-built iOS content block entirely.
        web_redirect_url: Web push redirect URL (required for WEB platform).
        web_image_url: Web push notification image URL.
        web_auto_dismiss_notification: Auto-dismiss web notification.
        web_buttons: Web push action buttons list.
        web_advanced: Web advanced options dict.
        web_icon_image_type: DEFAULT or ICON_URL.
        web_icon_url: Custom icon URL for web push.
        web_push_content_override: Replaces auto-built Web content block entirely.

        --- BASIC DETAILS ---
        content_type: PROMOTIONAL or TRANSACTIONAL (EMAIL only, default: PROMOTIONAL).
        subscription_category: Subscription list category (EMAIL PROMOTIONAL only).
        tags: Campaign tags list.
        team: Team name.
        business_event: Business event name.
        send_to_triggered_platform_only: Send only to triggering platform (PUSH only).
        broadcast_live_activity_id: Live Activity broadcast ID (PUSH iOS only).
        geofences: Geofence config dict (PUSH LOCATION_TRIGGERED only).

        --- SCHEDULING ---
        scheduling_delivery_type: AT_FIXED_TIME, ASAP, SEND_IN_BTS, or SEND_IN_USER_TIMEZONE.
        start_time: ISO 8601 start datetime.
        end_time: ISO 8601 expiry datetime. On create the flat param is NOT sent
            (MoEngage manages expiry) — to set expiry at create time pass a
            scheduling_details override with expiry_time. Contrast update_campaign,
            where changing start_time REQUIRES expiry_time (end_time is sent there).
        periodic_details: Periodic scheduling config dict (PERIODIC campaigns).
        bts_details: Best-time-to-send config dict (SEND_IN_BTS).
        user_timezone_details: User timezone config dict (SEND_IN_USER_TIMEZONE).

        --- CONNECTOR (EMAIL only, defaults to AMAZON_SES/default) ---
        connector_type: Email service provider (default: "AMAZON_SES").
        connector_name: Connector config name (default: "default").

        --- SEGMENTATION SHORTCUTS (defaults to all users) ---
        is_all_user_campaign: Target all users (default: True).
        custom_segment_id: Target a specific segment (sets is_all_user_campaign=False).
            The validator needs both id and name in the filter, so the name is resolved
            live via the Segments Data API; if that fails, pass a full
            segmentation_details override with both id and name.

        --- UTM ---
        utm_source: UTM source parameter.
        utm_medium: UTM medium parameter.
        utm_campaign: UTM campaign parameter.
        utm_term: UTM term parameter.
        utm_content: UTM content parameter.
        utm_custom: UTM custom parameter.

        --- DICT OVERRIDES (replace auto-built sub-objects when provided) ---
        basic_details: Full basic_details dict. Flat scalars merged as defaults.
        campaign_content: Full campaign_content dict. Replaces all content flat params.
        scheduling_details: Full scheduling_details dict. Flat scheduling scalars merged.
        segmentation_details: Full segmentation_details dict.
        connector: Full connector dict.
        trigger_condition: Trigger config (required for EVENT_TRIGGERED).
            Delayed-trigger recipe (validated live): {"included_filters": {...actions
            filter...}, "trigger_delay_type": "DELAY", "trigger_delay_value": N,
            "trigger_delay_granularity": "MINUTES"|"HOURS"|"DAYS", "trigger_relation":
            "AFTER", "trigger_attr": "If Action"}.
            ASAP recipe (validated live 2026-07-26): {"included_filters": {...},
            "trigger_delay_type": "ASAP"} — nothing else. trigger_delay_value /
            trigger_relation / trigger_attr / trigger_delay_granularity are
            REJECTED for ASAP even though readbacks of live ASAP campaigns show
            them (server-added); they are auto-stripped here as a guard (a
            trigger_warnings key on the success response lists what was
            stripped), as are an EMPTY secondary_included_filters block (also a
            400) and an empty intelligent_delay_optimization.
            🚨 There is NO cancel-on-action condition. "secondary_included_filters"
            is an AND-gate of REQUIRED follow-up actions: the user must ALSO perform
            them within the delay window to receive the send (dashboard wording:
            "must be fulfilled ... to be eligible"). The "executed": false flag is
            INERT — the engine ignores it (proven live 2026-07-26: a campaign built
            as "trigger X, cancel if Y" delivered to 66/66 users who HAD done Y and
            0/66 who had not). Such payloads are refused by this tool. To express
            "send only if the user has NOT done Y by then", emit a backend
            scheduler event for users still in the target state and trigger on
            that with no secondary block, or use a MoEngage Flow (dashboard-only,
            no API).
            Event-ATTRIBUTE filters inside a trigger action ("attributes.filters")
            have no known-good API shape — every attempted form 400s ("Trigger
            Condition validator is failing") and every live exemplar has an empty
            list. Branching on an event attribute is dashboard-only for now.
            Do NOT include an empty "intelligent_delay_optimization" with DELAY
            (auto-stripped as a guard); min/max_delay_* fields belong ONLY inside
            intelligent_delay_optimization for INTELLIGENT_DELAY triggers. Action
            filters here (inside trigger_condition) have NO time-range field.
            ⚠ Do NOT generalize that to segmentation_details: campaign-level
            AUDIENCE action filters fully support primary_time_range +
            execution.count + action_attributes filters (verified live
            2026-08-13 — the [Product] Claim All Push exemplar and a same-day
            create both carry them). That enables received-count exclusions
            directly on a campaign, e.g. "stop after N sends": exclude
            NOTIFICATION_RECEIVED_MOE / NOTIFICATION_RECEIVED_IOS_MOE executed
            >=N in the last M days with action-attribute moe_c_pid equal to the
            campaign's own id (create -> update two-step, see update_campaign).
        delivery_controls: Delivery controls dict. Required by MoEngage for
            *_TRIGGERED types — a neutral default block is auto-supplied when omitted.
        conversion_goal_details: Conversion goal config dict.
        control_group_details: Control group config dict.
        utm_params: Full UTM params dict. Replaces utm_* flat params.
        advanced: Advanced push options dict (PUSH only). Required by MoEngage for
            *_TRIGGERED push campaigns — a default block (72h expiry, standard
            priorities) is auto-supplied when omitted.
        campaign_audience_limit: Audience limit config (EMAIL only).
        locales: Locale configuration for A/B testing.
        variation_details: Variation metadata for A/B testing.
        create_paused: Immediately PAUSE the campaign after creation. API-created
            campaigns land in SCHEDULED state (not draft) and arm at start_time —
            use this for review-first workflows. Only valid for PERIODIC /
            EVENT_TRIGGERED / DEVICE_TRIGGERED / LOCATION_TRIGGERED (MoEngage has
            no resumable hold for ONE_TIME or broadcast types — the call is
            refused up-front rather than leaving an armed campaign). If the pause
            itself fails after retry, the response carries paused=false plus a
            warning that the campaign WILL ARM. Caveat (verified live): for
            EVENT/DEVICE/LOCATION_TRIGGERED campaigns not yet at start_time the pause
            is a no-op — the API returns success but the campaign stays Scheduled and
            arms at start_time anyway; the response carries a pause_warning saying so.
            To truly hold it, set start_time in the future. PERIODIC pauses correctly.

        Gotchas (validated live): tags are a closed catalog — unknown tags 400
        ("Wrong tag names"); reuse tags seen in search_campaigns. segmentation_details
        custom_segments/user_attributes filters must reference catalog-resolvable
        attributes (e.g. USER_ATTRIBUTE_UNIQUE_ID is NOT resolvable in campaign
        context even though the segments API accepts it).

        PERIODIC requirements (validated live 2026-08-10 — the server reveals
        these one 400 at a time; this tool now pre-validates or auto-supplies):
        delivery_controls is REQUIRED and must carry campaign_throttle_rpm
        (auto-supplied, default 100000 — it belongs there, NOT in
        scheduling_details); a top-level advanced block is REQUIRED for PUSH
        (auto-supplied); scheduling_details.delivery_type is REQUIRED from
        {ASAP, AT_FIXED_TIME, SEND_IN_USER_TIMEZONE, SEND_IN_BTS} (note: NOT
        "LATER"); periodic_details must carry sending_frequency (e.g. "DAILY")
        alongside repeat_frequency. user_timezone_details placement is
        delivery-type-ASYMMETRIC (verified live 2026-08-13): AT_FIXED_TIME
        creates REJECT it inside scheduling_details (auto-stripped with a
        warning; the server applies its own default), while SEND_IN_USER_TIMEZONE
        creates REQUIRE it inside scheduling_details (400 "Field is required"
        without it) — the top-level user_timezone_details param is merged into
        a scheduling_details dict override via setdefault, so either placement
        works. conversion_goal_details.attribution_window_in_hours is capped
        at 36 by the create endpoint (400 above; dashboard-configured campaigns
        can carry 72 — not reproducible via API). For multi-locale push content passed via
        campaign_content: content is keyed content.<Locale>.push.<platform>
        with the English block keyed literally "default" (a member of the
        locales array); locale keys must match the workspace's locale catalog
        exactly — catalogs can carry surprising variants (e.g. duplicate names
        distinguished only by a trailing underscore), so copy keys from a live
        localized campaign readback rather than guessing from display names.
        A basic_details.platform_specific_details
        .ios eligibility option is REQUIRED when campaign_content is overridden —
        flat ios_* eligibility params are folded in, defaulting to
        send_to_all_eligible_device. Valueless ios rich_media_type is
        auto-stripped (the create endpoint 400s on it; the server re-adds its
        own default after creation). Auto-fixes are reported in a
        create_warnings list on the success response.

        Flow localization recipe: to localize a LIVE flow push step (which
        update_campaign cannot touch), create a paused donor campaign here with
        the multi-locale campaign_content and a far-future start_time, then use
        the flow editor's "Import data from another campaign" on the step and
        republish — verified working 2026-08-10.

        Rate limit: 5 campaigns/min, 25/hr, 100/day.

        Returns: {success: true, campaign_id, dashboard_url[, paused]} on success
                 (a warning field appears if the API returned no recognizable id).
                 {success: false, error} on validation error.
                 {success: false, error, status_code, api_response} on API error.
        """
        from moengage_mcp.campaigns.tool_impl.create import create_campaign as _impl

        return _impl(
            channel=channel,
            campaign_delivery_type=campaign_delivery_type,
            created_by=created_by,
            campaign_name=campaign_name,
            subject=subject,
            sender_name=sender_name,
            from_address=from_address,
            reply_to_address=reply_to_address,
            html_content=html_content,
            template_id=template_id,
            preview_text=preview_text,
            cc_ids=cc_ids,
            bcc_ids=bcc_ids,
            custom_template_version=custom_template_version,
            attachments=attachments,
            platforms=platforms,
            push_title=push_title,
            push_message=push_message,
            android_notification_channel=android_notification_channel,
            android_default_click_action=android_default_click_action,
            android_default_click_action_value=android_default_click_action_value,
            android_image_url=android_image_url,
            android_input_gif_url=android_input_gif_url,
            android_key_value_pairs=android_key_value_pairs,
            android_buttons=android_buttons,
            android_advanced=android_advanced,
            android_push_content_override=android_push_content_override,
            android_summary=android_summary,
            android_push_amp_plus_enabled=android_push_amp_plus_enabled,
            android_template_type=android_template_type,
            android_custom_template_id=android_custom_template_id,
            android_custom_template_version=android_custom_template_version,
            android_timer=android_timer,
            android_template_backup=android_template_backup,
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
            ios_title=ios_title,
            ios_message=ios_message,
            ios_default_click_action=ios_default_click_action,
            ios_default_click_action_value=ios_default_click_action_value,
            ios_subtitle=ios_subtitle,
            ios_allow_bg_refresh=ios_allow_bg_refresh,
            ios_rich_media_type=ios_rich_media_type,
            ios_rich_media_value=ios_rich_media_value,
            ios_image_url=ios_image_url,
            ios_input_gif_url=ios_input_gif_url,
            ios_key_value_pairs=ios_key_value_pairs,
            ios_background_color_code=ios_background_color_code,
            ios_apply_background_color_in_text_editor=ios_apply_background_color_in_text_editor,
            ios_template_type=ios_template_type,
            ios_custom_template_id=ios_custom_template_id,
            ios_custom_template_version=ios_custom_template_version,
            ios_template_backup=ios_template_backup,
            ios_carousel_content=ios_carousel_content,
            ios_send_to_all_eligible_device=ios_send_to_all_eligible_device,
            ios_exclude_provisional=ios_exclude_provisional,
            ios_send_to_only_provisional=ios_send_to_only_provisional,
            ios_buttons=ios_buttons,
            ios_advanced=ios_advanced,
            ios_push_content_override=ios_push_content_override,
            web_redirect_url=web_redirect_url,
            web_image_url=web_image_url,
            web_auto_dismiss_notification=web_auto_dismiss_notification,
            web_buttons=web_buttons,
            web_advanced=web_advanced,
            web_icon_image_type=web_icon_image_type,
            web_icon_url=web_icon_url,
            web_push_content_override=web_push_content_override,
            content_type=content_type,
            subscription_category=subscription_category,
            tags=tags,
            team=team,
            business_event=business_event,
            send_to_triggered_platform_only=send_to_triggered_platform_only,
            broadcast_live_activity_id=broadcast_live_activity_id,
            geofences=geofences,
            scheduling_delivery_type=scheduling_delivery_type,
            start_time=start_time,
            end_time=end_time,
            periodic_details=periodic_details,
            bts_details=bts_details,
            user_timezone_details=user_timezone_details,
            connector_type=connector_type,
            connector_name=connector_name,
            is_all_user_campaign=is_all_user_campaign,
            custom_segment_id=custom_segment_id,
            utm_source=utm_source,
            utm_medium=utm_medium,
            utm_campaign=utm_campaign,
            utm_term=utm_term,
            utm_content=utm_content,
            utm_custom=utm_custom,
            basic_details=basic_details,
            campaign_content=campaign_content,
            scheduling_details=scheduling_details,
            segmentation_details=segmentation_details,
            connector=connector,
            trigger_condition=trigger_condition,
            delivery_controls=delivery_controls,
            conversion_goal_details=conversion_goal_details,
            control_group_details=control_group_details,
            utm_params=utm_params,
            advanced=advanced,
            campaign_audience_limit=campaign_audience_limit,
            locales=locales,
            variation_details=variation_details,
            create_paused=create_paused,
        )

    @mcp.tool()
    def search_campaigns(
        channels: Optional[List[str]] = None,
        delivery_type: Optional[List[str]] = None,
        status: Optional[List[str]] = None,
        created_by: Optional[List[str]] = None,
        created_date_from: Optional[str] = None,
        created_date_to: Optional[str] = None,
        campaign_id: Optional[str] = None,
        name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        page: int = 1,
        limit: int = 10,
        include_child_campaigns: bool = False,
        include_archive_campaigns: bool = False,
        include_content: bool = False,
        summary: bool = False,
    ) -> dict:
        """Search MoEngage campaigns with optional filters and pagination.

        All filters combine with AND logic — all provided filters must match.
        Zero results is not an error: returns {success: true, campaigns: [], has_more: false}.

        channels: List of channels to filter by (e.g. ["EMAIL", "PUSH", "SMS"])
        delivery_type: List of delivery types (ONE_TIME, PERIODIC, EVENT_TRIGGERED,
            BUSINESS_EVENT_TRIGGERED, DEVICE_TRIGGERED, LOCATION_TRIGGERED, BROADCAST_LIVE_ACTIVITY)
        status: List of statuses (ACTIVE, SCHEDULED, PAUSED, SENT, STOPPED).
            "ARCHIVED" is NOT accepted here (400, verified live 2026-07-26) —
            archived campaigns are reached only via include_archive_campaigns.
        created_by: List of creator email addresses
        created_date_from: ISO date string for range start (required with created_date_to)
        created_date_to: ISO date string for range end (required with created_date_from)
        campaign_id: Filter by specific campaign ID (regular filter, not a direct lookup).
            ⚠ Archived campaigns are invisible to EVERY filter — including this
            one — unless include_archive_campaigns=true, and their campaign_status
            retains the last pre-archive value (e.g. "Paused"; there is no
            "Archived" status value). So an empty result may mean archived, not
            deleted, and a "Paused" status alone cannot tell you whether the
            campaign is resumable.
        name: Substring match on campaign name (case-insensitive)
        tags: List of tags to filter by
        page: Page number, starting at 1 (default: 1)
        limit: Results per page, 1–15 (default: 10)
        include_child_campaigns: Include child campaign executions in results (default: false)
        include_archive_campaigns: Include archived campaigns in results (default: false)
        include_content: Include full per-channel content in results (default: false).
            By default heavy content is collapsed to keep responses compact: email
            html_content (10-20KB per campaign) becomes a html_content_bytes size metric,
            and multi-locale PUSH content keeps only the `default` locale block — the
            other locales are dropped and reported via variations_stripped (count),
            locales_stripped (names), and content_kept_locale. Set true to keep every
            locale and the raw HTML.
        summary: Return a compact per-campaign projection instead of the full object
            (default false). Keeps identity + lifecycle (campaign_id, campaign_name, channel,
            campaign_delivery_type, campaign_status, tags, created_by/at, sent_time) plus a
            one-line segment_summary / trigger_summary — the distinct attribute and action
            names the targeting references — and drops content and the full
            segmentation/trigger trees. Use this for listing/discovery across many campaigns:
            a 15-result page stays well under the response token cap, whereas the full-object
            default frequently overflows it. When you need the complete targeting tree for a
            campaign, call again with summary=false. Takes precedence over include_content.

        Date range: created_date_from and created_date_to must both be provided together.

        Rate limit: 5/min, 25/hr, 100/day.

        Pagination: page (1-indexed) + limit (max 15). has_more is heuristic
        (count == limit) — may false-positive on exact multiples of limit.

        Note: Returns full raw campaign objects from the API (minus collapsed content
        unless include_content=true — see include_content above). Additional fields beyond the basics include: flow_id,
        flow_name, parent_id, basic_details.name, basic_details.tags, scheduling_details.

        Canonical aliases for parity with get_campaign_meta are added to every result:
        campaign_name (= basic_details.name), campaign_status (= status),
        parent_campaign_id (= parent_id). Originals are kept.

        ⚠ campaign_status can be STALE for API-created EVENT_TRIGGERED campaigns
        (verified live 2026-07-20): the API serves the stored campaign-doc status,
        which is not rewritten when the campaign arms at start_time — it can read
        "Scheduled" for days while the campaign is actually live (the dashboard,
        which derives status at render time, shows Active). Do NOT diagnose
        triggered-campaign lifecycle from this field; verify in the dashboard.

        ⚠ Flow push steps: their LOCALES are INVISIBLE here (verified live
        2026-08-10) — a flow step with 8 locale tabs live in the flow editor
        still returns campaign_content.locales: [] and default-only content.
        Locale state on flow steps lives in the flow layer, not the campaign
        document, so an empty locales array on a flow-node campaign proves
        nothing either way. Verify flow-step localization in the flow editor or
        via per-delivery locale codes in a data export, never from this API.
        Also: flow-node campaigns may not match tag/status filter combinations
        even with include_child_campaigns=true (observed live: tags+status
        search returned zero for flow nodes that campaign_id lookup finds) —
        prefer campaign_id or name lookups for flow nodes.

        Returns: {success: true, campaigns: [full_campaign_object], page, limit, has_more}
                 {success: false, error, status_code, api_response} on API error.
        """
        from moengage_mcp.campaigns.tool_impl.search import search_campaigns as _impl

        return _impl(
            channels=channels,
            delivery_type=delivery_type,
            status=status,
            created_by=created_by,
            created_date_from=created_date_from,
            created_date_to=created_date_to,
            campaign_id=campaign_id,
            name=name,
            tags=tags,
            page=page,
            limit=limit,
            include_child_campaigns=include_child_campaigns,
            include_archive_campaigns=include_archive_campaigns,
            include_content=include_content,
            summary=summary,
        )

    @mcp.tool()
    def get_campaign_meta(
        campaign_id: Optional[str] = None,
        channels: Optional[List[str]] = None,
        delivery_type: Optional[List[str]] = None,
        status: Optional[List[str]] = None,
        created_by: Optional[List[str]] = None,
        created_date_from: Optional[str] = None,
        created_date_to: Optional[str] = None,
        name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        page: int = 1,
        limit: int = 10,
        include_child_campaigns: bool = False,
        include_archive_campaigns: bool = False,
    ) -> dict:
        """Get detailed campaign metadata including reachability_details for scheduled campaigns.

        Accepts the same filters as search_campaigns. Returns the full campaign object
        from MoEngage — no field curation. reachability_details (count + last_updated_time)
        is only populated for scheduled campaigns (one-time, business event-triggered, and
        event-triggered delivery types). Absent for periodic, active, or other non-scheduled
        campaigns. Reachability is calculated once daily and cached for 24 hours.

        Supported channels: EMAIL, PUSH, SMS, WHATSAPP, FACEBOOK, GOOGLE ADS, CONNECTORS
        Supported delivery_type: ONE_TIME, PERIODIC, EVENT_TRIGGERED, BUSINESS_TRIGGERED
        Supported status: SCHEDULED, ACTIVE, PAUSED, SENT, STOPPED, RETIRED, ARCHIVED
            (⚠ the ARCHIVED value is unverified for this endpoint — its sibling
            search endpoint 400s on it, verified live 2026-07-26)

        created_date_from and created_date_to must both be provided together (ISO 8601 dates).
        include_child_campaigns: Include child campaigns (flow nodes and periodic children).
          When true, use flow_id, flow_name, or parent_campaign_id in the response to
          identify parent-child relationships. Periodic parent campaigns include total_child_campaigns.

        When campaign_id is provided and no campaign is found:
        {success: false, error: "Campaign not found", campaign_id: "<id>"}
        ⚠ "Campaign not found" may mean ARCHIVED, not deleted — archived
        campaigns are invisible by default (they also retain their pre-archive
        campaign_status; there is no "Archived" value). Before concluding a
        campaign is gone, retry with include_archive_campaigns=true.

        Rate limit: 5/min, 25/hr, 100/day.

        Pagination: page (1-indexed) + limit (max 15). has_more is heuristic
        (count == limit) — may false-positive on exact multiples of limit.

        Additional fields in response: campaign_team, platform array, among others.

        Field names here (campaign_name, campaign_status, parent_campaign_id) are the
        canonical shape — search_campaigns results carry the same names as added aliases.

        ⚠ campaign_status can be STALE for API-created EVENT_TRIGGERED campaigns
        (verified live 2026-07-20): it reflects the stored campaign-doc status, which
        is not rewritten at arming — a live triggered campaign can read "Scheduled"
        for days (dashboard shows Active). Verify lifecycle in the dashboard.

        Returns: {success: true, campaigns: [full_campaign_object], page, limit, has_more}
                 Each campaign may include: total_child_campaigns (periodic parents),
                 parent_campaign_id (child campaigns), reachability_details (scheduled only).
                 {success: false, error: "Campaign not found", campaign_id} if id lookup finds nothing.
                 {success: false, error, status_code, api_response} on API error.
        """
        from moengage_mcp.campaigns.tool_impl.meta import get_campaign_meta as _impl

        return _impl(
            campaign_id=campaign_id,
            channels=channels,
            delivery_type=delivery_type,
            status=status,
            created_by=created_by,
            created_date_from=created_date_from,
            created_date_to=created_date_to,
            name=name,
            tags=tags,
            page=page,
            limit=limit,
            include_child_campaigns=include_child_campaigns,
            include_archive_campaigns=include_archive_campaigns,
        )

    @mcp.tool()
    def get_child_executions(
        parent_campaign_id: str,
        page: int = 1,
        limit: int = 15,
    ) -> dict:
        """Get child executions for a periodic or business-event-triggered campaign.

        Returns a curated list of executions with sent_time, status, and campaign_id
        per execution, plus total_instances (total count across all pages).
        Sort: most recent sent_time first.

        Note: this endpoint only works for PERIODIC and BUSINESS_EVENT_TRIGGERED
        parent campaigns. Calling it on a ONE_TIME campaign returns no results.

        parent_campaign_id: The ID of the parent periodic or business-event-triggered campaign.
          Any version ID is accepted — automatically resolved to the latest version.
        page: Page number, starting at 1 (default: 1)
        limit: Results per page, max 15 (default: 15)

        Supported channels: Email and Push only.

        Rate limit: not explicitly documented.

        Pagination: page (1-indexed) + limit (max 15). has_more uses total_instances
        when available; None when total_instances is missing (unknown).

        Returns: {success: true, executions: [{campaign_id, dashboard_url,
                  sent_time, status}], total_instances: N, page, limit, has_more,
                  parent_campaign_id, parent_dashboard_url}
                 Status values are mixed-case: Sent, Sending, Scheduled, Failed.
                 {success: false, error, status_code, api_response} on API error.
        """
        from moengage_mcp.campaigns.tool_impl.child_executions import get_child_executions as _impl

        return _impl(
            parent_campaign_id=parent_campaign_id,
            page=page,
            limit=limit,
        )

    @mcp.tool()
    def update_campaign(
        campaign_id: str,
        updated_by: str,
        channel: str,
        campaign_status: Optional[str] = None,
        campaign_delivery_type: Optional[str] = None,
        # --- EMAIL CONTENT ---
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
        # --- PUSH CONTENT ---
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
        # --- BASIC DETAILS ---
        campaign_name: Optional[str] = None,
        content_type: Optional[str] = None,
        subscription_category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        team: Optional[str] = None,
        business_event: Optional[str] = None,
        send_to_triggered_platform_only: Optional[bool] = None,
        broadcast_live_activity_id: Optional[str] = None,
        geofences: Optional[dict] = None,
        # --- SCHEDULING ---
        scheduling_delivery_type: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        periodic_details: Optional[dict] = None,
        bts_details: Optional[dict] = None,
        user_timezone_details: Optional[dict] = None,
        # --- CONNECTOR ---
        connector_type: Optional[str] = None,
        connector_name: Optional[str] = None,
        # --- SEGMENTATION SHORTCUTS ---
        is_all_user_campaign: Optional[bool] = None,
        custom_segment_id: Optional[str] = None,
        # --- UTM ---
        utm_source: Optional[str] = None,
        utm_medium: Optional[str] = None,
        utm_campaign: Optional[str] = None,
        utm_term: Optional[str] = None,
        utm_content: Optional[str] = None,
        utm_custom: Optional[str] = None,
        # --- DICT OVERRIDES ---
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
        """Update an existing campaign using PATCH semantics — only provided fields are sent.

        All flat params are optional. Only sub-objects where at least one param is set are
        included in the PATCH payload. Dict overrides replace auto-built sub-objects.

        PUSH content updates are FETCH-MERGE: the stored campaign is fetched first and
        flat params are overlaid on it, so passing e.g. only ios_default_click_action_value
        changes just that field — title, message, notification channel, advanced blocks,
        campaign name and tags are all preserved from the stored campaign, and the stored
        ios rich_media landmine (see below) is defused automatically. platforms/push_title/
        push_message are only required when the stored campaign cannot be fetched or the
        params cannot be merged onto it (e.g. they reference a platform the campaign has
        no content for). Multi-locale campaigns are refused outright for flat-param
        content updates (a single-locale rebuild would wipe the other locales) — pass a
        full campaign_content override carrying every locale. A push content update costs
        one extra search API call. A basic_details dict override still wins key-by-key
        over the merged base.

        PATCH semantics: When providing a dict override like campaign_content, include ALL
        fields you want to keep — the API replaces the entire sub-object, not deep merge.

        Status restrictions (validated locally before API call):
          - STOPPED / ARCHIVED: All updates rejected.
          - ACTIVE: trigger_condition, segmentation_details, conversion_goal_details,
            scheduling_details.delivery_type, scheduling_details.start_time blocked.
          - SCHEDULED: scheduling_details.delivery_type blocked.
          - ⚠ PAUSED does NOT restore editability (verified live 2026-07-20): once a
            campaign has passed its start_time, the API rejects segmentation_details /
            trigger_condition / conversion_goal_details in ANY state with 400
            "['<field>'] are not expected in this request".
          - ⚠ Sharper rule (verified live 2026-08-13): the audience locks at the
            FIRST RESUME, not at start_time — a create_paused campaign that was
            resumed once and re-paused BEFORE its nominal start_time (zero runs)
            already gets segmentation_details rejected. Editable states are
            exactly: pre-start Scheduled, or created-paused-and-NEVER-resumed.
            The never-resumed window is what makes self-referential audience
            filters possible (e.g. a "stop after N sends" exclusion keyed on
            moe_c_pid = the campaign's own id): create_paused -> update
            segmentation_details -> resume, all before the first resume.
            To retarget a campaign that has ever been resumed: dashboard
            Campaign Versioning (no API surface), or create a replacement and
            park the old one (rename + leave paused).
          - Renaming a MULTI-LOCALE campaign via API needs a full basic_details
            override (name + tags + platforms + platform_specific_details — the
            flat campaign_name/platforms params alone 400 with "At least one
            platform must be specified") AND the full multi-locale
            campaign_content override (the fetch-merge path refuses flat-param
            updates on multi-locale content).
          - ⚠ FLOW PUSH STEPS are never updatable once the flow is live (verified
            live 2026-08-10): they are ONE_TIME campaigns, and the API rejects any
            update past start_time with 400 "Updation of only one time scheduled
            campaign is allowed". The fetch-merge path refuses pre-flight when the
            stored campaign carries a flow_id; campaign_content-override calls get
            the server 400 with a hint. Working alternative for content/locale
            changes on a flow step: create a paused donor campaign with the
            desired campaign_content (far-future start_time + create_paused),
            then use the flow editor's "Import data from another campaign" on the
            step and republish.

        Validator behaviors (verified live — the API validates each provided
        sub-object wholesale, sequentially, not just the field you changed):
          - rich_media landmine: API-created push campaigns are STORED with ios
            rich_media_type="Image" and no rich_media_value (MoEngage server-side
            default) — any later update 500s ('rich_media_value' KeyError). The
            fetch-merge path drops the valueless rich_media_type automatically;
            only campaign_content overrides need to handle it manually (omit
            rich_media_type from ios basic_details; empty rich_media_value →
            400 "mandatory when rich_media_type is passed").
          - basic_details.team is delivery-type-dependent: EVENT_TRIGGERED updates
            require it present (empty string OK); PERIODIC updates reject the key
            outright (400 "['team'] are not expected"). The fetch-merge path drops
            it for PERIODIC automatically; drop it yourself in overrides.
          - Any push-content param auto-attaches basic_details, which the API then
            requires to be complete (name, platforms, platform_specific_details —
            and tags, or they are silently WIPED). The fetch-merge path resends
            the stored basic_details wholesale; when it is unavailable, pass
            campaign_name plus a full basic_details override yourself.
          - delivery_controls.campaign_throttle_rpm is REJECTED for EVENT_TRIGGERED but
            MANDATORY for PERIODIC. Readbacks of live EVENT_TRIGGERED campaigns may
            still SHOW a campaign_throttle_rpm value (server-populated) — do not copy
            it back into create/update payloads.
          - delivery_controls.minimum_delay_between_two_notification_in_hour is
            event/device-triggered-only (reject elsewhere).
          - custom_segment_id is resolved to {id, name} via the Segments Data API; if
            resolution fails, pass a full segmentation_details override with both.

        --- REQUIRED ---
        campaign_id: Campaign to update.
        updated_by: Updater email address (must contain @).
        channel: EMAIL or PUSH.

        --- STATUS CONTEXT ---
        campaign_status: Current status — drives restriction validation.
        campaign_delivery_type: e.g. EVENT_TRIGGERED — drives cache_warning.

        --- EMAIL CONTENT (sends campaign_content when any email param set) ---
        subject: Email subject line.
        sender_name: Display name for sender.
        from_address: Sending email address.
        reply_to_address: Reply-to address.
        html_content: Raw HTML body (mutually exclusive with template_id).
        template_id: Saved template ID (mutually exclusive with html_content).
        preview_text: Email preheader text.
        cc_ids: CC email addresses list.
        bcc_ids: BCC email addresses list.
        custom_template_version: Template version number override.
        attachments: List of attachment dicts.

        --- PUSH CONTENT (sends campaign_content when any push param set;
            fetch-merged over the stored campaign, so pass only what changes) ---
        platforms: Target platforms list — ANDROID, IOS, WEB (default: stored platforms).
        push_title: Notification title (default: stored title).
        push_message: Notification body (default: stored message).
        android_notification_channel: Android channel ID (default: stored channel;
            note channel names are workspace-defined — an unknown name → 400
            "Notification channel is not present in db").
        android_default_click_action: Click action type (default: "DEEPLINKING").
        android_default_click_action_value: Deep link URL.
        android_image_url: Android notification image URL.
        android_input_gif_url: Android notification GIF URL.
        android_key_value_pairs: Custom key-value pairs.
        android_buttons: Android push action buttons list.
        android_advanced: Android advanced options dict.
        android_push_content_override: Replaces auto-built Android content block.
        android_summary: Android notification summary text.
        android_push_amp_plus_enabled: Enable Push Amplification Plus.
        android_template_type: BASIC, STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL,
          IMAGE_BANNER_WITH_TEXT, TIMER, TIMER_WITH_PROGRESS_BAR, or Custom.
        android_custom_template_id: Custom template ID.
        android_custom_template_version: Custom template version.
        android_timer: Timer config dict.
        android_template_backup: Fallback template dict.
        android_carousel_content: Carousel content dict.
        android_background_color_code: Hex color for notification background.
        android_app_name_color_code: Hex color for app name text.
        android_notification_control_color: LIGHT or DARK.
        android_include_app_name_and_time: Show app name and time.
        android_include_title_and_message: Show title and message.
        android_apply_background_color_in_text_editor: Apply bg color in editor.
        android_image_scaling: FIT_INSIDE_IMAGE_CONTAINER or FILL_IMAGE_CONTAINER.
        android_banner_image_url: Banner image URL.
        android_collapsed_push_notification: Collapsed push style.
        ios_title: iOS title (falls back to push_title).
        ios_message: iOS message (falls back to push_message).
        ios_default_click_action: iOS click action type.
        ios_default_click_action_value: iOS click action URL.
        ios_subtitle: iOS notification subtitle.
        ios_allow_bg_refresh: Allow background refresh.
        ios_rich_media_type: IMAGE, VIDEO, AUDIO, or GIF.
        ios_rich_media_value: Rich media URL value.
        ios_image_url: iOS notification image URL.
        ios_input_gif_url: iOS notification GIF URL.
        ios_key_value_pairs: Custom key-value pairs for iOS.
        ios_background_color_code: Hex color for notification background.
        ios_apply_background_color_in_text_editor: Apply bg color in editor.
        ios_template_type: BASIC, STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL, or Custom.
        ios_custom_template_id: Custom template ID.
        ios_custom_template_version: Custom template version.
        ios_template_backup: Fallback template dict.
        ios_carousel_content: Carousel content dict.
        ios_send_to_all_eligible_device: Send to all eligible iOS devices.
        ios_exclude_provisional: Exclude provisional push devices.
        ios_send_to_only_provisional: Send only to provisional.
        ios_buttons: iOS push action buttons list.
        ios_advanced: iOS advanced options dict.
        ios_push_content_override: Replaces auto-built iOS content block.
        web_redirect_url: Web push redirect URL.
        web_image_url: Web push notification image URL.
        web_auto_dismiss_notification: Auto-dismiss web notification.
        web_buttons: Web push action buttons list.
        web_advanced: Web advanced options dict.
        web_icon_image_type: DEFAULT or ICON_URL.
        web_icon_url: Custom icon URL for web push.
        web_push_content_override: Replaces auto-built Web content block.

        --- BASIC DETAILS (sends basic_details when any param set) ---
        campaign_name: New campaign name.
        content_type: PROMOTIONAL or TRANSACTIONAL (EMAIL only).
        subscription_category: Subscription category (EMAIL PROMOTIONAL only).
        tags: Campaign tags list (replaces existing tags).
        team: Team name.
        business_event: Business event name.
        send_to_triggered_platform_only: Send only to triggering platform (PUSH).
        broadcast_live_activity_id: Live Activity broadcast ID (PUSH iOS).
        geofences: Geofence config dict (PUSH LOCATION_TRIGGERED).

        --- SCHEDULING (sends scheduling_details when any param set) ---
        scheduling_delivery_type: AT_FIXED_TIME, ASAP, SEND_IN_BTS, SEND_IN_USER_TIMEZONE.
        start_time: ISO 8601 start datetime. Blocked for ACTIVE campaigns. On update,
            changing start_time REQUIRES expiry_time in the same scheduling_details
            (API 400 "expiry_time value is required" otherwise) — pass end_time alongside
            start_time, or a scheduling_details override carrying both start_time and
            expiry_time.
        end_time: ISO 8601 expiry datetime. On update it is emitted as expiry_time
            (mandatory whenever start_time is being changed).
        periodic_details: Periodic scheduling config dict.
        bts_details: Best-time-to-send config dict.
        user_timezone_details: User timezone config dict.

        --- CONNECTOR ---
        connector_type: Email service provider.
        connector_name: Connector config name.

        --- SEGMENTATION SHORTCUTS ---
        is_all_user_campaign: Target all users.
        custom_segment_id: Target a specific segment.

        --- UTM ---
        utm_source, utm_medium, utm_campaign, utm_term, utm_content, utm_custom.

        --- DICT OVERRIDES ---
        basic_details: Full basic_details dict.
        campaign_content: Full campaign_content dict.
        scheduling_details: Full scheduling_details dict.
        segmentation_details: Full segmentation_details dict. Blocked for ACTIVE.
        connector: Full connector dict.
        trigger_condition: Full trigger_condition dict. Blocked for ACTIVE.
        delivery_controls: Full delivery_controls dict.
        conversion_goal_details: Full conversion_goal_details dict. Blocked for ACTIVE.
        control_group_details: Full control_group_details dict.
        utm_params: Full UTM params dict.
        advanced: Full advanced dict (PUSH only).
        locales: Locale configuration for A/B testing.
        variation_details: Variation metadata for A/B testing.

        Rate limit: 5/min, 25/hr, 100/day.

        Returns: {success: true, campaign_id, dashboard_url} on success.
                 (+ cache_warning if EVENT_TRIGGERED with content changes)
                 {success: false, error, campaign_id} on status restriction.
                 {success: false, error, status_code, api_response} on API error.
        """
        from moengage_mcp.campaigns.tool_impl.update import update_campaign as _impl

        return _impl(
            campaign_id=campaign_id,
            updated_by=updated_by,
            channel=channel,
            campaign_status=campaign_status,
            campaign_delivery_type=campaign_delivery_type,
            subject=subject,
            sender_name=sender_name,
            from_address=from_address,
            reply_to_address=reply_to_address,
            html_content=html_content,
            template_id=template_id,
            preview_text=preview_text,
            cc_ids=cc_ids,
            bcc_ids=bcc_ids,
            custom_template_version=custom_template_version,
            attachments=attachments,
            platforms=platforms,
            push_title=push_title,
            push_message=push_message,
            android_notification_channel=android_notification_channel,
            android_default_click_action=android_default_click_action,
            android_default_click_action_value=android_default_click_action_value,
            android_image_url=android_image_url,
            android_input_gif_url=android_input_gif_url,
            android_key_value_pairs=android_key_value_pairs,
            android_buttons=android_buttons,
            android_advanced=android_advanced,
            android_push_content_override=android_push_content_override,
            android_summary=android_summary,
            android_push_amp_plus_enabled=android_push_amp_plus_enabled,
            android_template_type=android_template_type,
            android_custom_template_id=android_custom_template_id,
            android_custom_template_version=android_custom_template_version,
            android_timer=android_timer,
            android_template_backup=android_template_backup,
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
            ios_title=ios_title,
            ios_message=ios_message,
            ios_default_click_action=ios_default_click_action,
            ios_default_click_action_value=ios_default_click_action_value,
            ios_subtitle=ios_subtitle,
            ios_allow_bg_refresh=ios_allow_bg_refresh,
            ios_rich_media_type=ios_rich_media_type,
            ios_rich_media_value=ios_rich_media_value,
            ios_image_url=ios_image_url,
            ios_input_gif_url=ios_input_gif_url,
            ios_key_value_pairs=ios_key_value_pairs,
            ios_background_color_code=ios_background_color_code,
            ios_apply_background_color_in_text_editor=ios_apply_background_color_in_text_editor,
            ios_template_type=ios_template_type,
            ios_custom_template_id=ios_custom_template_id,
            ios_custom_template_version=ios_custom_template_version,
            ios_template_backup=ios_template_backup,
            ios_carousel_content=ios_carousel_content,
            ios_send_to_all_eligible_device=ios_send_to_all_eligible_device,
            ios_exclude_provisional=ios_exclude_provisional,
            ios_send_to_only_provisional=ios_send_to_only_provisional,
            ios_buttons=ios_buttons,
            ios_advanced=ios_advanced,
            ios_push_content_override=ios_push_content_override,
            web_redirect_url=web_redirect_url,
            web_image_url=web_image_url,
            web_auto_dismiss_notification=web_auto_dismiss_notification,
            web_buttons=web_buttons,
            web_advanced=web_advanced,
            web_icon_image_type=web_icon_image_type,
            web_icon_url=web_icon_url,
            web_push_content_override=web_push_content_override,
            campaign_name=campaign_name,
            content_type=content_type,
            subscription_category=subscription_category,
            tags=tags,
            team=team,
            business_event=business_event,
            send_to_triggered_platform_only=send_to_triggered_platform_only,
            broadcast_live_activity_id=broadcast_live_activity_id,
            geofences=geofences,
            scheduling_delivery_type=scheduling_delivery_type,
            start_time=start_time,
            end_time=end_time,
            periodic_details=periodic_details,
            bts_details=bts_details,
            user_timezone_details=user_timezone_details,
            connector_type=connector_type,
            connector_name=connector_name,
            is_all_user_campaign=is_all_user_campaign,
            custom_segment_id=custom_segment_id,
            utm_source=utm_source,
            utm_medium=utm_medium,
            utm_campaign=utm_campaign,
            utm_term=utm_term,
            utm_content=utm_content,
            utm_custom=utm_custom,
            basic_details=basic_details,
            campaign_content=campaign_content,
            scheduling_details=scheduling_details,
            segmentation_details=segmentation_details,
            connector=connector,
            trigger_condition=trigger_condition,
            delivery_controls=delivery_controls,
            conversion_goal_details=conversion_goal_details,
            control_group_details=control_group_details,
            utm_params=utm_params,
            advanced=advanced,
            locales=locales,
            variation_details=variation_details,
        )

    @mcp.tool()
    def change_campaign_status(
        action: str,
        campaign_ids: List[str],
    ) -> dict:
        """Change the lifecycle state of 1-10 campaigns.

        action: STOP, PAUSE, or RESUME.
        campaign_ids: List of 1-10 campaign IDs to update.

        STOP: Only valid for ONE_TIME campaigns in SCHEDULED state. Fails if the campaign
              is already Active or has passed that state.
        PAUSE/RESUME: Valid for Email and Push campaigns with delivery types PERIODIC,
                      EVENT_TRIGGERED, DEVICE_TRIGGERED, or LOCATION_TRIGGERED.
              PAUSE caveat (verified live): for EVENT/DEVICE/LOCATION_TRIGGERED
              campaigns that have not reached start_time, PAUSE returns success but does
              NOT take effect — the campaign stays Scheduled and arms at start_time
              anyway. To hold one, move start_time into the future via update_campaign.
              PERIODIC pauses correctly pre-start. POST-start, event-triggered
              campaigns pause normally and reversibly (verified live 2026-07-26) —
              the no-op is strictly a pre-start behavior.
              ⚠ PAUSE stops NEW enrollments/runs but does NOT cancel deliveries
              already in flight: a paused periodic campaign was observed
              dispatching a queued send ~8h after the pause (verified live
              2026-07-26). Whether users already inside an event-triggered delay
              window still receive their pending send after a pause is UNVERIFIED
              — assume they might, and verify delivery logs after pausing a
              campaign with long trigger delays.

        Only campaigns created via the API can have their status changed.

        Rate limit: 5/min, 25/hr, 100/day.

        Processes all IDs in a single API call. Returns per-campaign result list.
        Returns: {success: true, results: [{campaign_id, success: true, dashboard_url}]} on full success.
                 {success: false, error: "All N campaign(s) failed: <msg>",
                  results: [{campaign_id, success: false, error}], api_response} on API failure.
                 {success: false, error: "<validation msg>"} on input validation failure.
        """
        from moengage_mcp.campaigns.tool_impl.change_status import change_campaign_status as _impl

        return _impl(
            action=action,
            campaign_ids=campaign_ids,
        )

    @mcp.tool()
    def test_campaign(
        channel: str,
        campaign_name: str,
        user_attributes: List[dict],
        # Email-specific (required for EMAIL channel — validated in impl)
        subject: Optional[str] = None,
        sender_name: Optional[str] = None,
        from_address: Optional[str] = None,
        reply_to_address: Optional[str] = None,
        connector_type: Optional[str] = None,
        connector_name: Optional[str] = None,
        email_content_type: Optional[str] = None,
        html_content: Optional[str] = None,
        template_id: Optional[str] = None,
        subscription_category: Optional[str] = None,
        preview_text: Optional[str] = None,
        # Email additional optional
        utm_params: Optional[dict] = None,
        cc_ids: Optional[List[str]] = None,
        bcc_ids: Optional[List[str]] = None,
        custom_template_version: Optional[int] = None,
        attachments: Optional[List[dict]] = None,
        # Push-specific (required for PUSH channel — validated in impl)
        platforms: Optional[List[str]] = None,
        push_title: Optional[str] = None,
        push_message: Optional[str] = None,
        android_notification_channel: Optional[str] = None,
        android_default_click_action: Optional[str] = None,
        android_default_click_action_value: Optional[str] = None,
        # Android additional optional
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
        # iOS-specific optional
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
        # Web-specific optional
        web_redirect_url: Optional[str] = None,
        web_image_url: Optional[str] = None,
        web_auto_dismiss_notification: Optional[bool] = None,
        web_buttons: Optional[List[dict]] = None,
        web_advanced: Optional[dict] = None,
        web_icon_image_type: Optional[str] = None,
        web_icon_url: Optional[str] = None,
        web_push_content_override: Optional[dict] = None,
        # Shared optional
        tags: Optional[List[str]] = None,
        team: Optional[str] = None,
        business_event: Optional[str] = None,
        send_to_triggered_platform_only: Optional[bool] = None,
        broadcast_live_activity_id: Optional[str] = None,
        geofences: Optional[dict] = None,
        locales: Optional[List[str]] = None,
        variation_details: Optional[dict] = None,
        personalization_details: Optional[dict] = None,
        identifier_type: Optional[str] = None,
        locale_name: Optional[str] = None,
        variation: Optional[str] = None,
        campaign_content_override: Optional[dict] = None,
    ) -> dict:
        """Send a test Email or Push campaign to specific recipients.

        channel: EMAIL or PUSH.
        campaign_name: Name for the test campaign.
        user_attributes: List of dicts identifying recipients. Each dict has one key-value pair.
          EMAIL examples: [{"email_id": "alice@example.com"}, {"email_id": "bob@example.com"}]
          PUSH examples: [{"customer_id": "uid-123"}, {"push_token": "tok-abc"}]
          Maximum 10 recipients for EMAIL test campaigns.

        Required for EMAIL: from_address, and either html_content or template_id.
        subject is required unless template_id is provided.
        Required for PUSH: platforms (list of ANDROID/IOS/WEB), push_title, push_message.

        Only campaigns created via the MoEngage API can be tested (dashboard-created campaigns
        will be rejected by MoEngage with an appropriate error).

        --- EMAIL PARAMS ---
        subject: Email subject line (required unless template_id is provided).
        sender_name: Display name for the sender (defaults to campaign_name).
        from_address: Sending email address (required).
        reply_to_address: Reply-to address (defaults to from_address).
        connector_type: Email connector type (defaults to "AMAZON_SES").
        connector_name: Connector config name (defaults to "default").
        email_content_type: PROMOTIONAL or TRANSACTIONAL (default: PROMOTIONAL).
        html_content: Raw HTML body (mutually exclusive with template_id).
        template_id: Saved template ID (mutually exclusive with html_content).
        subscription_category: Required for PROMOTIONAL emails.
        preview_text: Preheader text shown in inbox previews.
        utm_params: UTM tracking parameters dict (injected at payload top level).
        cc_ids: CC email addresses list.
        bcc_ids: BCC email addresses list.
        custom_template_version: Template version number override.
        attachments: List of attachment dicts.

        --- PUSH PARAMS ---
        platforms: Target platforms — list of ANDROID, IOS, WEB (required).
        push_title: Notification title (required).
        push_message: Notification body (required).
        android_notification_channel: Android channel ID (default: "default").
        android_default_click_action: Android click action (default: "DEEPLINKING").
        android_default_click_action_value: Deep link URL for DEEPLINKING.
        android_image_url: Android notification image URL.
        android_input_gif_url: Android notification GIF URL.
        android_key_value_pairs: Custom key-value pairs for Android.
        android_buttons: Android push action buttons list.
        android_advanced: Android advanced options dict.
        android_push_content_override: Replaces auto-built Android content block entirely.
          Flat android_* params are ignored when this is provided.
        android_summary: Android notification summary text.
        android_push_amp_plus_enabled: Enable Push Amplification Plus for Android (default: False).
        android_template_type: Android template type — BASIC, STYLIZED_BASIC,
          SIMPLE_IMAGE_CAROUSEL, IMAGE_BANNER_WITH_TEXT, TIMER, TIMER_WITH_PROGRESS_BAR,
          or Custom (default: "BASIC").
        android_custom_template_id: Custom template ID (used with Custom template_type).
        android_custom_template_version: Custom template version.
        android_timer: Timer configuration dict for countdown notifications.
        android_template_backup: Fallback template dict for custom templates.
        android_carousel_content: Carousel content dict for carousel notifications.
        android_background_color_code: Hex color for notification background
          (STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL, IMAGE_BANNER_WITH_TEXT).
        android_app_name_color_code: Hex color for app name text
          (STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL, IMAGE_BANNER_WITH_TEXT).
        android_notification_control_color: LIGHT or DARK control color
          (STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL, IMAGE_BANNER_WITH_TEXT).
        android_include_app_name_and_time: Show app name and time (IMAGE_BANNER_WITH_TEXT).
        android_include_title_and_message: Show title and message (IMAGE_BANNER_WITH_TEXT).
        android_apply_background_color_in_text_editor: Apply background color in text editor
          (STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL, IMAGE_BANNER_WITH_TEXT).
        android_image_scaling: FIT_INSIDE_IMAGE_CONTAINER or FILL_IMAGE_CONTAINER
          (SIMPLE_IMAGE_CAROUSEL, IMAGE_BANNER_WITH_TEXT).
        android_banner_image_url: Banner image URL (required for IMAGE_BANNER_WITH_TEXT).
        android_collapsed_push_notification: Collapsed push style e.g. "SAME_AS_TEMPLATE_BACKUP"
          (IMAGE_BANNER_WITH_TEXT).
        ios_title: iOS title (falls back to push_title if not set).
        ios_message: iOS message body (falls back to push_message if not set).
        ios_default_click_action: iOS click action type.
        ios_default_click_action_value: iOS click action URL/value.
        ios_subtitle: iOS notification subtitle.
        ios_allow_bg_refresh: Allow background refresh for iOS push.
        ios_rich_media_type: iOS rich media type — IMAGE, VIDEO, AUDIO, GIF.
        ios_rich_media_value: iOS rich media URL value.
        ios_image_url: iOS notification image URL.
        ios_input_gif_url: iOS notification GIF URL.
        ios_key_value_pairs: Custom key-value pairs for iOS push.
        ios_background_color_code: Hex color for notification background
          (STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL).
        ios_apply_background_color_in_text_editor: Apply background color in text editor
          (STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL).
        ios_template_type: iOS template type — BASIC, STYLIZED_BASIC,
          SIMPLE_IMAGE_CAROUSEL, or Custom (default: "BASIC").
        ios_custom_template_id: Custom template ID (used with Custom template_type).
        ios_custom_template_version: Custom template version.
        ios_template_backup: Fallback template dict for custom templates.
        ios_carousel_content: Carousel content dict for carousel notifications.
        ios_send_to_all_eligible_device: Send to all eligible iOS devices (default True).
        ios_exclude_provisional: Exclude provisional push devices (mutually exclusive
          with ios_send_to_only_provisional).
        ios_send_to_only_provisional: Send only to provisional push devices (mutually
          exclusive with ios_exclude_provisional).
        ios_buttons: iOS push action buttons list.
        ios_advanced: iOS advanced options dict.
        ios_push_content_override: Replaces auto-built iOS content block entirely.
          Flat ios_* content params are ignored when this is provided.
        web_redirect_url: Web push redirect URL (required by MoEngage for WEB platform).
        web_image_url: Web push notification image URL.
        web_auto_dismiss_notification: Auto-dismiss web push notification after display.
        web_buttons: Web push action buttons list.
        web_advanced: Web advanced options dict.
        web_icon_image_type: DEFAULT or ICON_URL — web notification icon source.
        web_icon_url: Custom icon URL for web push (used when icon_image_type is ICON_URL).
        web_push_content_override: Replaces auto-built Web content block entirely.
          Flat web_* params are ignored when this is provided.

        --- SHARED PARAMS ---
        tags: Campaign tags list (injected into basic_details).
        team: Team name (injected into basic_details).
        business_event: Business event name (injected into basic_details).
        send_to_triggered_platform_only: Send only to the platform that triggered the event
          (PUSH only).
        broadcast_live_activity_id: Live Activity broadcast ID (PUSH iOS only).
        geofences: Geofence configuration dict (PUSH LOCATION_TRIGGERED only).
        locales: List of locale codes for multi-locale content. For locale-keyed content
          structure, use campaign_content_override instead.
        variation_details: Variation metadata dict for A/B test content.
        personalization_details: Flat dict of attribute overrides for test rendering.
          Format: {"UserAttribute[First Name]": "Alice", "EventAttribute[App_Version]": "2.0"}
        identifier_type: Override auto-detected MoEngage identifier type (e.g. "PUSH_ID",
          "MOE_GAID", "ADVERTISING_IDENTIFIER", "CUSTOM_SEGMENT"). When set, bypasses
          key-based auto-detection from user_attributes keys entirely.
        locale_name: Locale name to inject into test_campaign_meta (e.g. "en", "ar").
        variation: Variation name to inject into test_campaign_meta (e.g. "A", "B").
        campaign_content_override: Replaces the entire auto-built campaign_content section.
          Highest-precedence override — all channel-specific content params are ignored.

        Rate limit: 5/min, 25/hr, 100/day.

        Returns: {success: true, recipients_requested, total_success_count,
                  total_failed_count, batches: [{platforms, locale, variation,
                  success_count, failed_count, succeeded: [[...]], failed}],
                  note?: str} on success.
                 When recipients_requested > total_success_count + total_failed_count,
                 a note explains that MoEngage silently skipped recipients without
                 eligible devices for the targeted platform(s).
                 {success: false, error, status_code, api_response} on API error.
                 {success: false, error: "<validation msg>"} on input validation failure.
        """
        from moengage_mcp.campaigns.tool_impl.test_send import test_campaign as _impl

        return _impl(
            channel=channel,
            campaign_name=campaign_name,
            user_attributes=user_attributes,
            subject=subject,
            sender_name=sender_name,
            from_address=from_address,
            reply_to_address=reply_to_address,
            connector_type=connector_type,
            connector_name=connector_name,
            email_content_type=email_content_type,
            html_content=html_content,
            template_id=template_id,
            subscription_category=subscription_category,
            preview_text=preview_text,
            utm_params=utm_params,
            cc_ids=cc_ids,
            bcc_ids=bcc_ids,
            custom_template_version=custom_template_version,
            attachments=attachments,
            platforms=platforms,
            push_title=push_title,
            push_message=push_message,
            android_notification_channel=android_notification_channel,
            android_default_click_action=android_default_click_action,
            android_default_click_action_value=android_default_click_action_value,
            android_image_url=android_image_url,
            android_input_gif_url=android_input_gif_url,
            android_key_value_pairs=android_key_value_pairs,
            android_buttons=android_buttons,
            android_advanced=android_advanced,
            android_push_content_override=android_push_content_override,
            android_summary=android_summary,
            android_push_amp_plus_enabled=android_push_amp_plus_enabled,
            android_template_type=android_template_type,
            android_custom_template_id=android_custom_template_id,
            android_custom_template_version=android_custom_template_version,
            android_timer=android_timer,
            android_template_backup=android_template_backup,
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
            ios_title=ios_title,
            ios_message=ios_message,
            ios_default_click_action=ios_default_click_action,
            ios_default_click_action_value=ios_default_click_action_value,
            ios_send_to_all_eligible_device=ios_send_to_all_eligible_device,
            ios_exclude_provisional=ios_exclude_provisional,
            ios_send_to_only_provisional=ios_send_to_only_provisional,
            ios_buttons=ios_buttons,
            ios_advanced=ios_advanced,
            ios_push_content_override=ios_push_content_override,
            ios_subtitle=ios_subtitle,
            ios_allow_bg_refresh=ios_allow_bg_refresh,
            ios_rich_media_type=ios_rich_media_type,
            ios_rich_media_value=ios_rich_media_value,
            ios_image_url=ios_image_url,
            ios_input_gif_url=ios_input_gif_url,
            ios_key_value_pairs=ios_key_value_pairs,
            ios_background_color_code=ios_background_color_code,
            ios_apply_background_color_in_text_editor=ios_apply_background_color_in_text_editor,
            ios_template_type=ios_template_type,
            ios_custom_template_id=ios_custom_template_id,
            ios_custom_template_version=ios_custom_template_version,
            ios_template_backup=ios_template_backup,
            ios_carousel_content=ios_carousel_content,
            web_redirect_url=web_redirect_url,
            web_image_url=web_image_url,
            web_auto_dismiss_notification=web_auto_dismiss_notification,
            web_buttons=web_buttons,
            web_advanced=web_advanced,
            web_icon_image_type=web_icon_image_type,
            web_icon_url=web_icon_url,
            web_push_content_override=web_push_content_override,
            tags=tags,
            team=team,
            business_event=business_event,
            send_to_triggered_platform_only=send_to_triggered_platform_only,
            broadcast_live_activity_id=broadcast_live_activity_id,
            geofences=geofences,
            locales=locales,
            variation_details=variation_details,
            personalization_details=personalization_details,
            identifier_type=identifier_type,
            locale_name=locale_name,
            variation=variation,
            campaign_content_override=campaign_content_override,
        )

    @mcp.tool()
    def get_personalized_preview(
        channel: str,
        personalization_details: dict,
        payload: Optional[dict] = None,
        custom_template_data: Optional[dict] = None,
        user_details: Optional[dict] = None,
    ) -> dict:
        """Get a personalized preview with all {{UserAttribute[...]}} and {{EventAttribute[...]}} placeholders resolved.

        channel: EMAIL, PUSH, or SMS.
        personalization_details: Dict with user_attributes, event_attributes, and/or event_name.
          event_name (str) is required when event_attributes are provided (event-triggered personalization).
          Example (user attrs): {"user_attributes": {"First Name": "Alice"}}
          Example (event attrs): {"event_name": "App Opened", "event_attributes": {"App_Version": "1.0"}}
        payload: Dict of content fields with placeholder strings to render.
          Example: {"subject": "Hello {{UserAttribute['First Name']}}", "body": "..."}
          All Jinja-style personalization expressions supported by MoEngage are passed through:
          - Content blocks: {{ContentBlock['block_name']}}
          - Product sets: {% if ProductSet.set_name %}...{% endif %}
          - Content API references: {{Content['api_name'].field}}
        custom_template_data: Use an existing template instead of inline payload.
          Requires both template_id and version.
          Example: {"template_id": "tmpl-abc", "version": "v1.0"}
        user_details: Optional identifier to resolve personalization against an actual
          MoEngage user profile. Requires both fields: {"identifier": "ID", "identifier_value": "USER_12345"}.

        Provide either payload OR custom_template_data — not both, not neither.

        Rate limit: 10,000/min.

        Returns: {success: true, personalized_content: {payload: {...}}} on success.
                 {success: false, error, status_code, api_response} on API error.
                 {success: false, error: str} on validation failure (missing fields, invalid args).
        """
        from moengage_mcp.campaigns.tool_impl.personalized_preview import (
            get_personalized_preview as _impl,
        )

        return _impl(
            channel=channel,
            personalization_details=personalization_details,
            payload=payload,
            custom_template_data=custom_template_data,
            user_details=user_details,
        )

    # The Campaign Stats API is currently disabled on MoEngage's side. The tool is
    # hidden by default so it doesn't cost context or invite doomed calls; set
    # MOENGAGE_ENABLE_STATS=true to register it once MoEngage re-enables the API.
    if os.getenv("MOENGAGE_ENABLE_STATS", "").lower() not in ("1", "true", "yes"):
        return

    @mcp.tool()
    def get_campaign_stats(
        start_date: str,
        end_date: str,
        attribution_type: str,
        metric_type: str,
        campaign_ids: Optional[List[str]] = None,
        offset: int = 0,
        limit: int = 10,
    ) -> dict:
        """Get performance statistics for campaigns from MoEngage.

        Both start_date and end_date are required — the MoEngage stats API has
        no lifetime summary mode. Max date range is 30 days.

        start_date: Start of the stats window in YYYY-MM-DD format (required).
        end_date: End of the stats window in YYYY-MM-DD format (required).
                  Must be within 30 days of start_date.
        attribution_type: Conversion attribution model (required). One of:
                          VIEW_THROUGH, CLICK_THROUGH, IN_SESSION,
                          TOTAL_CONVERSIONS, CLICK_CONVERSIONS.
            ⚠ Some combinations return conversion_goal_stats entries carrying
            ONLY goal names, no counts — which reads as "zero conversions" but
            is an attribution-mode artifact (verified live 2026-07-26:
            TOTAL_CONVERSIONS + UNIQUE was empty while CLICK_THROUGH + TOTAL
            returned populated numbers for the same campaign and window). Never
            conclude a campaign has no conversions from an empty goal block —
            re-query with another attribution/metric combination first. Note
            CLICK_THROUGH's CVR denominator is clicks, not sends (not an ITT
            rate).
        metric_type: Counting mode (required) — TOTAL or UNIQUE.
        campaign_ids: Optional list of campaign IDs to filter (max 10 per call).
                      Omit to get stats for all campaigns in the date range.
        offset: Pagination offset (0-indexed). Default 0.
        limit: Results per page, max 10. Default 10.

        Per-campaign stats include:
        - performance_stats: sent, delivered, opened, clicked, ctr, open_rate, etc.
        - delivery_funnel: reachable_users_in_segment, after_fc, after_dup, etc.
        - conversion_goal_stats: conversions, cvr, uplift, revenue, ARPU per goal
        - failure_breakdown: categorized delivery failures

        Pagination: offset (0-indexed) + limit (max 10). Uses total_pages from
        the API (accurate, unlike heuristic in search/meta).

        ⚠ LOCALE-BLIND (verified live 2026-08-10): the platform→locale nesting
        always collapses to a single "all_locale" bucket — localized and
        non-localized campaigns return the identical shape, with no per-locale
        key ever present (not even "default"). This endpoint can NEVER answer
        "did locale X deliver" — an all_locale-only response carries no
        information about locale assignment. Per-locale delivery/click readouts
        require the MoEngage data export's per-event locale field
        (moe_locale_name) or the dashboard's campaign report locale view.

        Rate limit for this endpoint: 100 requests/minute (separate from the
        5/min limit on campaign create/update operations).

        Returns: {success: true, response_id, total_campaigns, current_page,
                  total_pages, data: {campaign_id: [{platforms: {...}}]}}
                 {success: false, error: str} on validation error (e.g. >10 campaign_ids).
                 {success: false, error, status_code, api_response} on API error.
        """
        from moengage_mcp.campaigns.tool_impl.stats import get_campaign_stats as _impl

        return _impl(
            start_date=start_date,
            end_date=end_date,
            attribution_type=attribution_type,
            metric_type=metric_type,
            campaign_ids=campaign_ids,
            offset=offset,
            limit=limit,
        )
