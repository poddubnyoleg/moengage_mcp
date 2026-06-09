"""
Text component for email templates.
Creates text blocks with proper styling.
"""


def create_text(
    text: str,
    size: str = "default",
) -> str:
    """
    Create a text block.

    Args:
        text: The text content (can include HTML tags like <strong>, <em>, etc.)
        size: Text size - "default" (14px) or "small" (12px)

    Returns:
        HTML string for the text component
    """
    # Map text sizes to font sizes
    font_sizes = {"default": "14", "small": "12"}

    font_size = font_sizes.get(size, "14")
    return f"""<table class="row row-content" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;color:#000;border-radius:0;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:top">
                                <table class="text_block block-2" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;word-break:break-word">
                                    <tbody>
                                        <tr>
                                            <td class="pad" style="padding-left:32px;padding-right:32px;padding-top:0px;padding-bottom:0px">
                                                <div style="font-family:sans-serif">
                                                    <div style="font-size:{font_size}px;font-family:Gilroy-Medium,Arial,sans-serif;mso-line-height-alt:21px;color:#0a051c;line-height:1.5;text-align:left">
                                                        <style>a{{color:#ff0d75}}p{{margin:0;padding:0}}ul{{margin:0;padding-left:20px}}li{{margin-bottom:8px}}</style>
                                                        {text}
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
