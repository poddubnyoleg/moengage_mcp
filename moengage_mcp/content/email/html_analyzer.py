"""HTML Analyzer — parse MoEngage template HTML into structured content maps.

Converts raw HTML (~20KB) into a compact structured representation (~2-4KB)
for agent consumption. Agents never see the raw HTML.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ContentNode:
    """A single text node extracted from the template HTML."""
    id: str                          # Unique ID, e.g. "node_0", "node_1"
    context: str                     # Human-readable context, e.g. "h1 heading", "paragraph 1"
    text: str                        # Inner HTML of node (preserves <strong>, <em>, inline styles)
    localizable: bool                # False if text is entirely Jinja control flow
    jinja_expressions: List[str]     # Jinja expressions found in this node
    link: Optional[str] = None       # URL if this is a button/link node
    original_html_fragment: str = "" # Original HTML fragment for patching


@dataclass
class ImageRef:
    """An image reference extracted from the template."""
    id: str
    context: str
    url: str
    alt_text: str
    link_url: Optional[str] = None


@dataclass
class AnalysisResult:
    """Result of parsing a template's HTML."""
    content_nodes: List[ContentNode]
    images: List[ImageRef]
    structure_summary: str
    html_bytes: int


# Jinja detection
_JINJA_PATTERN = re.compile(r'(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})', re.DOTALL)

# Matches {% set varname = 'string value' %} — captures (varname, string_value)
_JINJA_SET_STRING = re.compile(
    r"""\{%-?\s*set\s+(\w+)\s*=\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")\s*-?%\}""",
    re.DOTALL,
)

def _extract_jinja_expressions(text: str) -> List[str]:
    """Extract all Jinja expressions from text."""
    return _JINJA_PATTERN.findall(text)


def _is_only_jinja_control(text: str) -> bool:
    """Return True if text is ONLY Jinja control flow with no localizable human text.

    Jinja string literals like {% set cta_text = 'Claim reward' %} return False
    because they contain a localizable string value.
    """
    stripped = text.strip()
    if not stripped:
        return False

    # Remove all Jinja expressions
    without_jinja = _JINJA_PATTERN.sub('', stripped).strip()

    # If nothing meaningful remains, it's pure Jinja control flow
    if len(without_jinja.strip('.,;: \t\n\r&gt;&lt;&amp;')) == 0:
        # BUT: if the Jinja expression is a {% set var = 'string' %} with a real
        # human-readable string, it IS localizable
        set_match = _JINJA_SET_STRING.search(stripped)
        if set_match:
            # Get the string value (group 2 or 3 depending on quote type)
            string_val = set_match.group(2) or set_match.group(3) or ""
            # It's localizable if the string value contains actual human text
            # (not just a URL or empty string)
            if string_val and not string_val.startswith('http') and len(string_val.strip()) > 3:
                return False  # Localizable Jinja string
        return True  # Pure control flow, not localizable

    return False


def _get_jinja_string_value(text: str) -> Optional[tuple[str, str]]:
    """If text is a {% set var = 'string' %} pattern, return (varname, string_value)."""
    match = _JINJA_SET_STRING.search(text.strip())
    if match:
        varname = match.group(1)
        string_val = match.group(2) or match.group(3) or ""
        if string_val and not string_val.startswith('http') and len(string_val.strip()) > 3:
            return varname, string_val
    return None


def _clean_inner_html(html: str) -> str:
    """Normalize whitespace in inner HTML while preserving tags."""
    # Collapse whitespace around tags but keep inner structure
    html = re.sub(r'\s*\n\s*', ' ', html)
    html = re.sub(r'  +', ' ', html)
    return html.strip()


# Tags with semantic meaning for formatting — kept as-is (attributes stripped)
_SEMANTIC_INLINE_TAGS = frozenset({'strong', 'em', 'b', 'i', 'u', 'br'})


def _sanitize_inner_html(html: str) -> str:
    """Strip editor artifact markup, keeping only semantic inline formatting.

    All non-semantic tags (span, div, etc.) are unwrapped — their text content
    is preserved but the tag itself is removed. This removes TinyMCE editor
    artifacts, UUID id attributes, layout-only style spans, etc.

    Kept tags:
      - <strong>, <em>, <b>, <i>, <u>, <br> — all attributes stripped
      - <a href="..."> — kept with href only, all other attributes stripped
    """
    from bs4 import BeautifulSoup as _BS

    soup = _BS(html, "html.parser")

    # Iterate in reverse so unwrapping a parent doesn't skip its children
    for tag in reversed(soup.find_all(True)):
        if tag.name in _SEMANTIC_INLINE_TAGS:
            tag.attrs = {}
        elif tag.name == 'a':
            href = tag.get('href', '')
            tag.attrs = {'href': href} if href else {}
        else:
            tag.unwrap()

    result = str(soup)
    result = re.sub(r'\s*\n\s*', ' ', result)
    result = re.sub(r'  +', ' ', result)
    return result.strip()


