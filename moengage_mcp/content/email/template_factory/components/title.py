"""
Title component for email templates.
Creates heading blocks with different levels and alignment.
"""


def create_title(
    text: str,
    level: int = 1,
    align: str = "left",
) -> str:
    """
    Create a title/heading block.

    Args:
        text: The heading text
        level: Heading level (1 or 2). H1=16px, H2=14px
        align: Text alignment ('left', 'center', 'right', 'justify')

    Returns:
        HTML string for the title component
    """
    # Map heading levels to font sizes
    font_sizes = {1: "16px", 2: "14px"}

    font_size = font_sizes.get(level, "16px")

    return f"""<table class="row row-content" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;color:#000;border-radius:0;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:top">
                                <table class="heading_block block-1" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0">
                                    <tbody>
                                        <tr>
                                            <td class="pad" style="padding-left:32px;padding-right:32px;padding-top:0px;padding-bottom:0px;text-align:center;width:100%">
                                                <h{level} style="margin:0;color:#0a051c;direction:ltr;font-family:Gilroy-Bold,Arial,sans-serif;font-size:{font_size};font-weight:700;letter-spacing:normal;line-height:1.2;text-align:{align};margin-top:0;margin-bottom:0">
                                                    {text}
                                                </h{level}>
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
