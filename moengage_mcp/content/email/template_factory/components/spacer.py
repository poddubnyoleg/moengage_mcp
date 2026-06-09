"""
Spacer component for email templates.
Creates vertical spacing between components.
"""


def create_spacer(height: int = 16) -> str:
    """
    Create a spacer block for vertical spacing.

    Args:
        height: Height of the spacer in pixels (default: 16)

    Returns:
        HTML string for the spacer component
    """
    return f"""<table class="row row-content" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;color:#000;border-radius:0;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:top">
                                <div class="spacer_block block-1" style="height:{height}px;line-height:{height}px;font-size:1px"> </div>
                            </td>
                        </tr>
                    </tbody>
                </table>
            </td>
        </tr>
    </tbody>
</table>"""
