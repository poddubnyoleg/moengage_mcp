"""publish_template implementation — validate + build + publish to MoEngage."""

from typing import Any, Optional

from moengage_mcp.content.email.tool_impl import _validator, _api
from moengage_mcp.content.email.tool_impl.build import (
    components_to_html,
    validation_to_dict,
    validate_html_structure,
)
from moengage_mcp.content.email.template_factory.template_preview import generate_preview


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

    Args:
        title: Email template title (used in HTML <title>).
        components: List of component specifications as dicts.
        template_id: Unique template identifier.
        template_name: Human-readable template name.
        template_version: Version string (e.g. "v1.0").
        subject: Email subject line.
        sender_name: Sender name in recipient inbox.
        created_by: Creator email address.
        preview_text: Preview text shown in inbox.
        force: Bypass validation if True.
        debug: If True, save HTML to temp file and include path in response.

    Returns:
        Dict with success status, external_template_id, and preview (NO HTML).
    """
    from pydantic import TypeAdapter
    import tempfile
    from moengage_mcp.content.email.schemas import Component

    adapter = TypeAdapter(list[Component])
    parsed = adapter.validate_python(components)

    if not force:
        validation = _validator.validate(parsed)
        if not validation.valid:
            preview = generate_preview(title, parsed, html_size_bytes=0)
            preview["validation"] = validation_to_dict(validation)
            return {
                "success": False,
                "error": "Validation failed. Set force=True to bypass.",
                "preview": preview,
            }

    html = components_to_html(title, parsed)

    if not force:
        errors = validate_html_structure(html)
        if errors:
            return {
                "success": False,
                "error": "HTML validation failed: " + "; ".join(errors),
                "validation_errors": errors,
            }

    result = _api.create(
        email_content=html,
        template_id=template_id,
        template_name=template_name,
        template_version=template_version,
        subject=subject,
        sender_name=sender_name,
        created_by=created_by,
        preview_text=preview_text,
    )

    if result.get("success"):
        preview = generate_preview(
            title, parsed, html_size_bytes=len(html.encode("utf-8"))
        )
        validation = _validator.validate(parsed)
        preview["validation"] = validation_to_dict(validation)
        result["preview"] = preview

    if debug and result.get("success"):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".html", delete=False, encoding="utf-8"
        ) as f:
            f.write(html)
            result["debug_html_path"] = f.name

    return result
