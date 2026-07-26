"""Search campaigns with filters and pagination."""
import datetime
import uuid
from typing import Optional, List

from moengage_mcp.campaigns.tool_impl import _api
from moengage_mcp.campaigns.tool_impl._builders import build_error_response

_VALID_CHANNELS = {"PUSH", "EMAIL", "SMS"}
_VALID_DELIVERY_TYPES = {
    "ONE_TIME", "PERIODIC", "EVENT_TRIGGERED",
    "BUSINESS_EVENT_TRIGGERED", "DEVICE_TRIGGERED",
    "LOCATION_TRIGGERED", "BROADCAST_LIVE_ACTIVITY",
}
# "ARCHIVED" is deliberately absent: the API 400s on it (verified live
# 2026-07-26). Archived campaigns have no status value of their own — they are
# reached only via include_archive_campaigns and keep their pre-archive status.
_VALID_STATUSES = {"ACTIVE", "SCHEDULED", "PAUSED", "SENT", "STOPPED"}


def _strip_html_content(obj):
    """Recursively replace html_content string values with a html_content_bytes size metric.

    Email campaign objects embed the full rendered HTML (10-20KB each) under
    campaign_content.content.email.html_content — and locale/variation-keyed
    paths for multi-locale campaigns. Walking the whole object catches every shape.
    """
    if isinstance(obj, dict):
        out = {}
        for key, value in obj.items():
            if key == "html_content" and isinstance(value, str):
                out["html_content_bytes"] = len(value.encode("utf-8"))
            else:
                out[key] = _strip_html_content(value)
        return out
    if isinstance(obj, list):
        return [_strip_html_content(item) for item in obj]
    return obj


def _collapse_push_content(campaign):
    """Collapse multi-locale PUSH content to a compact summary.

    PUSH campaigns embed a full title/message/advanced/buttons block for every
    locale × platform under campaign_content.content.{locale}.push.{android,ios}.
    Eight locales × two platforms is common and runs ~10KB per campaign — the push
    analogue of email html_content, but with no toggle until now. We keep the
    `default` locale's block in full (or the first locale present if there is no
    `default`), drop the remaining locales, and record `variations_stripped`
    (count) + `locales_stripped` (names). The full `locales` list and
    `variation_details` are preserved untouched. EMAIL content (content.email)
    has no locale-keyed push shape and is left alone. Set include_content=True to
    keep every locale.

    Returns a shallow copy with a rewritten campaign_content; the input is not
    mutated. Non-dict / unexpected shapes pass through unchanged.
    """
    if not isinstance(campaign, dict):
        return campaign
    cc = campaign.get("campaign_content")
    if not isinstance(cc, dict):
        return campaign
    content = cc.get("content")
    if not isinstance(content, dict):
        return campaign
    # Locale-keyed PUSH content only: each value is a dict carrying a "push" block.
    # EMAIL uses content.email (no "push" key), so this list comes back empty for it.
    push_locales = [k for k, v in content.items() if isinstance(v, dict) and "push" in v]
    if len(push_locales) <= 1:
        return campaign  # nothing to collapse (single-locale or non-push)

    keep = "default" if "default" in push_locales else push_locales[0]
    stripped = [k for k in push_locales if k != keep]

    new_content = {keep: content[keep]}
    # Preserve any non-push keys defensively (unexpected shapes shouldn't be dropped).
    for k, v in content.items():
        if k not in push_locales:
            new_content[k] = v

    new_cc = dict(cc)
    new_cc["content"] = new_content
    new_cc["variations_stripped"] = len(stripped)
    new_cc["locales_stripped"] = stripped
    new_cc["content_kept_locale"] = keep

    new_campaign = dict(campaign)
    new_campaign["campaign_content"] = new_cc
    return new_campaign


def _collect_filter_names(node, acc=None):
    """Walk a MoEngage filter/trigger tree and collect the attribute/action names it references.

    Targeting trees (segmentation_details.included_filters / excluded_filters,
    trigger_condition.included_filters) nest groups of filters arbitrarily deep, each leaf
    carrying a `name` (user/action attribute) or `action_name` (behavioral event). For a
    one-line "who's targeted" summary we only need the distinct names, not the full tree.
    Order-preserving, de-duplicated.
    """
    if acc is None:
        acc = []
    if isinstance(node, dict):
        for key in ("action_name", "name"):
            val = node.get(key)
            if isinstance(val, str) and val and val not in acc:
                acc.append(val)
        for value in node.values():
            _collect_filter_names(value, acc)
    elif isinstance(node, list):
        for item in node:
            _collect_filter_names(item, acc)
    return acc


