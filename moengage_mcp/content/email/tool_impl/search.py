"""search_templates implementation — query MoEngage template API."""

from typing import Optional

from moengage_mcp.content.email.tool_impl import _api


def search_templates(
    template_name: Optional[str] = None,
    template_id: Optional[str] = None,
    external_template_id: Optional[str] = None,
    page: int = 1,
    entries: int = 10,
    template_source: Optional[list[str]] = None,
    template_type: Optional[list[str]] = None,
    version: Optional[str] = None,
    created_by: Optional[list[str]] = None,
    updated_by: Optional[list[str]] = None,
    sort_by: Optional[str] = None,
    sort_order: Optional[str] = None,
    include_html: bool = False,
) -> dict:
    """Search templates in MoEngage API with filtering and pagination.

    Args:
        template_name: Filter by template name (partial match).
        template_id: Filter by template_id (exact match).
        external_template_id: Filter by external_template_id (exact match).
        page: Page number (1-indexed).
        entries: Results per page (max 15, default 10).
        template_source: Filter by source: ["API"] or ["MOENGAGE"].
        template_type: Filter by type: ["CUSTOM"] or ["PRE_BUILT"].
        version: Filter by specific version string.
        created_by: Filter by creator emails.
        updated_by: Filter by updater emails.
        sort_by: Sort field: "template_name", "last_modified_date", "last_modified_by".
        sort_order: Sort direction: "ASCENDING" or "DESCENDING".
        include_html: Include full HTML content (default False).

    Returns:
        Dict with success, templates list, total, page, entries, has_more.
    """
    return _api.search(
        page=page,
        entries=entries,
        template_name=template_name,
        template_id=template_id,
        external_template_id=external_template_id,
        template_source=template_source,
        template_type=template_type,
        version=version,
        created_by=created_by,
        updated_by=updated_by,
        sort_by=sort_by,
        sort_order=sort_order,
        include_html=include_html,
    )
