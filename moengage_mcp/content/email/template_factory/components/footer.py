"""
Footer component for email templates.
Creates a footer with social media links and navigation/legal links.

Brand links are configurable via the MOENGAGE_FOOTER_CONFIG environment
variable — either inline JSON or a path to a JSON file:

    {
      "social": [
        {"name": "X", "url": "https://x.com/yourbrand",
         "icon_url": "https://app-rsrc.getbee.io/public/resources/social-networks-icon-sets/t-circle-white/twitter@2x.png"}
      ],
      "legal": [
        {"label": "Privacy", "url": "https://example.com/privacy"},
        {"label": "Terms of use", "url": "https://example.com/terms"}
      ],
      "unsubscribe_url": "https://api-02.moengage.com/v1/emailresubscribe",
      "background_color": "#222222"
    }

Without config, the footer renders only an Unsubscribe link whose URL is
derived from MOENGAGE_DATA_CENTER. The social block is omitted when no
social links are configured.
"""

import json
import os
from typing import Any, Dict, List

_DEFAULT_BACKGROUND = "#222222"

_LEGAL_LINK_STYLE = (
    "color: #ffffff; text-decoration: none;"
)


def _load_config() -> Dict[str, Any]:
    """Read MOENGAGE_FOOTER_CONFIG as inline JSON or a JSON file path."""
    raw = os.getenv("MOENGAGE_FOOTER_CONFIG", "").strip()
    if not raw:
        return {}
    try:
        if raw.startswith("{"):
            return json.loads(raw)
        with open(raw, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        raise ValueError(
            f"MOENGAGE_FOOTER_CONFIG is not valid (expected inline JSON or a JSON file path): {e}"
        ) from e


def _default_unsubscribe_url() -> str:
    data_center = os.getenv("MOENGAGE_DATA_CENTER", "01")
    return f"https://api-{data_center}.moengage.com/v1/emailresubscribe"


def _social_block(social: List[Dict[str, str]], background_color: str) -> str:
    """Render the 'Follow us on' row with social icon links. Empty list → empty string."""
    if not social:
        return ""
    cells = "".join(
        f"""
                                                                <td style="padding:0 2px 0 2px">
                                                                    <a href="{link['url']}" target="_blank">
                                                                        <img src="{link['icon_url']}" width="32" height="auto" alt="{link['name']}" title="{link['name']}" style="display:block;height:auto;border:0">
                                                                    </a>
                                                                </td>"""
        for link in social
    )
    table_width = len(social) * 36
    return f"""<table class="row row-6" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9;background-size:auto">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:{background_color};background-size:auto;color:#333;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;padding-bottom:16px;padding-top:16px;vertical-align:middle">
                                <table class="text_block block-1" width="100%" border="0" cellpadding="10" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;word-break:break-word">
                                    <tbody>
                                        <tr>
                                            <td class="pad">
                                                <div style="font-family:sans-serif">
                                                    <div class="" style="font-size:14px;font-family:Gilroy-Medium,Arial,sans-serif;mso-line-height-alt:16.8px;color:#fff;line-height:1.2">
                                                        <p style="margin:0;font-size:14px;text-align:center;mso-line-height-alt:16.8px">Follow us on</p>
                                                    </div>
                                                </div>
                                            </td>
                                        </tr>
                                    </tbody>
                                </table>
                                <table class="social_block block-2" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0">
                                    <tbody>
                                        <tr>
                                            <td class="pad" style="padding-left:32px;padding-right:32px;text-align:center">
                                                <div class="alignment" align="center">
                                                    <table class="social-table" width="{table_width}px" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;display:inline-block">
                                                        <tbody>
                                                            <tr>{cells}
                                                            </tr>
                                                        </tbody>
                                                    </table>
                                                </div>
                                            </td>
                                        </tr>
                                    </tbody>
                                </table>
                            </td>
                        </tr>
                    </tbody>
                </table>
            </td>
        </tr>
    </tbody>
</table>
"""


def _legal_anchors(legal: List[Dict[str, str]], unsubscribe_url: str) -> str:
    """Render legal links plus the mandatory Unsubscribe anchor, pipe-separated."""
    anchors = [
        f"""<a href="{link['url']}" style="{_LEGAL_LINK_STYLE}" onmouseover="this.style.textDecoration='underline'" onmouseout="this.style.textDecoration='none'">{link['label']}</a>"""
        for link in legal
    ]
    anchors.append(
        f"""<a href="{unsubscribe_url}" data-msys-unsubscribe="1" style="{_LEGAL_LINK_STYLE}" onmouseover="this.style.textDecoration='underline'" onmouseout="this.style.textDecoration='none'">Unsubscribe</a>"""
    )
    return "\n  |\n  ".join(anchors)


def create_footer() -> str:
    """
    Create an email footer with optional social media icons and legal links.

    Brand content comes from MOENGAGE_FOOTER_CONFIG (see module docstring);
    without it the footer carries only the Unsubscribe link.

    Returns:
        HTML string for the footer component
    """
    config = _load_config()
    background_color = config.get("background_color", _DEFAULT_BACKGROUND)
    social = config.get("social", [])
    legal = config.get("legal", [])
    unsubscribe_url = config.get("unsubscribe_url") or _default_unsubscribe_url()

    legal_table = f"""<table class="row row-7" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9;background-size:auto">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:{background_color};background-size:auto;color:#333;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;padding-bottom:5px;padding-top:5px;vertical-align:top">
                                <table class="html_block block-1" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0">
                                    <tbody>
                                        <tr>
                                            <td class="pad">
                                                <div style="font-family:Gilroy-Medium,Arial,sans-serif;text-align:center" align="center">
                                                    <div style="color: #000000;font-size: 11px;align-items: left;">
  {_legal_anchors(legal, unsubscribe_url)}
  <br>
  <br>
</div>
                                                </div>
                                            </td>
                                        </tr>
                                    </tbody>
                                </table>
                            </td>
                        </tr>
                    </tbody>
                </table>
            </td>
        </tr>
    </tbody>
</table>"""

    return _social_block(social, background_color) + legal_table
