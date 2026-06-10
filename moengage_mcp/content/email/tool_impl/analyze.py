"""analyze_template implementation — fetch template HTML and parse into content map."""

from moengage_mcp.content.email.tool_impl import _api
from moengage_mcp.content.email.html_cache import cache_html, cache_meta


def analyze_template(
    external_template_id: str,
    version: int,
) -> dict:
    """Fetch existing template from MoEngage, parse HTML, return structured content map.

    Both parameters are required — together they pin the exact template revision.
    The HTML is cached in-memory (15-min TTL) for subsequent localize/patch calls.

    Args:
        external_template_id: MoEngage UUID from search_templates.
        version: Integer revision number from search_templates.

    Returns:
        Dict with template_meta, content_map, images, structure_summary, html_bytes.
    """
    from moengage_mcp.content.email.html_analyzer import HtmlAnalyzer

    result = _api.search(
        external_template_id=external_template_id,
        external_template_version=version,
        include_html=True,
        entries=1,
    )

    if not result.get("success") or not result.get("templates"):
        return {
            "success": False,
            "error": "Template not found",
            "search_result": result,
        }

    template = result["templates"][0]
    basic = template.get("basic_details") or {}
    html = basic.get("email_content", "")

    if not html:
        return {"success": False, "error": "Template has no HTML content"}

    meta = template.get("meta_info") or {}
    ext_id = meta.get("external_template_id") or template.get(
        "external_template_id", ""
    )

    if ext_id:
        cache_html(ext_id, html)
        cache_meta(
            ext_id,
            {
                "name": meta.get("template_name") or template.get("template_name"),
                "subject": basic.get("subject") or template.get("subject"),
                "version": meta.get("template_version") or template.get("template_version"),
            },
        )

    analyzer = HtmlAnalyzer()
    analysis = analyzer.parse(html)

    return {
        "success": True,
        "template_meta": {
            "name": meta.get("template_name") or template.get("template_name"),
            "template_id": meta.get("template_id") or template.get("template_id"),
            "external_template_id": ext_id,
            "version": version,
            "subject": basic.get("subject") or template.get("subject"),
            "sender_name": basic.get("sender_name") or template.get("sender_name"),
            "preview_text": basic.get("preview_text") or template.get("preview_text"),
        },
        "content_map": [
            {
                "id": node.id,
                "context": node.context,
                "text": node.text,
                "localizable": node.localizable,
                "jinja_expressions": node.jinja_expressions,
                **({"link": node.link} if node.link else {}),
            }
            for node in analysis.content_nodes
        ],
        "images": [
            {
                "id": img.id,
                "context": img.context,
                "url": img.url,
                "alt_text": img.alt_text,
                "link_url": img.link_url,
            }
            for img in analysis.images
        ],
        "structure_summary": analysis.structure_summary,
        "html_bytes": analysis.html_bytes,
    }
