"""Bulk campaign status change — STOP, PAUSE, or RESUME 1-10 campaigns in a single API call."""

import uuid
from typing import List

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._builders import build_error_response


def change_campaign_status(
    action: str,
    campaign_ids: List[str],
) -> dict:
    """Change the lifecycle state of one or more campaigns in a single MoEngage API call.

    MoEngage processes the full list server-side in one request. If the API call fails
    the entire batch is considered failed (single-call semantics). Results are always
    collected per-campaign for consistent response shape.

    Args:
        action: Lifecycle action — must be STOP, PAUSE, or RESUME.
            STOP: Only valid for ONE_TIME campaigns in SCHEDULED state. Fails if the
                  campaign is already Active or has passed that state.
            PAUSE/RESUME: Valid for Email and Push campaigns with delivery types PERIODIC,
                          EVENT_TRIGGERED, DEVICE_TRIGGERED, or LOCATION_TRIGGERED.
                  PAUSE caveat (verified live): for EVENT/DEVICE/LOCATION_TRIGGERED
                  campaigns that have not yet reached start_time, PAUSE returns success
                  but does NOT take effect — the campaign stays Scheduled and arms at
                  start_time anyway. To hold such a campaign, move start_time into the
                  future via update_campaign. PERIODIC pauses correctly pre-start.
        campaign_ids: List of campaign IDs to act on — must contain 1 to 10 IDs.

    Returns:
        On success:
            {success: True, results: [{campaign_id: str, success: True, dashboard_url: str}, ...]}
        On validation error:
            {success: False, error: str}
        On API failure:
            {success: False, error: str, results: [{campaign_id: str, success: False, error: str}, ...], api_response: str}
    """
    # Validate action
    action_upper = action.upper()
    if action_upper not in {"STOP", "PAUSE", "RESUME"}:
        return {
            "success": False,
            "error": f"action must be STOP, PAUSE, or RESUME, got: {action!r}",
        }

    # Validate campaign_ids — must be a non-empty list of at most 10 IDs
    if not campaign_ids or len(campaign_ids) > 10:
        return {
            "success": False,
            "error": "campaign_ids must contain 1-10 campaign IDs",
        }

    # Validate each campaign_id is a non-empty string
    if any(not isinstance(cid, str) or not cid.strip() for cid in campaign_ids):
        return {
            "success": False,
            "error": "Each campaign_id must be a non-empty string",
        }

    # Single API call — MoEngage processes the full list server-side
    payload = {
        "request_id": str(uuid.uuid4()),
        "action": action_upper,
        "campaign_ids": campaign_ids,
    }
    result = _api.change_status(payload)

    if result["success"]:
        # HTTP 200 with no body — build per-campaign success entries
        results = [
            {
                "campaign_id": cid,
                "success": True,
                "dashboard_url": f"{_api.dashboard_base_url}/campaigns/{cid}",
            }
            for cid in campaign_ids
        ]
        return {"success": True, "results": results}

    # API rejected the whole batch — all IDs are failed
    error_msg = result.get("error", "Unknown error")
    results = [
        {"campaign_id": cid, "success": False, "error": error_msg}
        for cid in campaign_ids
    ]
    resp = build_error_response(result)
    resp["error"] = f"All {len(campaign_ids)} campaign(s) failed: {error_msg}"
    resp["results"] = results
    return resp
