"""Send a test campaign message to specific recipients with optional personalization overrides.

Supports EMAIL and PUSH channels. The test campaign API requires the same
basic_details + campaign_content + connector structure as campaign creation —
not merely a list of recipient IDs. Channel-specific content is built by
private helpers to keep the main function readable.

Recipient identification maps user-facing attribute keys (e.g. "email_id", "customer_id")
to MoEngage's identifier type constants via _build_test_campaign_meta.

Personalization overrides use MoEngage's nested user_attributes/event_attributes format,
converted from the flat UserAttribute[X]/EventAttribute[X] convention by _build_personalization.
"""

import uuid
from typing import Optional, List, Dict

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._builders import build_error_response


def _build_test_campaign_meta(
    channel: str,
    user_attributes: List[dict],
    identifier_type: Optional[str] = None,
    locale_name: Optional[str] = None,
    variation: Optional[str] = None,
) -> dict:
    """Map user-facing attribute dicts to MoEngage's test_campaign_meta identifier format.

    Infers the MoEngage identifier type from the first key of the first non-empty dict
    in user_attributes. When identifier_type is provided, bypasses auto-detection entirely.

    EMAIL identifier mapping:
        "email_id" / "email"                    → "EMAIL"
        "customer_id" / "id"                    → "ID"
        "mobile_number" / "mobile"              → "MOBILE_NUMBER"
        "custom_segment" / "segment"            → "CUSTOM_SEGMENT"
        anything else                           → "EMAIL" (default)

    PUSH identifier mapping:
        "customer_id" / "unique_id" / "id"      → "USER_ATTRIBUTE_UNIQUE_ID"
        "email_id" / "email"                    → "USER_ATTRIBUTE_USER_EMAIL"
        "mobile_number" / "mobile"              → "USER_ATTRIBUTE_USER_MOBILE"
        "gaid" / "moe_gaid"                     → "MOE_GAID"
        "advertising_id" / "idfa"               → "ADVERTISING_IDENTIFIER"
        "push_id" / "push_token"                → "PUSH_ID"
        "custom_segment" / "segment"            → "CUSTOM_SEGMENT"
        anything else                           → "USER_ATTRIBUTE_UNIQUE_ID" (default)

    Args:
        channel: "EMAIL" or "PUSH" (already uppercased by caller).
        user_attributes: List of single-key dicts, e.g. [{"email_id": "a@b.com"}].
        identifier_type: When provided, bypasses auto-detection and uses this value directly.
        locale_name: Optional locale name to inject into meta (e.g. "en").
        variation: Optional variation name to inject into meta (e.g. "A").

    Returns:
        {"identifier": str, "identifier_values": list[str], ...}
    """
    if identifier_type:
        inferred = identifier_type
    else:
        # Determine identifier type from first key of first non-empty dict
        first_key = ""
        for ua in user_attributes:
            if ua:
                first_key = next(iter(ua)).lower()
                break

        if channel == "EMAIL":
            if first_key in ("email_id", "email"):
                inferred = "EMAIL"
            elif first_key in ("customer_id", "id"):
                inferred = "ID"
            elif first_key in ("mobile_number", "mobile"):
                inferred = "MOBILE_NUMBER"
            elif first_key in ("custom_segment", "segment"):
                inferred = "CUSTOM_SEGMENT"
            else:
                inferred = "EMAIL"  # default
        else:  # PUSH
            if first_key in ("customer_id", "unique_id", "id"):
                inferred = "USER_ATTRIBUTE_UNIQUE_ID"
            elif first_key in ("email_id", "email"):
                inferred = "USER_ATTRIBUTE_USER_EMAIL"
            elif first_key in ("mobile_number", "mobile"):
                inferred = "USER_ATTRIBUTE_USER_MOBILE"
            elif first_key in ("gaid", "moe_gaid"):
                inferred = "MOE_GAID"
            elif first_key in ("advertising_id", "idfa"):
                inferred = "ADVERTISING_IDENTIFIER"
            elif first_key in ("push_id", "push_token"):
                inferred = "PUSH_ID"
            elif first_key in ("custom_segment", "segment"):
                inferred = "CUSTOM_SEGMENT"
            else:
                inferred = "USER_ATTRIBUTE_UNIQUE_ID"  # default

    # Collect the value from each dict in order
    identifier_values = [list(ua.values())[0] for ua in user_attributes if ua]

    meta = {"identifier": inferred, "identifier_values": identifier_values}
    if locale_name is not None:
        meta["locale_name"] = locale_name
    if variation is not None:
        meta["variation"] = variation
    return meta


