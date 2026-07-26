"""Get campaign metadata including reachability details."""
import datetime
import uuid
from typing import Optional, List

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._builders import build_error_response

_VALID_CHANNELS = {"PUSH", "EMAIL", "SMS", "WHATSAPP", "FACEBOOK", "GOOGLE ADS", "CONNECTORS"}
_VALID_DELIVERY_TYPES = {"ONE_TIME", "PERIODIC", "EVENT_TRIGGERED", "BUSINESS_TRIGGERED"}
_VALID_STATUSES = {"SCHEDULED", "ACTIVE", "PAUSED", "SENT", "STOPPED", "RETIRED", "ARCHIVED"}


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

    When filtering by campaign_id and no campaign found, returns:
    {success: false, error: "Campaign not found", campaign_id: "<id>"}
    ⚠ That may mean ARCHIVED, not deleted — archived campaigns are invisible
    unless include_archive_campaigns=True (they retain their pre-archive
    status); retry with it before treating the campaign as gone.
    Returns full campaign object(s) from MoEngage — no field curation.

    Args:
        campaign_id: Filter by exact campaign ID (triggers not-found detection when empty result).
        channels: Filter by channel list e.g. ['EMAIL', 'PUSH', 'SMS', 'WHATSAPP', 'FACEBOOK', 'GOOGLE ADS', 'CONNECTORS'].
        delivery_type: Filter by delivery type e.g. ['ONE_TIME', 'PERIODIC', 'EVENT_TRIGGERED', 'BUSINESS_TRIGGERED'].
        status: Filter by status e.g. ['SCHEDULED', 'ACTIVE', 'PAUSED', 'SENT', 'STOPPED', 'RETIRED', 'ARCHIVED'].
        created_by: Filter by creator email(s).
        created_date_from: ISO 8601 date — start of creation date range. Requires created_date_to.
        created_date_to: ISO 8601 date — end of creation date range. Requires created_date_from.
        name: Filter by campaign name (substring, case-insensitive).
        tags: Filter by tag list.
        page: Page number (1-indexed).
        limit: Results per page (capped at 15).
        include_child_campaigns: Include child campaigns (flow nodes and periodic children).
        include_archive_campaigns: Include archived campaigns (default False —
            archived campaigns are otherwise invisible, incl. to campaign_id lookup).
            Use flow_id, flow_name, or parent_campaign_id in the response to identify relationships.
            Parent campaigns include total_child_campaigns (periodic only).

    Returns:
        On success: {success: True, campaigns: [...full objects...], page: int, limit: int, has_more: bool}
            Each campaign may include total_child_campaigns (periodic parents),
            parent_campaign_id (child campaigns), reachability_details (scheduled only).
        On not found (campaign_id filter + empty result): {success: False, error: "Campaign not found", campaign_id: str}
        On API error: {success: False, error: str, status_code: int, api_response: str}

    Response field names (meta endpoint):
        Key fields per campaign object: campaign_id, channel, campaign_delivery_type,
        campaign_status, campaign_name.

    ⚠ Casing: campaign_status and campaign_delivery_type values are **title-case** in the response
        (e.g. "Sent", "Active", "One Time"), NOT the uppercase used in filter params.

    Field names here (campaign_name, campaign_status, parent_campaign_id) are the
    canonical shape — search_campaigns results carry the same names as added aliases.
    """
    # Validate and normalize enum inputs
    if channels:
        channels = [c.upper() for c in channels]
        for ch in channels:
            if ch not in _VALID_CHANNELS:
                return {"success": False, "error": f"Invalid channel: '{ch}'. Valid: {', '.join(sorted(_VALID_CHANNELS))}"}
    if delivery_type:
        delivery_type = [d.upper() for d in delivery_type]
        # Accept BUSINESS_EVENT_TRIGGERED as alias for BUSINESS_TRIGGERED (CROSS-2)
        delivery_type = [("BUSINESS_TRIGGERED" if d == "BUSINESS_EVENT_TRIGGERED" else d) for d in delivery_type]
        for dt in delivery_type:
            if dt not in _VALID_DELIVERY_TYPES:
                return {"success": False, "error": f"Invalid delivery_type: '{dt}'. Valid: {', '.join(sorted(_VALID_DELIVERY_TYPES))}"}
    if status:
        status = [s.upper() for s in status]
        for st in status:
            if st not in _VALID_STATUSES:
                return {"success": False, "error": f"Invalid status: '{st}'. Valid: {', '.join(sorted(_VALID_STATUSES))}"}
    if limit < 1 or limit > 15:
        return {"success": False, "error": f"Invalid limit: {limit}. Must be between 1 and 15."}
    if page < 1:
        return {"success": False, "error": f"Invalid page: {page}. Must be >= 1."}

    # Build campaign_fields — same filter shape as search
    campaign_fields = {}
    if campaign_id:
        campaign_fields["id"] = campaign_id
    if channels:
        campaign_fields["channels"] = channels
    if delivery_type:
        campaign_fields["delivery_type"] = delivery_type
    if status:
        campaign_fields["status"] = status
    if created_by:
        invalid = [e for e in created_by if "@" not in e]
        if invalid:
            return {"success": False, "error": f"created_by values must be email addresses. Invalid: {invalid}"}
        campaign_fields["created_by"] = created_by
    if created_date_from or created_date_to:
        if not (created_date_from and created_date_to):
            return {
                "success": False,
                "error": "Both created_date_from and created_date_to are required when filtering by date",
            }
        for field_name, field_val in (("created_date_from", created_date_from), ("created_date_to", created_date_to)):
            try:
                datetime.datetime.strptime(field_val, "%Y-%m-%d")
            except ValueError:
                return {
                    "success": False,
                    "error": (
                        f"Invalid {field_name}: '{field_val}'. "
                        "Dates must be in YYYY-MM-DD format (e.g. 2025-01-15)."
                    ),
                }
        campaign_fields["created_date"] = {
            "from_date": created_date_from,
            "to_date": created_date_to,
        }
    if name:
        campaign_fields["name"] = name
    if tags:
        campaign_fields["tags"] = tags

    safe_limit = min(limit, 15)
    payload = {
        "request_id": str(uuid.uuid4()),
        "page": page,
        "limit": safe_limit,
        "include_child_campaigns": include_child_campaigns,
        "include_archive_campaigns": include_archive_campaigns,
    }
    if campaign_fields:
        payload["campaign_fields"] = campaign_fields

    result = _api.get_meta(payload)
    if not result["success"]:
        return build_error_response(result)

    raw = result["response"]
    raw_list = raw if isinstance(raw, list) else (raw.get("campaigns") or [] if isinstance(raw, dict) else [])

    # "Not found" detection: filtering by campaign_id with empty result
    if campaign_id and len(raw_list) == 0:
        return {
            "success": False,
            "error": "Campaign not found",
            "campaign_id": campaign_id,
        }

    return {
        "success": True,
        "campaigns": raw_list,
        "page": page,
        "limit": safe_limit,
        "has_more": len(raw_list) == safe_limit,
    }
