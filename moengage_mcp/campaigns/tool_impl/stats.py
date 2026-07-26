"""get_campaign_stats implementation — fetch campaign performance statistics."""

import datetime
import uuid
from typing import Optional, List

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._builders import build_error_response


_VALID_ATTRIBUTION_TYPES = {
    "VIEW_THROUGH",
    "CLICK_THROUGH",
    "IN_SESSION",
    "TOTAL_CONVERSIONS",
    "CLICK_CONVERSIONS",
}

_VALID_METRIC_TYPES = {"TOTAL", "UNIQUE"}


def get_campaign_stats(
    start_date: str,
    end_date: str,
    attribution_type: str,
    metric_type: str,
    campaign_ids: Optional[List[str]] = None,
    offset: int = 0,
    limit: int = 10,
) -> dict:
    """Fetch performance statistics for campaigns from MoEngage.

    Both start_date and end_date are REQUIRED — the MoEngage stats API has no
    lifetime summary mode. The date range cannot exceed 30 days.

    The stats endpoint (POST /campaign-stats) is channel-agnostic — it returns
    stats for all channels (EMAIL, PUSH, etc.) in a single call. To filter by
    channel, filter the returned `data` dict by examining each campaign's
    `platforms` key.

    Returns per-campaign stats grouped by platform -> locale -> variation, including:
    - performance_stats: attempted, sent, failed, bounced, impression, click, opened,
      delivered, read, closed_click, unsubscribe, ctr, delivery_rate, read_rate,
      sent_rate, failure_rate, eligible_users, complaint, hard_bounce, soft_bounce,
      open_rate, ctor, unsub_rate, bounce_rate, complaints_rate, successfully_synced
    - delivery_funnel: reachable_users_in_segment, segment_after_uninstall, after_fc,
      users_after_dup, sent, user_devices, impressions, and more
    - conversion_goal_stats: per-goal conversions, cvr, uplift, revenue, ARPU
    - failure_breakdown: categorized delivery failures

    Rate limit: 100 requests/minute (separate from campaign create/update limits).

    Pagination: Use offset/limit to paginate when total_campaigns > limit.
    Max 10 campaign_ids per call — pass campaign_ids=None to get stats for ALL
    campaigns in the date range.

    Args:
        start_date: Start of stats window — YYYY-MM-DD format (required).
        end_date: End of stats window — YYYY-MM-DD format (required). Max 30 days
                  from start_date.
        attribution_type: Conversion attribution model. One of:
                          VIEW_THROUGH, CLICK_THROUGH, IN_SESSION,
                          TOTAL_CONVERSIONS, CLICK_CONVERSIONS.
        metric_type: Counting mode — TOTAL (all events) or UNIQUE (per-user).
        campaign_ids: Optional list of campaign IDs to filter stats (max 10 per call).
                      Omit to get stats for all campaigns in the date range.
        offset: Pagination offset (0-indexed). Default 0.
        limit: Results per page (max 10). Default 10.

    Returns:
        On success: {
            success: True,
            response_id: str,
            total_campaigns: int,
            current_page: int,
            total_pages: int,
            data: dict  -- keyed by campaign_id, values are per-platform stat arrays
        }
        On validation error: {success: False, error: str}
        On API error: {success: False, error: str, status_code: int, api_response: str}
    """
    # Validate attribution_type
    attr_upper = attribution_type.upper()
    if attr_upper not in _VALID_ATTRIBUTION_TYPES:
        return {
            "success": False,
            "error": (
                f"Invalid attribution_type: '{attribution_type}'. "
                f"Must be one of: {', '.join(sorted(_VALID_ATTRIBUTION_TYPES))}"
            ),
        }

    # Validate metric_type
    metric_upper = metric_type.upper()
    if metric_upper not in _VALID_METRIC_TYPES:
        return {
            "success": False,
            "error": (
                f"Invalid metric_type: '{metric_type}'. "
                f"Must be one of: {', '.join(sorted(_VALID_METRIC_TYPES))}"
            ),
        }

    # Validate date format (YYYY-MM-DD)
    for field_name, field_val in (("start_date", start_date), ("end_date", end_date)):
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

    # Validate 30-day range
    start_dt = datetime.datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.datetime.strptime(end_date, "%Y-%m-%d")
    delta_days = (end_dt - start_dt).days
    if delta_days < 0:
        return {
            "success": False,
            "error": f"start_date '{start_date}' must not be after end_date '{end_date}'.",
        }
    if delta_days > 30:
        return {
            "success": False,
            "error": (
                f"Date range of {delta_days} days exceeds the 30-day maximum. "
                "Split into multiple calls if you need a longer window."
            ),
        }

    # Validate campaign_ids count (max 10 per API docs)
    if campaign_ids is not None and len(campaign_ids) > 10:
        return {
            "success": False,
            "error": (
                f"Too many campaign_ids: {len(campaign_ids)}. "
                "Maximum 10 campaign IDs per call. Use offset/limit to paginate for more."
            ),
        }

    # Validate pagination bounds
    if limit < 1 or limit > 10:
        return {
            "success": False,
            "error": f"Invalid limit: {limit}. Must be between 1 and 10.",
        }
    if offset < 0:
        return {
            "success": False,
            "error": f"Invalid offset: {offset}. Must be >= 0.",
        }

    # Build request payload
    safe_limit = min(limit, 10)
    payload = {
        "request_id": str(uuid.uuid4()),
        "start_date": start_date,
        "end_date": end_date,
        "attribution_type": attr_upper,
        "metric_type": metric_upper,
        "offset": offset,
        "limit": safe_limit,
    }
    if campaign_ids:
        payload["campaign_ids"] = campaign_ids

    result = _api.get_stats(payload)
    if not result["success"]:
        return build_error_response(result)

    # Return full raw API response (no curation per locked decision)
    raw = result["response"]
    response = {
        "success": True,
        "response_id": raw.get("response_id"),
        "total_campaigns": raw.get("total_campaigns"),
        "current_page": raw.get("current_page"),
        "total_pages": raw.get("total_pages"),
        "data": raw.get("data", {}),
    }
    if _has_countless_goal_stats(response["data"]):
        response["hint"] = (
            "At least one conversion_goal_stats entry in this response carries a "
            "goal name with no numeric fields. That MAY be an attribution-mode "
            "artifact rather than zero conversions — some attribution_type/"
            "metric_type combinations (observed live: TOTAL_CONVERSIONS + UNIQUE) "
            "omit the numbers entirely. Before concluding a campaign converted "
            "nobody, re-query with another combination (CLICK_THROUGH + TOTAL is "
            "known to populate them; note its CVR denominator is clicks, not "
            "sends)."
        )
    return response


# Numeric fields a populated goal entry may carry (per API docs: conversions,
# cvr, uplift, revenue, ARPU; observed live: total, unique). Compared
# case-insensitively — an entry with none of them is name-only.
_GOAL_COUNT_FIELDS = {"total", "unique", "conversions", "cvr", "revenue", "uplift", "arpu"}


def _has_countless_goal_stats(node) -> bool:
    """True if any conversion_goal_stats entry carries a goal with no numeric fields."""
    if isinstance(node, dict):
        for key, val in node.items():
            if key == "conversion_goal_stats" and isinstance(val, list):
                for goal in val:
                    if isinstance(goal, dict) and goal and not any(
                        str(k).lower() in _GOAL_COUNT_FIELDS for k in goal
                    ):
                        return True
            elif _has_countless_goal_stats(val):
                return True
    elif isinstance(node, list):
        return any(_has_countless_goal_stats(item) for item in node)
    return False
