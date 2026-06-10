"""compare_templates implementation — structured diff of two templates' text content."""

from moengage_mcp.content.email.tool_impl import _api
from moengage_mcp.content.email.html_cache import (
    cache_html,
    cache_meta,
    get_cached_html,
    get_cached_meta,
)


def compare_templates(
    template_a_id: str,
    template_b_id: str,
) -> dict:
    """Structured diff of two templates' text content (e.g. EN vs ES review).

    Args:
        template_a_id: external_template_id of template A.
        template_b_id: external_template_id of template B.

    Returns:
        Per-node comparison with match_type and summary statistics.
    """
    from moengage_mcp.content.email.html_analyzer import HtmlAnalyzer

    def _fetch_html(ext_id: str):
        html = get_cached_html(ext_id)
        if html:
            return html, get_cached_meta(ext_id) or {}
        result = _api.search(external_template_id=ext_id, include_html=True, entries=1)
        if not result.get("success") or not result.get("templates"):
            return None, {"error": f"Template {ext_id} not found"}
        t = result["templates"][0]
        basic = t.get("basic_details") or {}
        tmeta = t.get("meta_info") or {}
        h = basic.get("email_content", "")
        meta = {
            "name": tmeta.get("template_name") or t.get("template_name"),
            "subject": basic.get("subject") or t.get("subject"),
            "version": tmeta.get("template_version") or t.get("template_version"),
        }
        if h:
            cache_html(ext_id, h)
            cache_meta(ext_id, meta)
        return h, meta

    html_a, meta_a = _fetch_html(template_a_id)
    if not html_a:
        return {"success": False, "error": meta_a.get("error")}

    html_b, meta_b = _fetch_html(template_b_id)
    if not html_b:
        return {"success": False, "error": meta_b.get("error")}

    analyzer = HtmlAnalyzer()
    analysis_a = analyzer.parse(html_a)
    analysis_b = analyzer.parse(html_b)

    map_a = {n.id: n for n in analysis_a.content_nodes}
    map_b = {n.id: n for n in analysis_b.content_nodes}

    all_ids = list(dict.fromkeys(list(map_a.keys()) + list(map_b.keys())))

    comparison = []
    identical = skipped = changed = only_a = only_b = 0

    for node_id in all_ids:
        node_a = map_a.get(node_id)
        node_b = map_b.get(node_id)

        if node_a and node_b:
            if node_a.text == node_b.text:
                match_type = "identical"
                identical += 1
            else:
                match_type = "changed"
                changed += 1
        elif node_a:
            match_type = "only_in_a"
            only_a += 1
        else:
            match_type = "only_in_b"
            only_b += 1

        comparison.append(
            {
                "id": node_id,
                "context": (node_a or node_b).context,
                "text_a": node_a.text if node_a else None,
                "text_b": node_b.text if node_b else None,
                "match_type": match_type,
            }
        )

    return {
        "success": True,
        "template_a": {"external_template_id": template_a_id, **meta_a},
        "template_b": {"external_template_id": template_b_id, **meta_b},
        "comparison": comparison,
        "summary": {
            "total_nodes": len(all_ids),
            "identical": identical,
            "changed": changed,
            "only_in_a": only_a,
            "only_in_b": only_b,
        },
    }