def _build_personalization(personalization_details: Optional[dict]) -> Optional[dict]:
    """Convert flat UserAttribute[X]/EventAttribute[X] keys to MoEngage's nested format.

    Input format (flat):
        {"UserAttribute[First Name]": "Alice", "EventAttribute[App_Version]": "2.0"}

    Output format (nested):
        {"user_attributes": {"First Name": "Alice"}, "event_attributes": {"App_Version": "2.0"}}

    Unknown keys (no recognized prefix) are passed through as user_attributes
    (safe default — MoEngage uses user_attributes for most personalization).

    Args:
        personalization_details: Flat dict of attribute overrides, or None.

    Returns:
        Nested dict ready for the API payload, or None if input is empty/None.
    """
    if not personalization_details:
        return None

    user_attrs = {}
    event_attrs = {}

    for key, val in personalization_details.items():
        if key.startswith("UserAttribute[") and key.endswith("]"):
            attr_name = key[len("UserAttribute["):-1]
            user_attrs[attr_name] = val
        elif key.startswith("EventAttribute[") and key.endswith("]"):
            attr_name = key[len("EventAttribute["):-1]
            event_attrs[attr_name] = val
        else:
            # Pass through unknown keys as user_attributes (safe default)
            user_attrs[key] = val

    result = {}
    if user_attrs:
        result["user_attributes"] = user_attrs
    if event_attrs:
        result["event_attributes"] = event_attrs

    return result if result else None


def _build_email_test_payload(
    request_id: str,
    campaign_name: str,
    subject: str,
    sender_name: Optional[str],
    from_address: str,
    reply_to_address: Optional[str],
    connector_type: Optional[str],
    connector_name: Optional[str],
    email_content_type: str,
    html_content: Optional[str],
    template_id: Optional[str],
    subscription_category: Optional[str],
    preview_text: Optional[str],
    cc_ids: Optional[List[str]],
    bcc_ids: Optional[List[str]],
    custom_template_version: Optional[int],
    attachments: Optional[List[dict]],
    utm_params: Optional[dict],
    meta: dict,
    # Shared basic_details fields
    tags: Optional[List[str]],
    team: Optional[str],
    business_event: Optional[str],
) -> dict:
    """Build the complete EMAIL test campaign payload.

    Args:
        All fields needed for an email test campaign.

    Returns:
        Complete payload dict ready for the API.
    """
    email_content = {
        "from_address": from_address,
        "reply_to_address": reply_to_address or from_address,
    }
    if subject:
        email_content["subject"] = subject
    if subject or not template_id:
        email_content["sender_name"] = sender_name or campaign_name
    if preview_text is not None:
        email_content["preview_text"] = preview_text
    if template_id:
        email_content["custom_template_id"] = template_id
    else:
        email_content["html_content"] = html_content
    if cc_ids:
        email_content["cc_ids"] = cc_ids
    if bcc_ids:
        email_content["bcc_ids"] = bcc_ids
    if custom_template_version is not None:
        email_content["custom_template_version"] = custom_template_version
    if attachments:
        email_content["attachments"] = attachments

    payload = {
        "request_id": request_id,
        "channel": "EMAIL",
        "basic_details": {
            "name": campaign_name,
            "content_type": email_content_type,
            "user_attribute_identifier": "MOE_EMAIL_ID",
        },
        "connector": {
            "connector_type": connector_type or "AMAZON_SES",
            "connector_name": connector_name or "default",
            "_id": connector_type or "AMAZON_SES",
        },
        "campaign_content": {
            "content": {"email": email_content}
        },
        "test_campaign_meta": meta,
    }
    if email_content_type == "PROMOTIONAL" and subscription_category:
        payload["basic_details"]["subscription_category"] = subscription_category
    if tags is not None:
        payload["basic_details"]["tags"] = tags
    if team is not None:
        payload["basic_details"]["team"] = team
    if business_event is not None:
        payload["basic_details"]["business_event"] = business_event
    if utm_params:
        payload["utm_params"] = utm_params
    return payload


