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


def build_email_template(
    title: str, components: list[dict[str, Any]], debug: bool = False
) -> dict:
    """Build and validate email template, returning structured preview (NO HTML).

    Args:
        title: Email template title (used in HTML <title>).
        components: List of component specifications as dicts.
        debug: If True, save HTML to temp file and include path in response.

    Returns:
        Dict with structure, personalization, summary, validation — NO HTML.
    """
    from pydantic import TypeAdapter
    import tempfile
    from moengage_mcp.content.email.schemas import Component

    adapter = TypeAdapter(list[Component])
    parsed = adapter.validate_python(components)

    validation = _validator.validate(parsed)
    html = components_to_html(title, parsed)

    preview = generate_preview(title, parsed, html_size_bytes=len(html.encode("utf-8")))
    preview["validation"] = validation_to_dict(validation)

    if debug:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".html", delete=False, encoding="utf-8"
        ) as f:
            f.write(html)
            preview["debug_html_path"] = f.name
            preview["debug_message"] = f"HTML saved to {f.name} for inspection"

    return preview
