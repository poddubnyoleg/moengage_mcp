"""HTML Patcher — apply text translations to parsed template HTML.

Uses original_html_fragment as positional anchors to replace text within
HTML fragments while preserving HTML tags and Jinja expressions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

from moengage_mcp.content.email.html_analyzer import ContentNode, ImageRef


# Jinja detection
_JINJA_PATTERN = re.compile(r"(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})", re.DOTALL)

# Matches {% set varname = 'string' %} — for jinja_string node patching
_JINJA_SET_STRING = re.compile(
    r"""(\{%-?\s*set\s+\w+\s*=\s*)(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")(\s*-?%\})""",
    re.DOTALL,
)

# Strips |default('...') string content for structural Jinja comparison
_JINJA_DEFAULT_STRIP = re.compile(r"""\|default\(['"](.*?)['"]\)""", re.DOTALL)


def _normalize_jinja_for_compare(expr: str) -> str:
    """Replace |default('value') with |default(...) for structural comparison.

    Allows detecting structurally-equivalent Jinja expressions that differ only
    in their default fallback value (e.g. when the LLM translates 'there' → 'allí').
    """
    return _JINJA_DEFAULT_STRIP.sub("|default(...)", expr)


@dataclass
class PatchResult:
    """Result of applying translations to HTML."""

    success: bool
    patched_html: str
    jinja_integrity_ok: bool
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


def _extract_jinja_expressions(text: str) -> List[str]:
    """Extract all Jinja expressions from text."""
    return _JINJA_PATTERN.findall(text)


def _inject_text_preserving_jinja(
    original_fragment: str,
    new_text: str,
) -> str:
    """Replace the visible text in an HTML fragment while preserving Jinja expressions.

    Strategy:
    1. Extract Jinja tokens from the new_text (translator may have included them)
    2. If the original had Jinja tokens that are NOT in new_text, insert them back
    3. Replace text content within the HTML tags

    Args:
        original_fragment: The original HTML string (e.g. <p>Hello {{name}}</p>)
        new_text: The translated text (should preserve Jinja expressions)

    Returns:
        Updated HTML fragment with new text.
    """
    # Extract Jinja from original
    original_jinja = _extract_jinja_expressions(original_fragment)

    # If new_text already contains the Jinja expressions, use it as-is.
    # Normalize |default('value') for structural comparison — the LLM may have
    # translated the fallback value inline (e.g. 'there' → 'allí'), which is valid.
    new_jinja = _extract_jinja_expressions(new_text)
    new_jinja_norm = {_normalize_jinja_for_compare(j) for j in new_jinja}

    # Only consider Jinja that appeared in visible TEXT CONTENT as potentially missing.
    # Jinja that lives exclusively inside HTML attribute values (href, src, etc.) must
    # NOT be appended as raw text — it was invisible in the original and would corrupt
    # the output if surfaced as visible content (e.g. {{ near_address }} in an href).
    text_content_only = re.sub(r"<[^>]+>", "", original_fragment)
    original_text_jinja = set(_extract_jinja_expressions(text_content_only))

    missing_jinja = [
        j
        for j in original_jinja
        if _normalize_jinja_for_compare(j) not in new_jinja_norm
        and j in original_text_jinja  # attribute-only Jinja is never appended as text
    ]

    if missing_jinja:
        # Append missing Jinja expressions back to new_text
        # This is a fallback — ideally the translator preserves them
        new_text_with_jinja = new_text
        for expr in missing_jinja:
            new_text_with_jinja += f" {expr}"
    else:
        new_text_with_jinja = new_text

    # Determine the tag type from original fragment
    # e.g. <p ...>content</p>, <h1 ...>content</h1>, <span ...>content</span>
    tag_match = re.match(r"^<([a-zA-Z][a-zA-Z0-9]*)", original_fragment.strip())
    if not tag_match:
        # Not a standard tag — return new text wrapped in the original structure
        return new_text_with_jinja

    tag_name = tag_match.group(1)

    # For span.button, replace only the innermost <span>'s text content.
    # The outer <span class="button"> wraps an inner <span style="..."> that holds the label.
    # We must target the LAST (innermost) span opening, not the first one.
    if 'class="button"' in original_fragment or "class='button'" in original_fragment:
        inner_spans = list(re.finditer(r"<span[^>]*>", original_fragment, re.DOTALL))
        if inner_spans:
            last_span_end = inner_spans[-1].end()
            close_m = re.search(r"</span>", original_fragment[last_span_end:])
            if close_m:
                content_end = last_span_end + close_m.start()
                return (
                    original_fragment[:last_span_end]
                    + new_text_with_jinja
                    + original_fragment[content_end:]
                )

    # Generic: replace text between opening and closing tags
    # Match opening tag (possibly with attributes) and closing tag
    pattern = re.compile(
        rf"(<{tag_name}(?:\s[^>]*)?>\s*)(.*?)(\s*</{tag_name}>)",
        re.DOTALL | re.IGNORECASE,
    )
    match = pattern.search(original_fragment)
    if match:
        new_fragment = (
            original_fragment[: match.start(2)]
            + new_text_with_jinja
            + original_fragment[match.end(2) :]
        )
        return new_fragment

    # Fallback: can't determine structure, return original
    return original_fragment


def _find_normalized(fragment: str, html: str) -> Optional[str]:
    """Find the actual HTML substring matching fragment after whitespace normalization.

    BeautifulSoup's str(tag) normalizes whitespace in two ways:
    1. Removes newlines inside opening tag attributes: `<p \\nstyle=...>` → `<p style=...>`
    2. Strips leading indentation from child elements: `\\n    <a>` → `\\n<a>`

    Also handles HTML entity encoding differences: MoEngage's API may store single quotes
    in CSS values as `&#39;` or `&apos;`, while BS4 decodes these to literal `'` in the
    fragment. The pattern accepts both forms.

    This function builds a regex where every whitespace run → \\s+ to handle both.

    Returns:
        The actual raw substring from html that corresponds to fragment, or None.
    """
    # Split the fragment on ASCII whitespace boundaries.
    # NOTE: \u00a0 (non-breaking space) is NOT matched by \s — handle separately below.
    parts = re.split(r"(\s+)", fragment)
    pattern_parts = []
    for part in parts:
        if re.match(r"^\s+$", part):
            # Non-breaking space (\u00a0) is matched as whitespace by Python's re (Unicode).
            # If the raw HTML stores it as &nbsp; (entity), \s+ won't match — use alternation.
            if "\u00a0" in part:
                pattern_parts.append(r"(?:\s+|&nbsp;)+")
            else:
                pattern_parts.append(r"\s+")
        elif part:
            escaped = re.escape(part)
            # Allow HTML entity forms of single quotes: BS4 decodes &#39;/&apos; → '
            # but the raw HTML may still have the entity form.
            escaped = escaped.replace("'", r"(?:'|&#39;|&apos;)")
            # Allow HTML entity form of double quotes: raw HTML may store " as &quot;
            escaped = escaped.replace('"', r'(?:"|&quot;)')
            # Allow Jinja braces {{ / }} ↔ HTML entities &#123;&#123; / &#125;&#125;
            # MoEngage may store Jinja expressions in href attributes as entities.
            escaped = escaped.replace(r"\{\{", r"(?:\{\{|&#123;&#123;)")
            escaped = escaped.replace(r"\}\}", r"(?:\}\}|&#125;&#125;)")
            pattern_parts.append(escaped)
    if not pattern_parts:
        return None
    pattern = "".join(pattern_parts)
    # Handle self-closing tag normalization: BS4 converts `<br />` / `<br>` to `<br/>`.
    # Make the slash optional (/?) so bare <br>, <br/>, and <br /> all match.
    pattern = pattern.replace("/>", r"\s*/?>")
    try:
        m = re.search(pattern, html, re.DOTALL)
        if m:
            return m.group(0)
    except re.error:
        pass

    # Fallback for <a> tags: BS4 reorders attributes alphabetically, breaking whitespace match.
    # Re-match by href value + inner text content, which are stable identifiers.
    if fragment.strip().startswith("<a "):
        href_m = re.search(r'\bhref=["\']([^"\']+)["\']', fragment)
        inner_text = re.sub(r"<[^>]+>", "", fragment).strip()
        if href_m and inner_text:
            href_escaped = re.escape(href_m.group(1))
            text_escaped = re.escape(inner_text)
            pattern2 = (
                r'<a\b[^>]*\bhref=["\']'
                + href_escaped
                + r'["\'][^>]*>'
                + r"\s*"
                + text_escaped
                + r"\s*</a>"
            )
            try:
                m2 = re.search(pattern2, html, re.DOTALL | re.IGNORECASE)
                if m2:
                    return m2.group(0)
            except re.error:
                pass

    # Fallback for span.button elements: the style attribute is very long (300+ chars with
    # entity-encoded font-family values), causing the whitespace-normalized regex to fail.
    # Strategy: locate the label text first, then expand outward to the button span boundaries.
    if re.match(r"^<span\b", fragment.strip(), re.IGNORECASE):
        has_button_class = re.search(r'\bclass=["\'][^"\']*\bbutton\b[^"\']*["\']', fragment)
        if has_button_class:
            inner_text = re.sub(r"<[^>]+>", "", fragment).strip()
            if inner_text:
                text_esc = re.escape(inner_text)
                text_esc = text_esc.replace("'", r"(?:'|&#39;|&apos;)")
                # Allow $ sign to be entity-encoded as &#36; in the raw HTML
                text_esc = text_esc.replace(r"\$", r"(?:\$|&#36;)")
                # Step 1: find the label text in the raw HTML
                try:
                    text_m = re.search(text_esc, html, re.IGNORECASE)
                except re.error:
                    text_m = None
                if text_m:
                    text_pos = text_m.start()
                    # Step 2: scan backward to the last <span class="button"> before the text
                    prefix = html[:text_pos]
                    btn_open_m = None
                    for m in re.finditer(
                        r'<span\b[^>]*\bclass=["\'][^"\']*\bbutton\b[^"\']*["\'][^>]*>',
                        prefix,
                        re.DOTALL,
                    ):
                        btn_open_m = m
                    if btn_open_m:
                        # Step 3: find the two closing </span> tags that close inner + outer spans
                        suffix = html[text_pos:]
                        close_m = re.search(r"</span>\s*</span>", suffix, re.DOTALL)
                        if close_m:
                            return html[btn_open_m.start() : text_pos + close_m.end()]

    # Fallback for block tags (e.g. <p>) containing <a> links with reordered attributes.
    # BS4 may emit inner <a> attributes in a different order than the raw HTML stores them,
    # causing the whitespace-normalized regex above to fail.
    # Re-match by outer tag name + all href values appearing in order — these are stable.
    outer_tag_m = re.match(r"^<([a-zA-Z][a-zA-Z0-9]*)\b", fragment.strip())
    # Use quote-specific patterns so Jinja expressions like {{UA['x']}} don't truncate the match.
    # Double-quoted hrefs: allow inner single quotes. Single-quoted hrefs: allow inner double quotes.
    inner_hrefs = re.findall(r'href="([^"]+)"', fragment)
    if not inner_hrefs:
        inner_hrefs = re.findall(r"href='([^']+)'", fragment)
    if outer_tag_m and inner_hrefs:
        tag_name = re.escape(outer_tag_m.group(1))
        href_patterns = []
        for href in inner_hrefs:
            he = re.escape(href)
            he = he.replace("'", r"(?:'|&#39;|&apos;)")
            he = he.replace('"', r'(?:"|&quot;)')
            he = he.replace(r"\{\{", r"(?:\{\{|&#123;&#123;)")
            he = he.replace(r"\}\}", r"(?:\}\}|&#125;&#125;)")
            href_patterns.append(r'href=["\']' + he + r'["\']')
        # nc: lazy "no-crossing" segment — matches any char except the block's closing tag.
        # Prevents the regex from spanning across multiple <p> (or other block) elements,
        # which would cause it to consume large HTML sections including unrelated nodes.
        nc = r"(?:(?!</" + tag_name + r">).)*?"
        pattern3 = (
            r"<" + tag_name + r"\b[^>]*>" + nc
            + nc.join(href_patterns)
            + nc + r"</" + tag_name + r">"
        )
        try:
            m3 = re.search(pattern3, html, re.DOTALL)
            if m3:
                return m3.group(0)
        except re.error:
            pass

    return None


def _patch_jinja_string_literal(original_fragment: str, new_text: str) -> str:
    """Replace the string literal inside a {% set var = 'value' %} Jinja expression.

    Converts:
        <p>{% set cta_text = 'Claim reward' %}</p>
    Into:
        <p>{% set cta_text = 'Reclamar recompensa' %}</p>

    Preserves the outer tag and Jinja structure; only the string value changes.
    Uses single quotes in output for consistency.
    """
    # Guard: if new_text is itself a full {% set var = 'value' %} expression (LLM mistake),
    # extract just the string value to prevent producing nested Jinja.
    _stripped = new_text.strip()
    _m = _JINJA_SET_STRING.match(_stripped)
    if _m and _m.end() == len(_stripped):
        new_text = _m.group(2) if _m.group(2) is not None else (_m.group(3) or "")

    # Escape single quotes in new_text for safe insertion
    escaped = new_text.replace("'", "\\'")

    def replacer(m):
        prefix = m.group(1)  # {% set varname =
        suffix = m.group(4)  # %}
        return f"{prefix}'{escaped}'{suffix}"

    patched = _JINJA_SET_STRING.sub(replacer, original_fragment, count=1)
    return patched


class HtmlPatcher:
    """Apply text translations to template HTML using content node anchors."""

    def apply_translations(
        self,
        html: str,
        content_nodes: List[ContentNode],
        translations: list,
    ) -> PatchResult:
        """Apply translations to HTML, returning patched result.

        Args:
            html: Original template HTML.
            content_nodes: ContentNode list from HtmlAnalyzer.parse().
            translations: List of TranslationEntry (or compatible objects with .id and .translated_text).

        Returns:
            PatchResult with patched HTML and integrity report.
        """
        warnings = []
        errors = []

        # Build lookup map: node_id → translated_text
        translation_map = {t.id: t.translated_text for t in translations}

        patched_html = html
        # Track Jinja expressions intentionally replaced (jinja_string nodes only).
        # Used to exclude them from the final structural integrity check.
        intentionally_replaced_jinja: set = set()

        for node in content_nodes:

            if node.id not in translation_map:
                continue  # Node not in translations — keep original

            if not node.localizable:
                warnings.append(
                    f"Node {node.id} ({node.context!r}) is marked non-localizable "
                    f"but was included in translations — skipped."
                )
                continue

            new_text = translation_map[node.id]
            original_fragment = node.original_html_fragment

            if not original_fragment:
                warnings.append(
                    f"Node {node.id} ({node.context!r}): no original fragment stored — skipped."
                )
                continue

            # Try exact match first; fall back to whitespace-normalized search
            if original_fragment not in patched_html:
                import sys as _sys
                raw_match = _find_normalized(original_fragment, patched_html)
                if raw_match is None:
                    warnings.append(
                        f"Node {node.id} ({node.context!r}): original fragment not found in HTML "
                        f"(may have been modified by a previous patch) — skipped."
                    )
                    continue
                # Use the actual in-HTML fragment as the replacement key
                original_fragment = raw_match

            # Generate patched fragment
            if node.context.startswith("jinja_string:"):
                # Special case: node text is the string literal inside {% set var = '...' %}
                # We must replace just the string value, not append to the tag
                patched_fragment = _patch_jinja_string_literal(
                    original_fragment, new_text
                )
                # Track original Jinja expressions as intentionally replaced (string value changed)
                intentionally_replaced_jinja.update(
                    _extract_jinja_expressions(original_fragment)
                )

            else:
                patched_fragment = _inject_text_preserving_jinja(
                    original_fragment, new_text
                )

                # Validate Jinja integrity for regular nodes (normalized: |default() value may change)
                original_jinja_norm = {
                    _normalize_jinja_for_compare(j)
                    for j in _extract_jinja_expressions(original_fragment)
                }
                patched_jinja_norm = {
                    _normalize_jinja_for_compare(j)
                    for j in _extract_jinja_expressions(patched_fragment)
                }
                if original_jinja_norm and not original_jinja_norm.issubset(
                    patched_jinja_norm
                ):
                    lost = original_jinja_norm - patched_jinja_norm
                    warnings.append(
                        f"Node {node.id} ({node.context!r}): Jinja expressions may be "
                        f"altered after patching: {lost}"
                    )

            # Apply patch — replace ALL occurrences.
            # html_analyzer deduplicates identical fragments, so one node ID may
            # represent multiple identical elements in the HTML (e.g. the same button
            # appearing twice). Replacing all occurrences ensures every instance is patched.
            patched_html = patched_html.replace(original_fragment, patched_fragment)

        # Final Jinja integrity check — compare structural forms (normalized |default() values).
        # Exclude expressions intentionally replaced by jinja_string patches.
        original_jinja_raw = set(_extract_jinja_expressions(html))
        patched_jinja_raw = set(_extract_jinja_expressions(patched_html))

        # Normalize for structural comparison: |default('value') → |default(...)
        original_jinja_norm = {
            _normalize_jinja_for_compare(j)
            for j in original_jinja_raw
            if j not in intentionally_replaced_jinja
        }
        patched_jinja_norm = {
            _normalize_jinja_for_compare(j) for j in patched_jinja_raw
        }

        jinja_integrity_ok = original_jinja_norm.issubset(patched_jinja_norm)

        if not jinja_integrity_ok:
            lost = original_jinja_norm - patched_jinja_norm
            errors.append(f"Jinja integrity check failed — lost expressions: {lost}")

        return PatchResult(
            success=len(errors) == 0,
            patched_html=patched_html,
            jinja_integrity_ok=jinja_integrity_ok,
            warnings=warnings,
            errors=errors,
        )

    def apply_image_overrides(
        self,
        html: str,
        images: List[ImageRef],
        overrides: list,
    ) -> tuple:
        """Apply image URL/alt/link overrides to HTML.

        Args:
            html: Template HTML string.
            images: ImageRef list from HtmlAnalyzer.parse().
            overrides: List of ImageOverrideEntry objects (with .id, .url, .alt_text, .link_url).

        Returns:
            Tuple of (patched_html, warnings).
        """
        warnings: List[str] = []
        # Build lookup: image id → ImageRef
        image_map = {img.id: img for img in images}
        patched = html

        for override in overrides:
            img = image_map.get(override.id)
            if img is None:
                warnings.append(
                    f"{override.id} not found in analyzed images — skipped."
                )
                continue

            # --- link_url override: must come FIRST (before url swap changes the src anchor) ---
            if override.link_url is not None:
                if not img.link_url:
                    warnings.append(
                        f"{override.id}: link_url override provided but image has no wrapping <a> — skipped."
                    )
                else:
                    # Scope the href replacement to the <a> that directly wraps this <img>.
                    # Pattern: <a href="OLD" ...> ... <img ... src="OLD_SRC" ...
                    # We use the current src (img.url) as the anchor so we don't touch button hrefs.
                    src_anchor = re.escape(img.url)
                    old_href = re.escape(img.link_url)
                    window_pattern = re.compile(
                        r'(<a\b[^>]*href=")' + old_href
                        + r'("[^>]*>(?:[^<]|<(?!/?a))*?<img\b[^>]*src=")'
                        + src_anchor + r'"',
                        re.DOTALL,
                    )
                    new_src_in_window = override.url or img.url
                    def _link_replacer(m, _new_link=override.link_url, _new_src=new_src_in_window):
                        return m.group(1) + _new_link + m.group(2) + _new_src + '"'
                    new_patched, n = window_pattern.subn(_link_replacer, patched, count=1)
                    if n == 0:
                        warnings.append(
                            f"{override.id}: link_url anchor not found in HTML — link_url not patched."
                        )
                    else:
                        # Window replacer also updated src (if override.url was set).
                        # Standalone src block below will silently skip (old src no longer present).
                        patched = new_patched

            # --- url (src) override ---
            if override.url is not None:
                old_src = f'src="{img.url}"'
                new_src = f'src="{override.url}"'
                if old_src not in patched:
                    # Only warn if the link replacer didn't already handle it
                    if not (override.link_url and img.link_url):
                        warnings.append(
                            f"{override.id}: src not found in HTML — url not patched."
                        )
                else:
                    patched = patched.replace(old_src, new_src, 1)

            # --- alt_text override ---
            if override.alt_text is not None:
                old_alt = f'alt="{img.alt_text}"'
                new_alt = f'alt="{override.alt_text}"'
                if old_alt not in patched:
                    warnings.append(
                        f"{override.id}: alt not found in HTML — alt_text not patched."
                    )
                else:
                    patched = patched.replace(old_alt, new_alt, 1)

        return patched, warnings
