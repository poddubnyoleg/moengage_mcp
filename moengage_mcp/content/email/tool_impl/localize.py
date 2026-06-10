"""localize_template implementation — apply translations and publish as new market variant."""

from typing import Optional

from moengage_mcp.content.email.tool_impl import _api
from moengage_mcp.content.email.html_cache import cache_html, cache_meta, get_cached_html
from moengage_mcp.content.email.rtl import apply_rtl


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
    image_overrides: list[dict] = [],
    rtl: bool = False,
    source_version: Optional[int] = None,
) -> dict:
    """Apply localized copy to an existing template's text nodes, publish as a new market variant.

    Args:
        source_external_template_id: MoEngage UUID of the source template.
        translations: List of {id, translated_text} dicts.
        target_locale: Locale code (e.g. "es", "de", "fr").
        target_template_id: Custom template_id for the new localized template.
        target_template_name: Human-readable name for the new template.
        target_template_version: Version string (e.g. "v1.0").
        subject: Email subject line (in target locale).
        sender_name: Sender name.
        created_by: Creator email.
        preview_text: Inbox preview text (in target locale).
        publish: If True, publish the localized template to MoEngage.
        force: If True, publish even when some nodes have no localized copy.
        image_overrides: Optional list of image URL/alt/link swaps.
        rtl: If True, inject RTL CSS and dir="rtl" for Arabic/Hebrew locales.
        source_version: Integer revision number of the source template.

    Returns:
        Localization report with node counts, warnings, and optionally external_template_id.
    """
    from moengage_mcp.content.email.html_patcher import HtmlPatcher, PatchResult
    from moengage_mcp.content.email.localization_validator import LocalizationValidator
    from moengage_mcp.content.email.schemas import TranslationEntry
    from pydantic import TypeAdapter

    adapter = TypeAdapter(list[TranslationEntry])
    parsed_translations = adapter.validate_python(translations)

    # Get HTML — try cache first, then fetch from API
    html = get_cached_html(source_external_template_id)
    if not html:
        result = _api.search(
            external_template_id=source_external_template_id,
            external_template_version=source_version,
            include_html=True,
            entries=1,
        )
        if not result.get("success") or not result.get("templates"):
            return {"success": False, "error": "Source template not found"}
        template = result["templates"][0]
        html = (template.get("basic_details") or {}).get("email_content", "")
        if not html:
            return {"success": False, "error": "Source template has no HTML content"}
        cache_html(source_external_template_id, html)
        src_basic = template.get("basic_details") or {}
        src_meta = template.get("meta_info") or {}
        cache_meta(
            source_external_template_id,
            {
                "name": src_meta.get("template_name") or template.get("template_name"),
                "subject": src_basic.get("subject") or template.get("subject"),
                "version": src_meta.get("template_version") or template.get("template_version"),
            },
        )

    from moengage_mcp.content.email.html_analyzer import HtmlAnalyzer

    analyzer = HtmlAnalyzer()
    analysis = analyzer.parse(html)

    lv = LocalizationValidator()
    validation_report = lv.validate_completeness(
        analysis.content_nodes, parsed_translations
    )

    patcher = HtmlPatcher()
    patch_result = patcher.apply_translations(
        html, analysis.content_nodes, parsed_translations
    )

    image_patch_failures: list[str] = []
    if image_overrides:
        from moengage_mcp.content.email.schemas import ImageOverrideEntry

        parsed_overrides = TypeAdapter(list[ImageOverrideEntry]).validate_python(
            image_overrides
        )
        patched_html, img_warnings = patcher.apply_image_overrides(
            patch_result.patched_html, analysis.images, parsed_overrides
        )
        image_patch_failures = img_warnings
        patch_result = PatchResult(
            success=patch_result.success,
            patched_html=patched_html,
            jinja_integrity_ok=patch_result.jinja_integrity_ok,
            warnings=patch_result.warnings + img_warnings,
            errors=patch_result.errors,
        )

    if rtl:
        rtl_html = apply_rtl(patch_result.patched_html)
        patch_result = PatchResult(
            success=patch_result.success,
            patched_html=rtl_html,
            jinja_integrity_ok=patch_result.jinja_integrity_ok,
            warnings=patch_result.warnings,
            errors=patch_result.errors,
        )

    _FRAGMENT_NOT_FOUND = "original fragment not found in HTML"
    patch_failures = [w for w in patch_result.warnings if _FRAGMENT_NOT_FOUND in w]

    report = {
        "success": patch_result.success,
        "locale": target_locale,
        "total_nodes": validation_report["total_localizable"],
        "translated_nodes": validation_report["translated_count"],
        "skipped_nodes": validation_report["missing_count"],
        "missing_ids": validation_report["missing_ids"],
        "jinja_integrity": patch_result.jinja_integrity_ok,
        "warnings": patch_result.warnings,
        "errors": patch_result.errors,
    }

    if patch_failures:
        report["patch_failures"] = patch_failures
        report["patch_failure_count"] = len(patch_failures)

    if image_patch_failures:
        report["image_patch_failures"] = image_patch_failures
        report["image_patch_failure_count"] = len(image_patch_failures)

    if not patch_result.success:
        return report

    if (
        publish
        and not force
        and (validation_report["missing_count"] > 0 or patch_failures)
    ):
        missing_node_details = [
            {"id": n.id, "context": n.context, "text": n.text[:120]}
            for n in analysis.content_nodes
            if n.localizable and n.id in set(validation_report["missing_ids"])
        ]
        error_parts = []
        if validation_report["missing_count"] > 0:
            error_parts.append(
                f"{validation_report['missing_count']} localizable node(s) have no translation."
            )
        if patch_failures:
            error_parts.append(
                f"{len(patch_failures)} node(s) had translations but their HTML fragment was not "
                f"found — see patch_failures for details."
            )
        return {
            **report,
            "success": False,
            "error": " ".join(error_parts)
            + " Fix the issues above and retry, or set force=True to publish anyway.",
            "missing_nodes": missing_node_details,
        }

    if publish:
        import uuid as _uuid

        unique_template_id = f"{target_template_id}_{_uuid.uuid4().hex[:8]}"
        create_result = _api.create(
            email_content=patch_result.patched_html,
            template_id=unique_template_id,
            template_name=target_template_name,
            template_version=target_template_version,
            subject=subject,
            sender_name=sender_name,
            created_by=created_by,
            preview_text=preview_text,
        )
        report["template_id_used"] = unique_template_id
        report["publish_result"] = create_result
        if create_result.get("success"):
            report["external_template_id"] = create_result.get("external_template_id")
            cache_html(report["external_template_id"], patch_result.patched_html)

    return report
