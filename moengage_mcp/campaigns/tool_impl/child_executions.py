"""Get child campaign executions for periodic or business-event-triggered campaigns."""

import uuid

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._builders import build_error_response


def get_child_executions(
    parent_campaign_id: str,
    page: int = 1,
    limit: int = 15,
) -> dict:
    """Get child executions for a periodic or business-event-triggered campaign.

    Returns curated list of {campaign_id, sent_time, status} per execution
    plus total_instances (total count of all executions for the parent).

    Note: this endpoint only works for PERIODIC and BUSINESS_EVENT_TRIGGERED
    parent campaigns. Calling it on a ONE_TIME campaign returns no results.

    Version resolution: MoEngage campaigns can be updated, creating new versions
    each with their own campaign ID and child executions. This function resolves
    the given ID to the latest version via the meta API before fetching executions,
    so passing any historical version ID always returns the current version's data.
    The resolved ID is returned as parent_campaign_id in the response.

    Sort: most recent sent_time first (API default).

    Args:
        parent_campaign_id: The parent campaign's ID (any version — resolved to latest).
        page: Page number (1-indexed).
        limit: Results per page (max 15, default 15).

    Returns:
        On success: {success: True, executions: [...], total_instances: int, page: int, limit: int, has_more: bool|None, parent_campaign_id: str, parent_dashboard_url: str}
        On API error: {success: False, error: str, status_code: int, api_response: str}
    """
    if not parent_campaign_id or not parent_campaign_id.strip():
        return {"success": False, "error": "parent_campaign_id is required and cannot be empty."}

    if page < 1:
        return {"success": False, "error": f"Invalid page: {page}. Must be >= 1."}
    if limit < 1 or limit > 15:
        return {"success": False, "error": f"Invalid limit: {limit}. Must be between 1 and 15."}

    # Resolve to latest version — MoEngage campaigns can have multiple versions,
    # each with its own campaign ID. The meta API always returns the current version's ID.
    resolution_warning = None
    meta_payload = {
        "request_id": str(uuid.uuid4()),
        "page": 1,
        "limit": 1,
        "include_child_campaigns": False,
        # True so version resolution still works for ARCHIVED parents — archived
        # campaigns are invisible to meta lookups otherwise and the resolution
        # would silently fall back to the (possibly stale) original ID.
        "include_archive_campaigns": True,
        "campaign_fields": {"id": parent_campaign_id},
    }
    meta_result = _api.get_meta(meta_payload)
    if meta_result["success"]:
        meta_raw = meta_result["response"]
        meta_list = meta_raw if isinstance(meta_raw, list) else (meta_raw.get("campaigns") or [] if isinstance(meta_raw, dict) else [])
        if meta_list and meta_list[0].get("campaign_id"):
            resolved_id = meta_list[0]["campaign_id"]
        else:
            resolved_id = parent_campaign_id
            resolution_warning = "Version resolution failed — using original ID"
    else:
        resolved_id = parent_campaign_id
        resolution_warning = "Version resolution failed — using original ID"

    safe_limit = min(limit, 15)
    payload = {
        "request_id": str(uuid.uuid4()),
        "page": page,
        "limit": safe_limit,
    }

    result = _api.get_child_executions(resolved_id, payload)
    if not result["success"]:
        return build_error_response(result)

    raw = result["response"]
    # total_instances is a top-level field in the response — NOT per execution record
    total_instances = raw.get("total_instances") if isinstance(raw, dict) else None
    raw_executions = raw.get("executions", []) if isinstance(raw, dict) else []

    # Curate to requested subset only
    base_url = _api.dashboard_base_url
    executions = []
    for ex in raw_executions:
        cid = ex.get("campaign_id")
        executions.append(
            {
                "campaign_id": cid,
                "dashboard_url": f"{base_url}/campaigns/{cid}",
                "sent_time": ex.get("sent_time"),
                "status": ex.get("status"),
            }
        )

    return {
        "success": True,
        "executions": executions,
        "total_instances": total_instances,
        "page": page,
        "limit": safe_limit,
        "has_more": (
            (page * safe_limit) < total_instances
            if total_instances is not None
            else None
        ),
        "parent_campaign_id": resolved_id,
        "parent_dashboard_url": f"{base_url}/campaigns/{resolved_id}",
        **({"resolution_warning": resolution_warning} if resolution_warning else {}),
    }