def _plain_text(html: str) -> str:
    """Strip HTML tags to get plain text (for deduplication checks)."""
    return re.sub(r'<[^>]+>', '', html).strip()


class HtmlAnalyzer:
    """Parse MoEngage template HTML into structured content maps."""

    def parse(self, html: str) -> AnalysisResult:
        """Parse HTML and return structured analysis result.

        Args:
            html: Raw HTML string from MoEngage template.

        Returns:
            AnalysisResult with content_nodes, images, structure_summary, html_bytes.
        """
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            raise ImportError(
                "beautifulsoup4 is required for HTML analysis. "
                "Install with: pip install beautifulsoup4"
            )

        soup = BeautifulSoup(html, "html.parser")
        content_nodes: List[ContentNode] = []
        images: List[ImageRef] = []
        node_counter = [0]
        img_counter = [0]
        seen_fragments: set = set()  # Deduplication by original HTML fragment

        def next_node_id() -> str:
            nid = f"node_{node_counter[0]}"
            node_counter[0] += 1
            return nid

        def next_img_id() -> str:
            iid = f"img_{img_counter[0]}"
            img_counter[0] += 1
            return iid

        def add_node(tag, context: str, link: str = None) -> None:
            """Extract a content node from a tag, using inner HTML as text."""
            outer = str(tag)
            if outer in seen_fragments:
                return
            seen_fragments.add(outer)

            # Use decode_contents() to get inner HTML, then sanitize editor artifacts
            inner_html = _sanitize_inner_html(_clean_inner_html(tag.decode_contents()))
            plain = _plain_text(inner_html).strip()

            # Skip empty or whitespace-only nodes
            if not plain or plain in ('\xa0', ' ', '&nbsp;'):
                return

            # Skip very short nodes that are just punctuation, arrows, or single chars
            if len(plain.strip('.,;:›‹»«><→←|/\\ \t\n\r')) == 0:
                return

            # Skip purely numeric content (badge numbers "1", "2", "3" in step cards)
            if re.match(r'^\d+$', plain.strip()):
                return

            jinja_exprs = _extract_jinja_expressions(inner_html)
            localizable = not _is_only_jinja_control(plain)

            # For Jinja string literal nodes, show the string value as the text
            # so the agent knows exactly what to translate, but keep full Jinja as fragment
            jinja_str = _get_jinja_string_value(plain)
            if jinja_str and localizable:
                varname, string_val = jinja_str
                content_nodes.append(ContentNode(
                    id=next_node_id(),
                    context=f"jinja_string: {varname}",
                    text=string_val,  # Show just the string value to translate
                    localizable=True,
                    jinja_expressions=jinja_exprs,
                    link=link,
                    original_html_fragment=outer,
                ))
            else:
                content_nodes.append(ContentNode(
                    id=next_node_id(),
                    context=context,
                    text=inner_html,  # Full inner HTML, preserving formatting tags
                    localizable=localizable,
                    jinja_expressions=jinja_exprs,
                    link=link,
                    original_html_fragment=outer,
                ))

        # --- Parse headings (h1, h2) ---
        h_counter = {1: 0, 2: 0}
        for tag in soup.find_all(['h1', 'h2']):
            level = int(tag.name[1])
            h_counter[level] += 1
            add_node(tag, f"h{level} heading {h_counter[level]}")

        # --- Parse paragraph elements ---
        para_counter = 0
        for tag in soup.find_all('p'):
            para_counter += 1
            add_node(tag, f"paragraph {para_counter}")

        # --- Parse list items (for <ol>/<ul> content like "Install the app") ---
        li_counter = 0
        for tag in soup.find_all('li'):
            li_counter += 1
            # Get parent list type for context
            parent_ol = tag.find_parent('ol')
            list_type = "ordered" if parent_ol else "unordered"
            add_node(tag, f"list item {li_counter} ({list_type})")

        # --- Parse button spans ---
        btn_counter = 0
        for tag in soup.find_all('span', class_='button'):
            btn_counter += 1
            parent_a = tag.find_parent('a')
            link = parent_a.get('href') if parent_a else None
            add_node(tag, f"button {btn_counter}", link=link)

        # --- Parse content <td> cells (custom HTML blocks use <td> for text, not <p>) ---
        # These are "leaf" content cells: have font-family in style, no nested tables,
        # and no nested block elements already parsed above (p, h1, h2, li).
        td_counter = 0
        for tag in soup.find_all('td'):
            style = tag.get('style', '')
            # Only consider TDs with font-family (content cells, not structural/padding ones)
            if 'font-family' not in style:
                continue
            # Skip if contains nested table (structural container)
            if tag.find('table'):
                continue
            # Skip if contains elements already parsed (content would be duplicated)
            if tag.find(['p', 'h1', 'h2', 'li']):
                continue
            td_counter += 1
            # Detect link: check if td is directly inside an <a>, or contains one
            parent_a = tag.find_parent('a')
            child_a = tag.find('a')
            link = None
            if parent_a:
                link = parent_a.get('href')
            elif child_a:
                link = child_a.get('href')
            add_node(tag, f"custom text {td_counter}", link=link)

        # --- Parse content <div> blocks (footnotes, disclaimer, etc. in custom HTML) ---
        # These are leaf text divs: have font-family in style, no nested block elements.
        div_counter = 0
        for tag in soup.find_all('div'):
            style = tag.get('style', '')
            if 'font-family' not in style:
                continue
            # Skip if has any nested block element (structural container div)
            if tag.find(['table', 'div', 'p', 'h1', 'h2', 'li', 'td']):
                continue
            div_counter += 1
            add_node(tag, f"custom block {div_counter}")

        # --- Parse standalone <a> link labels (footer links: Privacy, Terms, Help, etc.) ---
        # Captures text labels on links that aren't already covered by p/h/li/button/td parsers.
        link_counter = 0
        for tag in soup.find_all('a', href=True):
            href = tag.get('href', '')
            # Skip Jinja-based links (href is a variable — content captured by parent td/button)
            if not href or href.startswith('{{'):
                continue
            # Skip if inside elements already fully parsed
            if tag.find_parent(['p', 'h1', 'h2', 'li']):
                continue
            if tag.find_parent('span', class_='button'):
                continue
            # Skip if this <a> CONTAINS a button span (the button is already parsed separately)
            if tag.find('span', class_='button'):
                continue
            # Skip if inside a <td> with font-family (entire cell already captured as custom text)
            parent_td = tag.find_parent('td')
            if parent_td and 'font-family' in (parent_td.get('style', '') or ''):
                continue
            # Skip pure icon links (only contain an <img>, no text)
            if tag.find('img') and not tag.get_text(strip=True):
                continue
            link_counter += 1
            add_node(tag, f"link label {link_counter}", link=href)

        # --- Parse images ---
        for tag in soup.find_all('img'):
            src = tag.get('src', '')
            if not src:
                continue
            alt = tag.get('alt', '')
            parent_a = tag.find_parent('a')
            link_url = parent_a.get('href') if parent_a else None

            parent_table = tag.find_parent('table', class_=re.compile(r'image_block'))
            if parent_table and 'block-2' in ' '.join(parent_table.get('class', [])):
                context = "header image"
            else:
                context = f"body image {img_counter[0] + 1}"

            images.append(ImageRef(
                id=next_img_id(),
                context=context,
                url=src,
                alt_text=alt,
                link_url=link_url,
            ))

        # --- Build structure summary ---
        h1_count = sum(1 for n in content_nodes if n.context.startswith("h1"))
        h2_count = sum(1 for n in content_nodes if n.context.startswith("h2"))
        para_count = sum(1 for n in content_nodes if n.context.startswith("para"))
        li_count = sum(1 for n in content_nodes if n.context.startswith("list item"))
        btn_count = sum(1 for n in content_nodes if n.context.startswith("button"))
        jinja_str_count = sum(1 for n in content_nodes if n.context.startswith("jinja_string"))
        custom_count = sum(1 for n in content_nodes if n.context.startswith("custom"))
        link_count = sum(1 for n in content_nodes if n.context.startswith("link label"))
        img_count = len(images)
        localizable_count = sum(1 for n in content_nodes if n.localizable)

        parts = []
        if h1_count: parts.append(f"{h1_count} h1")
        if h2_count: parts.append(f"{h2_count} h2")
        if para_count: parts.append(f"{para_count} paragraph{'s' if para_count > 1 else ''}")
        if li_count: parts.append(f"{li_count} list item{'s' if li_count > 1 else ''}")
        if btn_count: parts.append(f"{btn_count} button{'s' if btn_count > 1 else ''}")
        if jinja_str_count: parts.append(f"{jinja_str_count} jinja string{'s' if jinja_str_count > 1 else ''}")
        if custom_count: parts.append(f"{custom_count} custom text block{'s' if custom_count > 1 else ''}")
        if link_count: parts.append(f"{link_count} link label{'s' if link_count > 1 else ''}")
        if img_count: parts.append(f"{img_count} image{'s' if img_count > 1 else ''}")
        parts.append(f"{localizable_count}/{len(content_nodes)} nodes localizable")

        structure_summary = ", ".join(parts) if parts else "empty template"

        return AnalysisResult(
            content_nodes=content_nodes,
            images=images,
            structure_summary=structure_summary,
            html_bytes=len(html.encode("utf-8")),
        )