def _build_push_test_payload(
    request_id: str,
    campaign_name: str,
    platforms_upper: List[str],
    push_title: str,
    push_message: str,
    android_notification_channel: Optional[str],
    android_default_click_action: Optional[str],
    android_default_click_action_value: Optional[str],
    android_image_url: Optional[str],
    android_input_gif_url: Optional[str],
    android_key_value_pairs: Optional[List[dict]],
    android_buttons: Optional[List[dict]],
    android_advanced: Optional[dict],
    android_push_content_override: Optional[dict],
    android_summary: Optional[str],
    android_push_amp_plus_enabled: Optional[bool],
    android_template_type: Optional[str],
    android_custom_template_id: Optional[str],
    android_custom_template_version: Optional[int],
    android_timer: Optional[dict],
    android_template_backup: Optional[dict],
    android_carousel_content: Optional[dict],
    android_background_color_code: Optional[str],
    android_app_name_color_code: Optional[str],
    android_notification_control_color: Optional[str],
    android_include_app_name_and_time: Optional[bool],
    android_include_title_and_message: Optional[bool],
    android_apply_background_color_in_text_editor: Optional[bool],
    android_image_scaling: Optional[str],
    android_banner_image_url: Optional[str],
    android_collapsed_push_notification: Optional[str],
    ios_title: Optional[str],
    ios_message: Optional[str],
    ios_default_click_action: Optional[str],
    ios_default_click_action_value: Optional[str],
    ios_push_content_override: Optional[dict],
    ios_subtitle: Optional[str],
    ios_allow_bg_refresh: Optional[bool],
    ios_rich_media_type: Optional[str],
    ios_rich_media_value: Optional[str],
    ios_image_url: Optional[str],
    ios_input_gif_url: Optional[str],
    ios_key_value_pairs: Optional[List[dict]],
    ios_background_color_code: Optional[str],
    ios_apply_background_color_in_text_editor: Optional[bool],
    ios_template_type: Optional[str],
    ios_custom_template_id: Optional[str],
    ios_custom_template_version: Optional[int],
    ios_template_backup: Optional[dict],
    ios_carousel_content: Optional[dict],
    ios_buttons: Optional[List[dict]],
    ios_advanced: Optional[dict],
    ios_send_to_all_eligible_device: Optional[bool],
    ios_exclude_provisional: Optional[bool],
    ios_send_to_only_provisional: Optional[bool],
    web_redirect_url: Optional[str],
    web_image_url: Optional[str],
    web_auto_dismiss_notification: Optional[bool],
    web_buttons: Optional[List[dict]],
    web_advanced: Optional[dict],
    web_icon_image_type: Optional[str],
    web_icon_url: Optional[str],
    web_push_content_override: Optional[dict],
    meta: dict,
    # Shared basic_details fields
    tags: Optional[List[str]],
    team: Optional[str],
    business_event: Optional[str],
    # PUSH-only basic_details fields
    send_to_triggered_platform_only: Optional[bool],
    broadcast_live_activity_id: Optional[str],
    geofences: Optional[dict],
) -> dict:
    """Build the complete PUSH test campaign payload.

    For each platform, if a `*_push_content_override` dict is provided it replaces
    the auto-built platform content block entirely. Otherwise flat params are used.
    `platform_specific_details` is always built from flat iOS targeting params
    (not affected by content overrides).

    Args:
        All fields needed for a push test campaign.

    Returns:
        Complete payload dict ready for the API.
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
        # iOS platform targeting: always send all three flags together (mutually exclusive)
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

    payload = {
        "request_id": request_id,
        "channel": "PUSH",
        "basic_details": {
            "name": campaign_name,
            "platforms": platforms_upper,
            "platform_specific_details": platform_specific_details,
        },
        "campaign_content": {
            "content": {"push": push_content}
        },
        "test_campaign_meta": meta,
    }
    if tags is not None:
        payload["basic_details"]["tags"] = tags
    if team is not None:
        payload["basic_details"]["team"] = team
    if business_event is not None:
        payload["basic_details"]["business_event"] = business_event
    if send_to_triggered_platform_only is not None:
        payload["basic_details"]["send_to_triggered_platform_only"] = send_to_triggered_platform_only
    if broadcast_live_activity_id is not None:
        payload["basic_details"]["broadcast_live_activity_id"] = broadcast_live_activity_id
    if geofences is not None:
        payload["basic_details"]["geofences"] = geofences
    return payload


def test_campaign(
    channel: str,
    campaign_name: str,
    user_attributes: List[dict],
    # Email-specific (required for EMAIL channel)
    subject: Optional[str] = None,
    sender_name: Optional[str] = None,
    from_address: Optional[str] = None,
    reply_to_address: Optional[str] = None,
    connector_type: Optional[str] = None,
    connector_name: Optional[str] = None,
    email_content_type: Optional[str] = None,  # PROMOTIONAL or TRANSACTIONAL
    html_content: Optional[str] = None,         # raw HTML (mutually exclusive with template_id)
    template_id: Optional[str] = None,          # custom_template_id (mutually exclusive with html_content)
    subscription_category: Optional[str] = None,
    preview_text: Optional[str] = None,         # email preview/preheader text
    # Email additional optional
    utm_params: Optional[dict] = None,
    cc_ids: Optional[List[str]] = None,
    bcc_ids: Optional[List[str]] = None,
    custom_template_version: Optional[int] = None,
    attachments: Optional[List[dict]] = None,
    # Push-specific (required for PUSH channel)
    platforms: Optional[List[str]] = None,
    push_title: Optional[str] = None,
    push_message: Optional[str] = None,
    android_notification_channel: Optional[str] = "default",
    android_default_click_action: Optional[str] = "DEEPLINKING",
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
    # iOS-specific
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
    # Web-specific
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
    """Send a test campaign to specific recipients via MoEngage's POST /campaigns/test endpoint.

    Supports EMAIL and PUSH channels. Validates all required fields before calling the API,
    mapping user-facing recipient attribute dicts to MoEngage's identifier format.

    EMAIL channel requires: from_address, and either html_content or template_id.
    subject is required unless template_id is provided.
    EMAIL channel supports a maximum of 10 recipients.
    PUSH channel requires: platforms, push_title, push_message.

    personalization_details overrides user profile data for test rendering. Flat keys using
    UserAttribute[X] / EventAttribute[X] convention are converted to nested API format.

    Override precedence:
      - campaign_content_override wins over all auto-built content
      - {platform}_push_content_override wins over flat {platform}_* params
      - When an override is provided, corresponding flat params are ignored

    Args:
        channel: "EMAIL" or "PUSH" (case-insensitive).
        campaign_name: Display name for the test campaign.
        user_attributes: Recipients as single-key dicts, e.g. [{"email_id": "a@b.com"}].
            The first key determines the MoEngage identifier type for all recipients.
        subject: Email subject line (EMAIL only, required).
        sender_name: Display name for the sender (EMAIL only; defaults to campaign_name).
        from_address: Sending email address (EMAIL only, required).
        reply_to_address: Reply-to address (EMAIL only; defaults to from_address).
        connector_type: Email service provider name (EMAIL only; defaults to "AMAZON_SES").
        connector_name: Connector configuration name (EMAIL only; defaults to "default").
        email_content_type: "PROMOTIONAL" or "TRANSACTIONAL" (EMAIL only; defaults to "PROMOTIONAL").
        html_content: Raw HTML body (EMAIL only; mutually exclusive with template_id).
        template_id: Saved template ID to use as body (EMAIL only; mutually exclusive with html_content).
        subscription_category: Subscription list category (EMAIL PROMOTIONAL only; optional).
        preview_text: Email preview/preheader text shown in inbox previews (EMAIL only; optional).
        utm_params: UTM tracking parameters dict (EMAIL only; optional).
        cc_ids: CC email addresses (EMAIL only; optional).
        bcc_ids: BCC email addresses (EMAIL only; optional).
        custom_template_version: Template version override (EMAIL only; optional).
        attachments: List of attachment dicts (EMAIL only; optional).
        platforms: Target platforms, e.g. ["ANDROID", "IOS", "WEB"] (PUSH only, required).
        push_title: Notification title (PUSH only, required).
        push_message: Notification body (PUSH only, required).
        android_notification_channel: Android notification channel name (default: "default").
        android_default_click_action: Android click action type (default: "DEEPLINKING").
        android_default_click_action_value: Deep link URL for DEEPLINKING action (optional).
        android_image_url: Android notification image URL (optional).
        android_input_gif_url: Android notification GIF URL (optional).
        android_key_value_pairs: Custom key-value pairs for Android push (optional).
        android_buttons: Android push action buttons list (optional).
        android_advanced: Android advanced options dict (optional).
        android_push_content_override: Replaces the entire auto-built Android content block
            when provided. Flat android_* params are ignored (optional).
        android_summary: Android notification summary text (optional).
        android_push_amp_plus_enabled: Enable Push Amplification Plus for Android (default: False).
        android_template_type: Android template type — BASIC, STYLIZED_BASIC,
            SIMPLE_IMAGE_CAROUSEL, IMAGE_BANNER_WITH_TEXT, TIMER, TIMER_WITH_PROGRESS_BAR,
            or Custom (default: "BASIC").
        android_custom_template_id: Custom template ID (used with Custom template_type) (optional).
        android_custom_template_version: Custom template version (optional).
        android_timer: Timer configuration dict for countdown notifications (optional).
        android_template_backup: Fallback template dict for custom templates (optional).
        android_carousel_content: Carousel content dict for carousel notifications (optional).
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
        ios_title: iOS-specific title (falls back to push_title if not set).
        ios_message: iOS-specific message body (falls back to push_message if not set).
        ios_default_click_action: iOS click action type (optional).
        ios_default_click_action_value: iOS click action value/URL (optional).
        ios_subtitle: iOS notification subtitle (optional).
        ios_allow_bg_refresh: Allow background refresh for iOS push (optional).
        ios_rich_media_type: iOS rich media type — IMAGE, VIDEO, AUDIO, GIF (optional).
        ios_rich_media_value: iOS rich media URL value (optional).
        ios_image_url: iOS notification image URL (optional).
        ios_input_gif_url: iOS notification GIF URL (optional).
        ios_key_value_pairs: Custom key-value pairs for iOS push (optional).
        ios_background_color_code: Hex color for notification background
            (STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL).
        ios_apply_background_color_in_text_editor: Apply background color in text editor
            (STYLIZED_BASIC, SIMPLE_IMAGE_CAROUSEL).
        ios_template_type: iOS template type — BASIC, STYLIZED_BASIC,
            SIMPLE_IMAGE_CAROUSEL, or Custom (default: "BASIC").
        ios_custom_template_id: Custom template ID (used with Custom template_type) (optional).
        ios_custom_template_version: Custom template version (optional).
        ios_template_backup: Fallback template dict for custom templates (optional).
        ios_carousel_content: Carousel content dict for carousel notifications (optional).
        ios_send_to_all_eligible_device: Send to all eligible iOS devices (default True).
        ios_exclude_provisional: Exclude provisional push devices (mutually exclusive
            with ios_send_to_only_provisional).
        ios_send_to_only_provisional: Send only to provisional push devices (mutually
            exclusive with ios_exclude_provisional).
        ios_buttons: iOS push action buttons list (optional).
        ios_advanced: iOS advanced options dict (optional).
        ios_push_content_override: Replaces the entire auto-built iOS content block
            when provided. Flat ios_* content params are ignored (optional).
        web_redirect_url: Web push redirect URL — required by MoEngage for WEB platform.
        web_image_url: Web push notification image URL (optional).
        web_auto_dismiss_notification: Auto-dismiss web push after display (optional).
        web_buttons: Web push action buttons list (optional).
        web_advanced: Web advanced options dict (optional).
        web_icon_image_type: DEFAULT or ICON_URL — web notification icon source.
        web_icon_url: Custom icon URL for web push (used when icon_image_type is ICON_URL).
        web_push_content_override: Replaces the entire auto-built Web content block
            when provided. Flat web_* params are ignored (optional).
        tags: Campaign tags list (optional, injected into basic_details).
        team: Team name (optional, injected into basic_details).
        business_event: Business event name (optional, injected into basic_details).
        send_to_triggered_platform_only: Send only to the platform that triggered the event
            (PUSH only, optional).
        broadcast_live_activity_id: Live Activity broadcast ID (PUSH iOS only, optional).
        geofences: Geofence configuration dict (PUSH LOCATION_TRIGGERED only, optional).
        locales: List of locale codes for multi-locale content (optional).
        variation_details: Variation metadata dict for A/B test content (optional).
        personalization_details: Flat attribute overrides for test rendering (optional).
        identifier_type: Override auto-detected MoEngage identifier type (optional).
            When provided, bypasses key-based auto-detection entirely.
        locale_name: Locale name injected into test_campaign_meta (optional).
        variation: Variation name injected into test_campaign_meta (optional).
        campaign_content_override: Replaces the entire auto-built campaign_content section
            when provided. All channel-specific content params are ignored (optional).

    Returns:
        On success: {success: True, recipients_requested: int, total_success_count: int,
            total_failed_count: int, batches: [{platforms, locale, variation,
            success_count, failed_count, succeeded: [[...]], failed: [...]}],
            note?: str (when recipients were silently skipped)}
        On validation error: {success: False, error: str}
        On API error: {success: False, error: str, status_code: int, api_response: str}
    """
    # 1. Validate channel
    channel_upper = channel.upper()
    if channel_upper not in ("EMAIL", "PUSH"):
        return {"success": False, "error": f"channel must be EMAIL or PUSH, got: {channel!r}"}

    # 2. Validate user_attributes
    if not user_attributes:
        return {"success": False, "error": "user_attributes must contain at least one recipient"}

    # 3. Build test_campaign_meta (recipient identifier mapping)
    meta = _build_test_campaign_meta(
        channel_upper, user_attributes,
        identifier_type=identifier_type,
        locale_name=locale_name,
        variation=variation,
    )

    # 4. Build channel-specific payload
    if channel_upper == "EMAIL":
        # Recipient limit validation — EMAIL supports max 10 recipients
        if len(user_attributes) > 10:
            return {
                "success": False,
                "error": f"Too many test recipients: {len(user_attributes)}. Email test campaigns support a maximum of 10 recipients.",
            }

        # Required field validation
        if not subject and not template_id:
            return {"success": False, "error": "subject is required for EMAIL test campaign (unless template_id is provided)"}
        if not from_address:
            return {"success": False, "error": "from_address is required for EMAIL test campaign"}
        if html_content and template_id:
            return {"success": False, "error": "html_content and template_id are mutually exclusive — provide only one"}
        if not html_content and not template_id:
            return {"success": False, "error": "Either html_content or template_id is required for EMAIL test campaign"}

        content_type = (email_content_type or "PROMOTIONAL").upper()
        if content_type not in ("PROMOTIONAL", "TRANSACTIONAL"):
            return {"success": False, "error": f"email_content_type must be PROMOTIONAL or TRANSACTIONAL, got: {email_content_type!r}"}

        payload = _build_email_test_payload(
            request_id=str(uuid.uuid4()),
            campaign_name=campaign_name,
            subject=subject,
            sender_name=sender_name,
            from_address=from_address,
            reply_to_address=reply_to_address,
            connector_type=connector_type,
            connector_name=connector_name,
            email_content_type=content_type,
            html_content=html_content,
            template_id=template_id,
            subscription_category=subscription_category,
            preview_text=preview_text,
            cc_ids=cc_ids,
            bcc_ids=bcc_ids,
            custom_template_version=custom_template_version,
            attachments=attachments,
            utm_params=utm_params,
            meta=meta,
            tags=tags,
            team=team,
            business_event=business_event,
        )

    else:  # PUSH
        if not platforms:
            return {"success": False, "error": "platforms is required for PUSH test campaign"}
        if not push_title or not push_message:
            return {"success": False, "error": "push_title and push_message are required for PUSH test campaign"}

        platforms_upper = [p.upper() for p in platforms]
        _valid_platforms = {"ANDROID", "IOS", "WEB"}
        for p in platforms_upper:
            if p not in _valid_platforms:
                return {"success": False, "error": f"Invalid platform: '{p}'. Valid: {', '.join(sorted(_valid_platforms))}"}

        payload = _build_push_test_payload(
            request_id=str(uuid.uuid4()),
            campaign_name=campaign_name,
            platforms_upper=platforms_upper,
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
            ios_buttons=ios_buttons,
            ios_advanced=ios_advanced,
            ios_send_to_all_eligible_device=ios_send_to_all_eligible_device,
            ios_exclude_provisional=ios_exclude_provisional,
            ios_send_to_only_provisional=ios_send_to_only_provisional,
            web_redirect_url=web_redirect_url,
            web_image_url=web_image_url,
            web_auto_dismiss_notification=web_auto_dismiss_notification,
            web_buttons=web_buttons,
            web_advanced=web_advanced,
            web_icon_image_type=web_icon_image_type,
            web_icon_url=web_icon_url,
            web_push_content_override=web_push_content_override,
            meta=meta,
            tags=tags,
            team=team,
            business_event=business_event,
            send_to_triggered_platform_only=send_to_triggered_platform_only,
            broadcast_live_activity_id=broadcast_live_activity_id,
            geofences=geofences,
        )

    # 5. Inject locales / variation_details into campaign_content if provided
    if locales is not None:
        payload["campaign_content"]["locales"] = locales
    if variation_details is not None:
        payload["campaign_content"]["variation_details"] = variation_details

    # 6. Apply campaign_content_override if provided (highest precedence)
    if campaign_content_override is not None:
        payload["campaign_content"] = campaign_content_override

    # 7. Add optional personalization_details if provided
    pers = _build_personalization(personalization_details)
    if pers:
        payload["personalization_details"] = pers

    # 8. Call API and map per-recipient response
    result = _api.test_send(payload)
    if not result["success"]:
        return build_error_response(result)

    # Map per-batch outcomes. The API returns a list — one element per locale/variation.
    # Each element: {status, success_count, failed_count, response_list: {success: [[...]], failed: [...]}, platforms, locale, variation}
    raw_list = result["response"]
    if not isinstance(raw_list, list):
        raw_list = [raw_list]

    total_success = sum(b.get("success_count", 0) for b in raw_list)
    total_failed = sum(b.get("failed_count", 0) for b in raw_list)

    batches = []
    for batch in raw_list:
        rl = batch.get("response_list") or {}
        batches.append({
            "platforms": batch.get("platforms", []),
            "locale": batch.get("locale"),
            "variation": batch.get("variation"),
            "success_count": batch.get("success_count", 0),
            "failed_count": batch.get("failed_count", 0),
            "succeeded": rl.get("success", []),
            "failed": rl.get("failed", []),
        })

    recipients_requested = len(user_attributes) if user_attributes else 0
    recipients_processed = total_success + total_failed

    response = {
        "success": True,
        "recipients_requested": recipients_requested,
        "total_success_count": total_success,
        "total_failed_count": total_failed,
        "batches": batches,
    }

    if recipients_requested > recipients_processed:
        skipped = recipients_requested - recipients_processed
        response["note"] = (
            f"{skipped} of {recipients_requested} recipient(s) were silently skipped "
            "by MoEngage — likely because they have no eligible device registered "
            "for the targeted platform(s)."
        )

    return response
