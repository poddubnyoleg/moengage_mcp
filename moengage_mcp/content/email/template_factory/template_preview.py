"""Generate rich structured previews of email templates without HTML.

This module extracts semantic information from component specifications,
enabling agents to understand template structure without seeing raw HTML.
"""

import re
from typing import Any


def generate_preview(title: str, components: list, html_size_bytes: int = 0) -> dict:
    """Generate a rich preview of an email template from components.

    Args:
        title: Email template title.
        components: List of parsed component objects.
        html_size_bytes: Size of the generated HTML (if known).

    Returns:
        Dict with structure, personalization, summary, and metadata.
    """
    structure = _extract_structure(components)
    personalization = _extract_personalization(components)
    summary = _generate_summary(title, components, personalization)

    return {
        "structure": structure,
        "personalization": personalization,
        "summary": summary,
        "component_count": len(components),
        "html_bytes": html_size_bytes,
    }


def _extract_structure(components: list) -> list[dict]:
    """Extract ordered component structure with content previews.

    Args:
        components: List of parsed component objects.

    Returns:
        List of dicts with index, type, and component-specific content.
    """
    structure = []

    for idx, comp in enumerate(components):
        preview_dict = {"index": idx, "type": comp.type}

        # Add component-specific preview data
        if comp.type == "header":
            preview_dict.update(
                {
                    "image_url": comp.image_url,
                    "link_url": comp.link_url,
                }
            )

        elif comp.type == "title":
            preview_dict.update(
                {
                    "level": comp.level,
                    "text": comp.text,
                    "align": comp.align,
                    "has_jinja": _contains_jinja(comp.text),
                }
            )

        elif comp.type == "text":
            # Strip HTML tags and truncate for preview
            text_content = _strip_html(comp.text)
            preview_dict.update(
                {
                    "preview": _truncate(text_content, 80),
                    "size": comp.size,
                    "has_jinja": _contains_jinja(comp.text),
                }
            )

        elif comp.type == "button":
            preview_dict.update(
                {
                    "text": comp.text,
                    "link": comp.link,
                    "align": comp.align,
                    "has_jinja": _contains_jinja(comp.text)
                    or _contains_jinja(comp.link),
                }
            )

        elif comp.type == "spacer":
            preview_dict.update({"height": comp.height})

        elif comp.type == "divider":
            # No additional data needed
            pass

        elif comp.type == "image":
            preview_dict.update(
                {
                    "image_url": comp.image_url,
                    "link_url": comp.link_url,
                }
            )

        elif comp.type == "disclaimer":
            preview_dict.update({"content": "Crypto investment disclaimer"})

        elif comp.type == "footer":
            preview_dict.update({"content": "Social links + legal links"})

        elif comp.type == "jinja_block":
            variables = _extract_jinja_variables(comp.jinja_code)
            conditionals = _extract_jinja_conditionals(comp.jinja_code)
            preview_dict.update(
                {
                    "defines": variables,
                    "conditionals": conditionals,
                    "code_preview": _truncate(comp.jinja_code, 100),
                }
            )

        structure.append(preview_dict)

    return structure


def _extract_personalization(components: list) -> dict:
    """Extract personalization variables and Jinja usage.

    Args:
        components: List of parsed component objects.

    Returns:
        Dict with defined variables, user attributes, and conditional info.
    """
    variables_defined = []
    user_attributes = []
    conditionals = []

    for comp in components:
        if comp.type == "jinja_block":
            variables_defined.extend(_extract_jinja_variables(comp.jinja_code))
            user_attributes.extend(_extract_user_attributes(comp.jinja_code))
            conditionals.extend(_extract_jinja_conditionals(comp.jinja_code))

        # Check for Jinja in other components
        if hasattr(comp, "text") and _contains_jinja(comp.text):
            user_attributes.extend(_extract_user_attributes(comp.text))
        if hasattr(comp, "link") and _contains_jinja(comp.link):
            user_attributes.extend(_extract_user_attributes(comp.link))

    # Deduplicate while preserving order
    variables_defined = list(dict.fromkeys(variables_defined))
    user_attributes = list(dict.fromkeys(user_attributes))

    return {
        "variables_defined": variables_defined,
        "user_attributes": user_attributes,
        "has_conditionals": len(conditionals) > 0,
        "conditionals": conditionals,
    }