def _summarize_campaign(campaign: dict) -> dict:
    """Project a campaign to a compact discovery shape (~a few hundred bytes).

    Drops content, the full segmentation/trigger trees, scheduling internals, control-group
    and conversion-goal blocks — the parts that make raw objects 4-10KB each and overflow
    the tool-call token cap on a 15-result page. Keeps identity + lifecycle + tags, plus a
    one-line segment_summary / trigger_summary listing the attribute/action names targeting
    references (via _collect_filter_names). Use for listing/discovery; for the full targeting
    tree call again with summary=False (the default).
    """
    if not isinstance(campaign, dict):
        return campaign
    basic = campaign.get("basic_details") or {}
    out = {
        "campaign_id": campaign.get("campaign_id"),
        "campaign_name": campaign.get("campaign_name") or basic.get("name"),
        "channel": campaign.get("channel"),
        "campaign_delivery_type": campaign.get("campaign_delivery_type"),
        "campaign_status": campaign.get("campaign_status") or campaign.get("status"),
        "tags": basic.get("tags"),
        "created_by": campaign.get("created_by"),
        "created_at": campaign.get("created_at"),
        "sent_time": campaign.get("sent_time"),
    }
    seg = campaign.get("segmentation_details")
    if isinstance(seg, dict):
        out["segment_summary"] = {
            "is_all_user_campaign": seg.get("is_all_user_campaign"),
            "custom_segment_id": seg.get("custom_segment_id"),
            "included_attrs": _collect_filter_names(seg.get("included_filters")),
            "excluded_attrs": _collect_filter_names(seg.get("excluded_filters")),
        }
    trig = campaign.get("trigger_condition")
    if isinstance(trig, dict):
        out["trigger_summary"] = {
            "trigger_actions": _collect_filter_names(trig.get("included_filters")),
            "trigger_delay_type": trig.get("trigger_delay_type"),
            "trigger_delay_value": trig.get("trigger_delay_value"),
            "trigger_relation": trig.get("trigger_relation"),
        }
    # Flow / parent linkage when the API populates it (often empty for standalone campaigns).
    for key in ("flow_id", "flow_name", "parent_id", "parent_campaign_id"):
        if campaign.get(key):
            out[key] = campaign.get(key)
    return {k: v for k, v in out.items() if v is not None}


