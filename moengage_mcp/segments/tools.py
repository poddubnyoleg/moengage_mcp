"""MCP tool registrations for the MoEngage Custom Segments domain.

Thin @mcp.tool() wrappers over SegmentAPI. Segments created here are FILTER
segments (live queries, re-evaluated at use time), the kind campaign targeting
references via custom_segment_id.

Known API limitations (documented, not bugs):
- No endpoint returns a segment's USER COUNT — size is dashboard-only. A common
  pattern is creating an "executed event X in the last N days" segment purely to
  read its size on the dashboard (e.g. to verify a new event is arriving).
- Deletion is archive-only (v2 endpoint); archived segments are purged ~30 days later.
"""

from typing import Optional


def _get_api():
    """Lazily construct the shared SegmentAPI — mirrors the campaigns domain,
    where missing credentials surface on the first tool call, never at server
    startup (an eager constructor here would kill the whole server on import)."""
    global _api
    if _api is None:
        from moengage_mcp.segments.segment_api import SegmentAPI

        _api = SegmentAPI()
    return _api


_api = None


def register(mcp) -> None:
    """Register all segment tools with the MCP server."""

    @mcp.tool()
    def create_custom_segment(
        name: str,
        action_name: Optional[str] = None,
        min_count: int = 1,
        lookback_days: int = 7,
        included_filters: Optional[dict] = None,
    ) -> dict:
        """Create a MoEngage filter segment (POST /v3/custom-segments).

        Two modes:
        1. Event shortcut — pass action_name (+ optional min_count / lookback_days):
           builds "executed <action_name> at least <min_count> times in the last
           <lookback_days> days". Covers the common cases: campaign audiences by
           behavior, and verifying a newly-instrumented event is arriving (create
           the segment, read its user count on the dashboard — the API exposes no
           count).
        2. Full control — pass included_filters (the complete MoEngage filter tree:
           {"filter_operator": "and"|"or", "filters": [...]} with filter_type
           "actions" / "user_attributes" / "custom_segments" entries). action_name
           is ignored when included_filters is given.

        name: Unique segment name. Both name AND definition must be unique —
              a duplicate of either returns HTTP 409.

        ⚠ Attribute resolvability: if the segment will be referenced from CAMPAIGN
        targeting, filter only on attributes resolvable in the workspace catalog —
        the campaign validator rejects segments built on internal names like
        USER_ATTRIBUTE_UNIQUE_ID ("category: None") even though this API accepts
        them. Prefer real tracked attributes (verify via a live campaign's
        segmentation_details in search_campaigns).
        action_name: Event name for the shortcut mode (e.g. "app_opened").
        min_count: Minimum executions within the window (shortcut mode, default 1).
        lookback_days: Relative-past window in days (shortcut mode, default 7).
        included_filters: Full filter tree overriding the shortcut.

        Returns {success, segment: {id, name, description}, dashboard_hint} on
        success. Rate limits: 50/min, 200/hr, 1000/day. Segments land in the
        Default Team (the API has no team scoping).
        """
        if included_filters is None:
            if not action_name:
                return {
                    "success": False,
                    "error": "Provide either action_name (event shortcut) or included_filters (full tree).",
                }
            if min_count < 1 or lookback_days < 1:
                return {
                    "success": False,
                    "error": "min_count and lookback_days must be >= 1.",
                }
            included_filters = {
                "filter_operator": "and",
                "filters": [
                    {
                        "filter_type": "actions",
                        "action_name": action_name,
                        "executed": True,
                        "execution": {"type": "atleast", "count": min_count},
                        "primary_time_range": {
                            "type": "inTheLast",
                            "value_type": "relative_past",
                            "value": str(lookback_days),
                            "period_unit": "days",
                        },
                        "attributes": {"filter_operator": "and", "filters": []},
                    }
                ],
            }

        api = _get_api()
        result = api.create({"name": name, "included_filters": included_filters})
        if not result.get("success"):
            return result

        seg = (result.get("response") or {}).get("data")
        if not isinstance(seg, dict) or not seg.get("id"):
            # 2xx without an addressable id — fail loudly rather than report a
            # success the caller can't act on (can't target, can't archive).
            return {
                "success": False,
                "error": "Segment API returned success but no segment id — inspect api_response.",
                "api_response": result.get("response"),
            }
        return {
            "success": True,
            "segment": {
                "id": seg.get("id"),
                "name": seg.get("name"),
                "description": seg.get("description"),
            },
            "dashboard_hint": (
                f"User count is not exposed via API — see the segment on the dashboard: "
                f"{api.dashboard_base_url} → Segment → Custom Segments → '{seg.get('name')}'"
            ),
        }

    @mcp.tool()
    def get_custom_segment(segment_id: Optional[str] = None) -> dict:
        """Get one custom segment by id, or list all custom segments.

        segment_id: Segment id (from create_custom_segment or the list). Omit to
                    list every custom segment in the workspace.

        Get-by-id returns the full record including included_filters; the list
        is a compact projection (id, name, description, source, created_time) —
        full filter trees across a whole workspace would overflow the response
        cap, the same failure search_campaigns' summary mode exists for. NOTE:
        no user-count field exists in the API — segment sizes are visible only
        on the dashboard.
        """
        api = _get_api()
        if segment_id:
            return api.get(segment_id)

        result = api.list()
        if not result.get("success"):
            return result
        data = (result.get("response") or {}).get("data")
        if not isinstance(data, list):
            return result
        return {
            "success": True,
            "count": len(data),
            "segments": [
                {
                    "id": s.get("id"),
                    "name": s.get("name"),
                    "description": s.get("description"),
                    "source": s.get("source"),
                    "created_time": s.get("created_time"),
                }
                for s in data
                if isinstance(s, dict)
            ],
        }

    @mcp.tool()
    def archive_custom_segment(
        cs_id: Optional[str] = None,
        name: Optional[str] = None,
        unarchive: bool = False,
    ) -> dict:
        """Archive (or restore) a custom segment — MoEngage has no hard delete.

        Archiving removes the segment from active use; MoEngage purges archived
        segments permanently after ~30 days. Use for cleaning up temporary
        segments (e.g. event-verification ones). A segment referenced by an
        active campaign should not be archived.

        cs_id: Segment id. Takes precedence when both are given.
        name: Segment name (alternative to cs_id).
        unarchive: True restores a previously archived segment instead.
        """
        if not cs_id and not name:
            return {"success": False, "error": "Provide cs_id or name."}
        api = _get_api()
        return api.unarchive(cs_id, name) if unarchive else api.archive(cs_id, name)
