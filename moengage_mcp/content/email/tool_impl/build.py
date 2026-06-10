"""build_email_template implementation — validate + build + return structured preview."""

from typing import Any

from moengage_mcp.content.email.tool_impl import _validator
from moengage_mcp.content.email.template_factory.template_builder import EmailTemplateBuilder
from moengage_mcp.content.email.template_factory.template_preview import generate_preview
from moengage_mcp.content.email.template_factory.components import (
    create_button,
    create_disclaimer,
    create_divider,
    create_footer,
    create_header,
    create_image,
    create_jinja_block,
    create_spacer,
    create_text,
    create_title,
)

# HTML markers used to verify required components in built HTML
_HTML_MARKERS = {
    "header": 'class="image_block block-2"',
    "disclaimer": "<strong>Disclaimer</strong>",
    "footer": "background-color:#19033a",
}

# Map component type to its create function
_COMPONENT_BUILDERS = {
    "header": lambda c: create_header(image_url=c.image_url, link_url=c.link_url),
    "title": lambda c: create_title(text=c.text, level=c.level, align=c.align),
    "text": lambda c: create_text(text=c.text, size=c.size),
    "button": lambda c: create_button(text=c.text, link=c.link, align=c.align),
    "spacer": lambda c: create_spacer(height=c.height),
    "divider": lambda c: create_divider(),
    "image": lambda c: create_image(image_url=c.image_url, link_url=c.link_url),
    "disclaimer": lambda c: create_disclaimer(),
    "footer": lambda c: create_footer(),
    "jinja_block": lambda c: create_jinja_block(jinja_code=c.jinja_code),
}


def components_to_html(title: str, components: list) -> str:
    """Build HTML from a list of parsed Component objects."""
    builder = EmailTemplateBuilder(title=title)
    for comp in components:
        build_fn = _COMPONENT_BUILDERS[comp.type]
        builder.add_component(build_fn(comp))
    return builder.build()


def validation_to_dict(result) -> dict:
    """Convert ValidationResult to a serializable dict."""
    return {
        "valid": result.valid,
        "errors": [
            {
                "severity": i.severity,
                "rule": i.rule,
                "message": i.message,
                "component_index": i.component_index,
            }
            for i in result.errors
        ],
        "warnings": [
            {
                "severity": i.severity,
                "rule": i.rule,
                "message": i.message,
                "component_index": i.component_index,
            }
            for i in result.warnings
        ],
    }


def validate_html_structure(html: str) -> list[str]:
    """Check built HTML for required component markers."""
    missing = []
    for component, marker in _HTML_MARKERS.items():
        if marker not in html:
            missing.append(f"Missing required component in HTML: {component}")
    return missing


def _autofix_components(components: list) -> tuple[list, list[str]]:
    """Repair structural validation errors the fix for which is mechanical.

    Inserts isolation spacers around buttons (16px) and disclaimers (20px),
    appends a missing footer, inserts a missing disclaimer before the footer,
    and merges consecutive spacers (keeping the larger height).

    Conservative by design: never inserts a spacer adjacent to a divider (the
    isolation and divider-adjacency rules conflict there — that layout stays an
    error) and never synthesizes a header (its image/link can't be invented).
    """
    from moengage_mcp.content.email.schemas import (
        DisclaimerComponent,
        FooterComponent,
        SpacerComponent,
    )

    actions: list[str] = []
    comps = list(components)

    types = {c.type for c in comps}
    if "footer" not in types:
        comps.append(FooterComponent())
        actions.append("appended missing footer")
    if "disclaimer" not in types:
        footer_idx = next(i for i, c in enumerate(comps) if c.type == "footer")
        comps.insert(footer_idx, DisclaimerComponent())
        actions.append("inserted missing disclaimer before footer")

    isolation_heights = {"button": 16, "disclaimer": 20}
    i = 0
    while i < len(comps):
        ctype = comps[i].type
        if ctype in isolation_heights:
            height = isolation_heights[ctype]
            prev = comps[i - 1] if i > 0 else None
            if (prev is None or prev.type not in ("spacer", "divider")):
                comps.insert(i, SpacerComponent(height=height))
                actions.append(f"inserted {height}px spacer before {ctype}")
                i += 1
            nxt = comps[i + 1] if i + 1 < len(comps) else None
            if (nxt is None or nxt.type not in ("spacer", "divider")):
                comps.insert(i + 1, SpacerComponent(height=height))
                actions.append(f"inserted {height}px spacer after {ctype}")
        i += 1

    merged: list = []
    for comp in comps:
        if merged and comp.type == "spacer" and merged[-1].type == "spacer":
            merged[-1] = SpacerComponent(height=max(comp.height, merged[-1].height))
            actions.append("merged consecutive spacers")
        else:
            merged.append(comp)

    return merged, actions


def build_email_template(
    title: str,
    components: list[dict[str, Any]],
    debug: bool = False,
    autofix: bool = False,
) -> dict:
    """Build and validate email template, returning structured preview (NO HTML).

    Args:
        title: Email template title (used in HTML <title>).
        components: List of component specifications as dicts.
        debug: If True, save HTML to temp file and include path in response.
        autofix: If True, mechanically repair structural issues (isolation
            spacers, missing disclaimer/footer, double spacers) before
            validating; applied fixes are reported under autofix_applied.

    Returns:
        Dict with structure, personalization, summary, validation — NO HTML.
    """
    from pydantic import TypeAdapter
    import tempfile
    from moengage_mcp.content.email.schemas import Component

    adapter = TypeAdapter(list[Component])
    parsed = adapter.validate_python(components)

    autofix_actions: list[str] = []
    if autofix:
        parsed, autofix_actions = _autofix_components(parsed)

    validation = _validator.validate(parsed)
    html = components_to_html(title, parsed)

    preview = generate_preview(title, parsed, html_size_bytes=len(html.encode("utf-8")))
    preview["validation"] = validation_to_dict(validation)
    if autofix:
        preview["autofix_applied"] = autofix_actions

    if debug:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".html", delete=False, encoding="utf-8"
        ) as f:
            f.write(html)
            preview["debug_html_path"] = f.name
            preview["debug_message"] = f"HTML saved to {f.name} for inspection"

    return preview
