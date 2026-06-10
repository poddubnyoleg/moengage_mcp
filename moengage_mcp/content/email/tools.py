"""MCP tool registrations for the MoEngage Email Template domain.

All implementations live in tool_impl/. This module contains only the
register() function with thin @mcp.tool() wrappers.
"""

from typing import Any, Optional


def register(mcp) -> None:
    """Register all email template tools with the MCP server."""

    @mcp.tool()
    def build_email_template(
        title: str,
        components: list[dict[str, Any]],
        debug: bool = False,
        autofix: bool = False,
    ) -> dict:
        """Build and validate email template, returning structured preview (NO HTML).

        Each component is a dict with a "type" key and component-specific fields:
        - header: image_url (alias: logo_url), link_url — both required
        - title: text (required), level (1|2, default 1), align (default "left")
        - text: text (required), size ("default"|"small")
        - button: text, link (aliases: url, href) — both required; align (default "left")
        - spacer: height (px, default 16)
        - divider: no fields
        - image: image_url (aliases: url, src), link_url — both required
        - disclaimer: no fields (standard legal block)
        - footer: no fields (standard social + legal links block)
        - jinja_block: jinja_code (required; at most one per template, must be first)

        Layout rules enforced by validation: header, disclaimer, and footer are
        mandatory; buttons need a 16px spacer before and after; disclaimers need
        20px spacers. autofix=True repairs these mechanically (inserts isolation
        spacers, appends missing disclaimer/footer, merges double spacers) and
        reports what it did under autofix_applied — only a missing header cannot
        be autofixed.

        Returns a rich structured preview with:
        - structure: Ordered list of components with content previews
        - personalization: Jinja variables, user attributes, conditionals
        - summary: Auto-generated human-readable description
        - validation: Errors and warnings
        - component_count, html_bytes

        HTML is built internally but NOT returned (prevents context overflow).
        Use debug=True to save HTML to temp file for inspection.
        """
        from moengage_mcp.content.email.tool_impl.build import build_email_template as _impl

        return _impl(title, components, debug, autofix)

    @mcp.tool()
    def publish_template(
        title: str,
        components: list[dict[str, Any]],
        template_id: str,
        template_name: str,
        template_version: str,
        subject: str,
        sender_name: str,
        created_by: str,
        preview_text: Optional[str] = None,
        force: bool = False,
        debug: bool = False,
    ) -> dict:
        """Validate, build, and publish an email template to MoEngage.

        Runs TemplateValidator before publishing (unless force=True).
        Returns success status, external_template_id, and structured preview on success.
        HTML is never exposed to agent context.

        Use force=True to bypass validation.
        Use debug=True to save HTML to temp file for inspection.
        """
        from moengage_mcp.content.email.tool_impl.publish import publish_template as _impl

        return _impl(
            title=title,
            components=components,
            template_id=template_id,
            template_name=template_name,
            template_version=template_version,
            subject=subject,
            sender_name=sender_name,
            created_by=created_by,
            preview_text=preview_text,
            force=force,
            debug=debug,
        )

    @mcp.tool()
    def update_template(
        title: str,
        components: list[dict[str, Any]],
        external_template_id: str,
        template_name: str,
        template_version: str,
        subject: str,
        sender_name: str,
        updated_by: str,
        preview_text: Optional[str] = None,
        force: bool = False,
        debug: bool = False,
    ) -> dict:
        """Validate, build, and update an existing email template in MoEngage.

        Runs TemplateValidator before updating (unless force=True).
        Returns success status, external_template_id, and structured preview on success.
        HTML is never exposed to agent context.

        Requires external_template_id from MoEngage (obtain via search_templates).
        Use force=True to bypass validation.
        Use debug=True to save HTML to temp file for inspection.
        """
        from moengage_mcp.content.email.tool_impl.update import update_template as _impl

        return _impl(
            title=title,
            components=components,
            external_template_id=external_template_id,
            template_name=template_name,
            template_version=template_version,
            subject=subject,
            sender_name=sender_name,
            updated_by=updated_by,
            preview_text=preview_text,
            force=force,
            debug=debug,
        )

    @mcp.tool()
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
        """Search templates in MoEngage API with advanced filtering and pagination.

        Set include_html=False (default) for listing/counting to avoid context overflow.
        Only use include_html=True when inspecting the actual HTML of a specific template.

        Filters:
        - template_name: Partial match on template name
        - template_id: Exact match on custom template identifier
        - external_template_id: Exact match on MoEngage UUID
        - template_source: ["API"] for programmatic, ["MOENGAGE"] for dashboard-created
        - template_type: ["CUSTOM"] for user-created, ["PRE_BUILT"] for MoEngage templates
        - version: Exact version string
        - created_by / updated_by: Filter by email addresses

        Sorting: sort_by ("template_name", "last_modified_date"), sort_order ("ASCENDING", "DESCENDING")

        Pagination: page (1-indexed), entries (default 10, max 15). Response includes has_more.

        Returns dict with success, templates, total, page, entries, has_more.
        """
        from moengage_mcp.content.email.tool_impl.search import search_templates as _impl

        return _impl(
            template_name=template_name,
            template_id=template_id,
            external_template_id=external_template_id,
            page=page,
            entries=entries,
            template_source=template_source,
            template_type=template_type,
            version=version,
            created_by=created_by,
            updated_by=updated_by,
            sort_by=sort_by,
            sort_order=sort_order,
            include_html=include_html,
        )

    @mcp.tool()
    def analyze_template(
        external_template_id: str,
        version: int,
    ) -> dict:
        """Fetch existing template from MoEngage, parse HTML, return structured content map (NO HTML).

        Both parameters are required — together they pin the exact template revision to fetch.
        Never omit version: without it the wrong revision may be fetched and cached, causing
        localize_template to patch the wrong HTML.

        Provides ~8:1 compression vs raw HTML. Agent sees structured text nodes instead of HTML.

        Returns:
        - template_meta: name, id, version, subject, sender, preview_text
        - content_map: ordered list of {id, context, text, localizable, jinja_expressions, link?}
        - images: list of {id, context, url, alt_text, link_url}
        - structure_summary: one-line description
        - html_bytes: size metric

        The HTML is cached in-memory (15-min TTL) for subsequent localize_template / patch_template_text calls.
        """
        from moengage_mcp.content.email.tool_impl.analyze import analyze_template as _impl

        return _impl(
            external_template_id=external_template_id,
            version=version,
        )

    @mcp.tool()
    def localize_template(
        source_external_template_id: str,
        translations: list[dict[str, str]],
        target_locale: str,
        target_template_id: str,
        target_template_name: str,
        target_template_version: str,
        subject: str,
        sender_name: str,
        created_by: str,
        preview_text: Optional[str] = None,
        publish: bool = False,
        force: bool = False,
        image_overrides: Optional[list[dict]] = None,
        rtl: bool = False,
        source_version: Optional[int] = None,
    ) -> dict:
        """Create a localized version of an existing template for a target market.

        translations format: [{"id": "node_id", "translated_text": "<native copy>"}, ...]

        translated_text is the INNER content of the HTML element only — do not include the
        outer tag. The outer tag and all CSS attributes are preserved automatically.
        Inline HTML is supported: <strong>, <em>, <br>, <a href="..."> may be used freely.

        Jinja expression rules:
        - Preserve {{...}} structure exactly: variable names, filters, attribute keys
        - You MAY adapt the string VALUE inside |default('value') to sound natural
        - Do NOT modify {%...%} control flow expressions

        image_overrides: Optional list of image URL/alt swaps. Each entry:
          {"id": "img_0", "url": "...", "alt_text": "...", "link_url": "..."}.
          IDs come from analyze_template's images list.

        rtl: Set to True for right-to-left locales (Arabic, Hebrew, Farsi, etc.).

        source_version: Integer revision number from search_templates.
          Pass this to ensure the correct HTML version is fetched on cache miss.

        If publish=True and any localizable nodes have no translation, publishing is blocked.
        Set force=True to publish anyway.
        """
        from moengage_mcp.content.email.tool_impl.localize import localize_template as _impl

        return _impl(
            source_external_template_id=source_external_template_id,
            translations=translations,
            target_locale=target_locale,
            target_template_id=target_template_id,
            target_template_name=target_template_name,
            target_template_version=target_template_version,
            subject=subject,
            sender_name=sender_name,
            created_by=created_by,
            preview_text=preview_text,
            publish=publish,
            force=force,
            image_overrides=image_overrides or [],
            rtl=rtl,
            source_version=source_version,
        )

    @mcp.tool()
    def patch_template_text(
        external_template_id: str,
        patches: list[dict[str, str]],
        new_version: str,
        updated_by: str,
        subject: Optional[str] = None,
        publish: bool = False,
    ) -> dict:
        """Modify specific text nodes in an existing template without full rebuild.

        Useful for small copy edits (e.g. fix a typo, update a date) without
        reconstructing the entire component list.

        patches format: [{"id": "node_id", "new_text": "replacement text"}, ...]

        Set publish=True to update the template in MoEngage immediately.
        """
        from moengage_mcp.content.email.tool_impl.patch import patch_template_text as _impl

        return _impl(
            external_template_id=external_template_id,
            patches=patches,
            new_version=new_version,
            updated_by=updated_by,
            subject=subject,
            publish=publish,
        )

    @mcp.tool()
    def compare_templates(
        template_a_id: str,
        template_b_id: str,
    ) -> dict:
        """Structured diff of two templates' text content (e.g. EN vs ES review).

        Returns per-node comparison with match_type:
        - identical: text is the same in both
        - changed: text differs
        - only_in_a: node exists only in template A
        - only_in_b: node exists only in template B

        Args:
            template_a_id: external_template_id of template A (e.g. English original).
            template_b_id: external_template_id of template B (e.g. Spanish translation).
        """
        from moengage_mcp.content.email.tool_impl.compare import compare_templates as _impl

        return _impl(
            template_a_id=template_a_id,
            template_b_id=template_b_id,
        )

    @mcp.tool()
    def get_server_info() -> dict:
        """Return MCP server metadata including data_center and dashboard base URL."""
        from moengage_mcp.content.email.tool_impl.server_info import get_server_info as _impl

        return _impl()
