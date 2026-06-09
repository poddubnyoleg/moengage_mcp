"""RTL (right-to-left) layout processing for email templates."""

_RTL_CSS = """\
  <!-- RTL support injected by localize_template (rtl=True) -->
  <style type="text/css">
    /* Force right-to-left layout for Arabic / Hebrew locales */
    body, table, td, th { direction: rtl; }
    p, h1, h2, h3, h4, h5, h6, li {
      direction: rtl !important;
      text-align: right !important;
      unicode-bidi: embed;
    }
    span, div { direction: rtl; unicode-bidi: embed; }
    td, th { direction: rtl !important; text-align: right !important; }
    td[align="left"], th[align="left"] { text-align: right !important; }
  </style>
"""


def apply_rtl(html: str) -> str:
    """Inject RTL CSS, flip inline alignment attributes and styles.

    Three-pass approach for maximum email client compatibility:
    1. Add dir="rtl" to <html> tag (Outlook respects the attribute, not CSS)
    2. Flip inline text-align:left → right directly in the HTML (beats inline-style
       specificity that CSS rules can never override in Gmail/Outlook)
    3. Flip align="left" → "right" on structural td/table/th elements
    4. Inject direction:rtl onto heading opening tags
    5. Wrap {{ }} Jinja output expressions in <span dir="ltr">
    6. Inject a <style> block before </head> as a catch-all
    """
    import re as _re

    # 1. Add dir="rtl" to <html> opening tag if not already present
    if not _re.search(r"<html[^>]*\bdir=", html, _re.IGNORECASE):
        html = _re.sub(
            r"(<html\b)", r'\1 dir="rtl"', html, count=1, flags=_re.IGNORECASE
        )

    # 2. Flip text-align:left → right in ALL inline style attributes and existing
    # <style> blocks. Bee Plugin sets text-align:left directly on h1/h2/p/td elements;
    # these inline styles beat any injected stylesheet rule regardless of !important.
    html = _re.sub(
        r"text-align\s*:\s*left",
        "text-align:right",
        html,
        flags=_re.IGNORECASE,
    )

    # 3. Flip align="left" → "right" on structural table elements.
    # Bee Plugin uses the align HTML attribute (not CSS) on <td> / <table> for
    # button and image cell alignment — CSS cannot override HTML attributes.
    html = _re.sub(
        r'(<(?:td|table|th|tr)\b[^>]*?\balign=)(["\'])left\2',
        r"\1\2right\2",
        html,
        flags=_re.IGNORECASE,
    )

    # 4. Inject direction:rtl;text-align:right directly onto heading opening tags.
    # Bee Plugin h1/h2 elements often have NO text-align in their inline style, so
    # the global text-align:left flip (pass 2) doesn't reach them. The CSS <style>
    # block (pass 5) is not reliable in MoEngage's own preview renderer. Injecting
    # directly into the tag's style attribute is the only guaranteed fix.
    def _rtl_heading(m):
        tag = m.group(0)
        rtl = "direction:rtl;text-align:right;"
        sm = _re.search(r'\bstyle=(["\'])([^"\']*)\1', tag, _re.IGNORECASE)
        if sm:
            q, existing = sm.group(1), sm.group(2)
            tag = tag[: sm.start()] + f"style={q}{rtl}{existing}{q}" + tag[sm.end() :]
        else:
            tag = tag.rstrip(">").rstrip() + f' style="{rtl}">'
        return tag

    html = _re.sub(r"<h[1-6]\b[^>]*>", _rtl_heading, html, flags=_re.IGNORECASE)

    # 5. Wrap {{ }} Jinja output expressions in text nodes with <span dir="ltr">.
    # Jinja expressions like {{UserAttribute['First Name']|default('هناك')}} are
    # Latin-script strings that the bidi algorithm scrambles when they appear inside
    # an RTL paragraph. Wrapping them forces the browser to treat them as LTR islands.
    # We only wrap expressions in TEXT nodes (between HTML tags), never in attributes.
    def _wrap_jinja_ltr(h: str) -> str:
        tokens = _re.split(r"(<[^>]*>)", h)
        out = []
        prev_tag = ""
        for tok in tokens:
            if tok.startswith("<"):
                prev_tag = tok
                out.append(tok)
            else:
                # Skip wrapping if the immediately preceding opening tag is already
                # <span dir="ltr"> — expression is already inside an LTR island.
                already_ltr = bool(
                    _re.search(r'dir=["\']ltr["\']', prev_tag, _re.IGNORECASE)
                )
                if already_ltr:
                    out.append(tok)
                else:
                    out.append(
                        _re.sub(
                            r"\{\{.*?\}\}",
                            lambda m: f'<span dir="ltr">{m.group(0)}</span>',
                            tok,
                            flags=_re.DOTALL,
                        )
                    )
        return "".join(out)

    html = _wrap_jinja_ltr(html)

    # 6. Inject CSS before </head> (fallback for clients that support <style> blocks).
    head_close = html.lower().find("</head>")
    if head_close != -1:
        html = html[:head_close] + _RTL_CSS + html[head_close:]

    return html