def _add_canonical_aliases(campaign: dict) -> dict:
    """Add get_campaign_meta-style field aliases so both endpoints expose one canonical shape.

    Originals are kept — aliases are additive: campaign_name (from basic_details.name),
    campaign_status (from status), parent_campaign_id (from parent_id).
    """
    basic = campaign.get("basic_details")
    if isinstance(basic, dict) and "name" in basic:
        campaign.setdefault("campaign_name", basic["name"])
    if "status" in campaign:
        campaign.setdefault("campaign_status", campaign["status"])
    if "parent_id" in campaign:
        campaign.setdefault("parent_campaign_id", campaign["parent_id"])
    return campaign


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

    Returns {success, campaigns, page, limit, has_more} on success.
    campaigns: Raw campaign objects from MoEngage API — full CampaignDetailsResponse shape,
    except heavy content (collapsed unless include_content=True): email html_content is
    replaced by html_content_bytes, and multi-locale PUSH content keeps only the default
    locale (others dropped, with variations_stripped/locales_stripped recorded).
    Zero results is not an error — returns empty campaigns list with has_more: false.

    Args:
        channels: Filter by channel list e.g. ['EMAIL', 'PUSH', 'SMS'].
        delivery_type: Filter by delivery type. Valid values: ONE_TIME, PERIODIC, EVENT_TRIGGERED,
            BUSINESS_EVENT_TRIGGERED, DEVICE_TRIGGERED, LOCATION_TRIGGERED, BROADCAST_LIVE_ACTIVITY.
        status: List of statuses. Valid values: ACTIVE, SCHEDULED, PAUSED, SENT, STOPPED.
            (ARCHIVED is rejected — archived campaigns are reached via
            include_archive_campaigns and keep their pre-archive status.)
        created_by: Filter by creator email(s).
        created_date_from: ISO 8601 date — start of creation date range.
        created_date_to: ISO 8601 date — end of creation date range.
        campaign_id: Filter by exact campaign ID.
        name: Filter by campaign name (substring, case-insensitive — MoEngage handles matching).
        tags: Filter by tag list.
        page: Page number (1-indexed).
        limit: Results per page (capped at 15).
        include_child_campaigns: Include child executions in results.
        include_archive_campaigns: Include archived campaigns in results.
        include_content: Include full per-channel content in results (default False).
            When False, heavy content is collapsed to keep responses compact:
            email html_content -> html_content_bytes size metric (10-20KB each otherwise);
            multi-locale PUSH content -> only the `default` locale block is kept, the
            other locales dropped and reported via variations_stripped (count),
            locales_stripped (names), and content_kept_locale. Set True to keep every
            locale and the raw HTML.
        summary: Return a compact per-campaign projection instead of the full object
            (default False). Keeps campaign_id, campaign_name, channel,
            campaign_delivery_type, campaign_status, tags, created_by/at, sent_time, plus a
            one-line segment_summary / trigger_summary (the attribute/action names targeting
            references). Drops content and the full segmentation/trigger trees. Use for
            listing/discovery across many campaigns — a 15-result page stays well under the
            token cap; the full-object default can overflow it. For the complete targeting
            tree, call again with summary=False. Takes precedence over include_content.

    Returns:
        On success: {success: True, campaigns: [...], page: int, limit: int, has_more: bool}
        On API error: {success: False, error: str, status_code: int, api_response: str}

    Response field names (search endpoint):
        Key fields per campaign object: campaign_id, channel, campaign_delivery_type,
        status, basic_details.name. Canonical aliases campaign_name, campaign_status,
        and parent_campaign_id are added to every result for parity with get_campaign_meta
        (originals kept).

    ⚠ Casing: status and campaign_delivery_type values are **title-case** in the response
        (e.g. "Sent", "Active", "One Time"), NOT the uppercase used in filter params.
    """
    # Validate and normalize enum inputs
    if channels:
        channels = [c.upper() for c in channels]
        for ch in channels:
            if ch not in _VALID_CHANNELS:
                return {"success": False, "error": f"Invalid channel: '{ch}'. Valid: {', '.join(sorted(_VALID_CHANNELS))}"}
    if delivery_type:
        delivery_type = [d.upper() for d in delivery_type]
        for dt in delivery_type:
            if dt not in _VALID_DELIVERY_TYPES:
                return {"success": False, "error": f"Invalid delivery_type: '{dt}'. Valid: {', '.join(sorted(_VALID_DELIVERY_TYPES))}"}
    if status:
        status = [s.upper() for s in status]
        for st in status:
            if st == "ARCHIVED":
                return {
                    "success": False,
                    "error": (
                        "status 'ARCHIVED' is not accepted by the MoEngage API "
                        "(400, verified live). Archived campaigns have no status "
                        "value — pass include_archive_campaigns=true to include "
                        "them in results (they retain their last pre-archive "
                        "status, e.g. 'Paused')."
                    ),
                }
            if st not in _VALID_STATUSES:
                return {"success": False, "error": f"Invalid status: '{st}'. Valid: {', '.join(sorted(_VALID_STATUSES))}"}
    if limit < 1 or limit > 15:
        return {"success": False, "error": f"Invalid limit: {limit}. Must be between 1 and 15."}
    if page < 1:
        return {"success": False, "error": f"Invalid page: {page}. Must be >= 1."}

    # Build campaign_fields — all filters combine with AND logic
    campaign_fields = {}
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
    if campaign_id:
        campaign_fields["id"] = campaign_id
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

    result = _api.search(payload)
    if not result["success"]:
        return build_error_response(result)

    raw = result["response"]
    # API returns a list of campaign objects directly or wrapped — handle both shapes
    raw_list = raw if isinstance(raw, list) else (raw.get("campaigns") or [] if isinstance(raw, dict) else [])

    raw_list = [_add_canonical_aliases(c) for c in raw_list]
    if summary:
        # Compact projection: aliases first (so campaign_name/status resolve), then drop
        # everything heavy. Skips the content collapse entirely — content is dropped here.
        raw_list = [_summarize_campaign(c) for c in raw_list]
    elif not include_content:
        raw_list = [_strip_html_content(_collapse_push_content(c)) for c in raw_list]

    return {
        "success": True,
        "campaigns": raw_list,
        "page": page,
        "limit": safe_limit,
        # Heuristic: MoEngage search API does not return a total count.
        # False-positive on last page when total results is exact multiple of limit.
        "has_more": len(raw_list) == safe_limit,
    }
