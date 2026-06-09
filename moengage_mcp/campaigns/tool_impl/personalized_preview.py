"""Personalized preview — resolve placeholders and return rendered campaign content."""
import uuid
from typing import Optional

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._builders import build_error_response

_VALID_CHANNELS = {"EMAIL", "PUSH", "SMS"}


def get_personalized_preview(
    channel: str,
    personalization_details: dict,
    payload: Optional[dict] = None,
    custom_template_data: Optional[dict] = None,
    user_details: Optional[dict] = None,
) -> dict:
    """Get a personalized preview of campaign content with placeholders resolved.

    Posts to POST /personalization/preview (note: /personalization/ prefix, NOT /campaigns/).
    Either `payload` (campaign payload dict) or `custom_template_data` must be provided,
    but not both — they are mutually exclusive content sources.

    `personalization_details` is spread directly into the API body alongside `channel`.
    Expected keys: user_attributes (dict), event_attributes (dict), event_name (str).
    event_name is required when event_attributes are provided (event-triggered personalization).
    Example: {"user_attributes": {"First Name": "Alice"}, "event_attributes": {"App_Version": "1.0"}, "event_name": "App Opened"}

    Per CONTEXT.md decision: returns rendered content only — no additional metadata.

    Args:
        channel: Campaign channel (EMAIL, PUSH, SMS, etc.) — sent uppercased to MoEngage.
        personalization_details: Dict with user_attributes and/or event_attributes for
            placeholder resolution.
        payload: Campaign payload dict — provide this OR custom_template_data, not both.
        custom_template_data: Custom template data dict — provide this OR payload, not both.
        user_details: Optional user detail overrides to include in the request body.
            Used by MoEngage for additional user context during personalization.

    Returns:
        On success:
            {success: True, personalized_content: dict}  — full personalized_content object from API
        On validation error:
            {success: False, error: str}
        On API failure:
            {success: False, error: str, status_code: int, api_response: str}
    """
    # Require exactly one content source
    if payload and custom_template_data:
        return {
            "success": False,
            "error": "payload and custom_template_data are mutually exclusive — provide only one",
        }
    if not payload and not custom_template_data:
        return {
            "success": False,
            "error": "Either payload or custom_template_data is required",
        }

    channel_upper = channel.upper()
    if channel_upper not in _VALID_CHANNELS:
        return {"success": False, "error": f"Invalid channel: '{channel}'. Valid: {', '.join(sorted(_VALID_CHANNELS))}"}

    if custom_template_data:
        missing = [f for f in ("template_id", "version") if not custom_template_data.get(f)]
        if missing:
            return {"success": False, "error": f"custom_template_data requires: {', '.join(missing)}"}

    if personalization_details.get("event_attributes") and not personalization_details.get("event_name"):
        return {
            "success": False,
            "error": "event_name is required in personalization_details when event_attributes are provided",
        }

    # Remove channel from personalization_details to prevent silent override
    personalization_details.pop("channel", None)

    # Build request body
    body = {
        "request_id": str(uuid.uuid4()),
        "personalization_content": {},
        "personalization_details": {
            "channel": channel_upper,
            **personalization_details,  # spreads user_attributes, event_attributes from caller
        },
    }
    if payload:
        body["personalization_content"]["payload"] = payload
    else:
        body["personalization_content"]["custom_template_data"] = custom_template_data

    if user_details is not None:
        if not user_details.get("identifier") or not user_details.get("identifier_value"):
            return {
                "success": False,
                "error": "user_details requires both 'identifier' and 'identifier_value'",
            }
        body["user_details"] = user_details

    # Call API and handle response
    result = _api.personalized_preview(body)
    if not result["success"]:
        return build_error_response(result)

    # Return full personalized_content object (per locked decision — return what docs expose)
    raw_personalized_content = result["response"].get("personalized_content", {})
    if not raw_personalized_content:
        return {
            "success": False,
            "error": "API returned 200 but personalized_content is empty — personalization may have failed silently",
        }
    return {"success": True, "personalized_content": raw_personalized_content}