def _generate_summary(title: str, components: list, personalization: dict) -> str:
    """Generate a human-readable semantic summary of the template.

    Args:
        title: Email template title.
        components: List of parsed component objects.
        personalization: Personalization dict from _extract_personalization.

    Returns:
        Single-line semantic summary string.
    """
    counts = {}
    for comp in components:
        counts[comp.type] = counts.get(comp.type, 0) + 1

    # Build summary parts
    parts = [f"{len(components)} components:"]

    # Describe structure
    if counts.get("header"):
        parts.append("header")

    # Count spacers
    total_spacer_height = sum(c.height for c in components if c.type == "spacer")
    if counts.get("spacer"):
        parts.append(f"{counts['spacer']} spacers ({total_spacer_height}px total)")

    # Titles
    if counts.get("title"):
        h1_count = sum(1 for c in components if c.type == "title" and c.level == 1)
        h2_count = sum(1 for c in components if c.type == "title" and c.level == 2)
        if h1_count:
            parts.append(f"{h1_count} h1 title")
        if h2_count:
            parts.append(f"{h2_count} h2 title")

    # Text blocks
    if counts.get("text"):
        parts.append(f"{counts['text']} text block{'s' if counts['text'] > 1 else ''}")

    # Buttons
    if counts.get("button"):
        parts.append(
            f"{counts['button']} CTA button{'s' if counts['button'] > 1 else ''}"
        )

    # Images
    if counts.get("image"):
        parts.append(f"{counts['image']} image{'s' if counts['image'] > 1 else ''}")

    # Dividers
    if counts.get("divider"):
        parts.append(
            f"{counts['divider']} divider{'s' if counts['divider'] > 1 else ''}"
        )

    # Always-present footer components
    if counts.get("disclaimer"):
        parts.append("disclaimer")
    if counts.get("footer"):
        parts.append("footer")

    # Personalization info
    if personalization["variables_defined"]:
        parts.append(f"defines {len(personalization['variables_defined'])} variable(s)")
    if personalization["user_attributes"]:
        attrs = ", ".join(
            f"{{{{{attr}}}}}" for attr in personalization["user_attributes"][:3]
        )
        if len(personalization["user_attributes"]) > 3:
            attrs += "..."
        parts.append(f"uses {attrs}")
    if personalization["has_conditionals"]:
        parts.append("includes conditional logic")

    return " • ".join(parts) + "."


# Helper functions for text processing


def _contains_jinja(text: str) -> bool:
    """Check if text contains Jinja2 template syntax."""
    return "{{" in text or "{%" in text


def _strip_html(html: str) -> str:
    """Remove HTML tags from text."""
    return re.sub(r"<[^>]+>", "", html)


def _truncate(text: str, length: int) -> str:
    """Truncate text to specified length with ellipsis."""
    if len(text) <= length:
        return text
    return text[:length].rstrip() + "..."


def _extract_jinja_variables(code: str) -> list[str]:
    """Extract variable names from {% set var = ... %} declarations."""
    pattern = r"{%\s*set\s+(\w+)\s*="
    return re.findall(pattern, code)


def _extract_user_attributes(code: str) -> list[str]:
    """Extract UserAttribute references like UserAttribute['first_name']."""
    pattern = r"UserAttribute\[(['\"])([^'\"]+)\1\]"
    matches = re.findall(pattern, code)
    return [match[1] for match in matches]


def _extract_jinja_conditionals(code: str) -> list[str]:
    """Extract conditional blocks for summary."""
    # Find if/elif/else blocks
    conditionals = []
    if_pattern = r"{%\s*if\s+([^%]+)%}"
    matches = re.findall(if_pattern, code)
    for match in matches:
        conditionals.append(f"if {match.strip()}")

    return conditionals
