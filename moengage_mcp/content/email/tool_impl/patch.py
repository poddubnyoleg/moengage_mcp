"""patch_template_text implementation — modify specific text nodes without full rebuild."""

from typing import Optional

from moengage_mcp.content.email.tool_impl import _api
from moengage_mcp.content.email.html_cache import cache_html, cache_meta, get_cached_html


def patch_template_text(
    external_template_id: str,
    patches: list[dict[str, str]],
    new_version: str,
    updated_by: str,
    subject: Optional[str] = None,
    publish: bool = False,
) -> dict:
    """Modify specific text nodes in an existing template without full rebuild.

    Args:
        external_template_id: MoEngage UUID of the template to patch.
        patches: List of {id, new_text} dicts.
        new_version: New version string for the updated template.
        updated_by: Updater identifier.
        subject: Optional new subject line.
        publish: If True, update the template in MoEngage.

    Returns:
        Patch report with node counts, warnings, and optionally external_template_id.
    """
    from moengage_mcp.content.email.html_patcher import HtmlPatcher
    from moengage_mcp.content.email.html_analyzer import HtmlAnalyzer
    from moengage_mcp.content.email.schemas import PatchEntry, TranslationEntry
    from pydantic import TypeAdapter

    adapter = TypeAdapter(list[PatchEntry])
    parsed_patches = adapter.validate_python(patches)

    # Get HTML from cache if available; always fetch metadata from the API.
    html = get_cached_html(external_template_id)
    result = _api.search(
        external_template_id=external_template_id,
        include_html=not bool(html),
        entries=1,
    )
    if not result.get("success") or not result.get("templates"):
        return {"success": False, "error": "Template not found"}
    template = result["templates"][0]
    basic = template.get("basic_details") or {}
    meta = template.get("meta_info") or {}
    template_meta = {
        "template_name": meta.get("template_name") or template.get("template_name"),
        "sender_name": basic.get("sender_name") or template.get("sender_name"),
        "subject": basic.get("subject") or template.get("subject"),
        "preview_text": basic.get("preview_text") or template.get("preview_text"),
    }

    if not html:
        html = basic.get("email_content", "")
        if not html:
            return {"success": False, "error": "Template has no HTML content"}
        cache_html(external_template_id, html)
    cache_meta(
        external_template_id,
        {
            "name": template_meta["template_name"],
            "subject": template_meta["subject"],
            "version": meta.get("template_version") or template.get("template_version"),
        },
    )

    analyzer = HtmlAnalyzer()
    analysis = analyzer.parse(html)

    patcher = HtmlPatcher()
    translations = [
        TranslationEntry(id=p.id, translated_text=p.new_text) for p in parsed_patches
    ]
    patch_result = patcher.apply_translations(
        html, analysis.content_nodes, translations
    )

    report = {
        "success": patch_result.success,
        "patched_nodes": len(parsed_patches),
        "jinja_integrity": patch_result.jinja_integrity_ok,
        "warnings": patch_result.warnings,
        "errors": patch_result.errors,
    }

    if not patch_result.success:
        return report

    if publish:
        effective_subject = subject or template_meta.get("subject", "")
        update_result = _api.update(
            external_template_id=external_template_id,
            email_content=patch_result.patched_html,
            template_name=template_meta.get("template_name", ""),
            template_version=new_version,
            subject=effective_subject,
            sender_name=template_meta.get("sender_name", ""),
            updated_by=updated_by,
            preview_text=template_meta.get("preview_text"),
        )
        report["publish_result"] = update_result
        if update_result.get("success"):
            report["external_template_id"] = external_template_id
            cache_html(external_template_id, patch_result.patched_html)

    return report
