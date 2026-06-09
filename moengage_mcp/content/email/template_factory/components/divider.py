"""
Divider component for email templates.
Creates a horizontal divider line.
"""


def create_divider() -> str:
    """
    Create a horizontal divider line.

    Returns:
        HTML string for the divider component
    """
    return """<table class="divider_block block-3" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0">
    <tbody>
        <tr>
            <td class="pad">
                <div class="alignment" align="center">
                    <table border="0" cellpadding="0" cellspacing="0" role="presentation" width="100%" style="mso-table-lspace:0;mso-table-rspace:0">
                        <tbody>
                            <tr>
                                <td class="divider_inner" style="font-size:1px;line-height:1px;border-top:1px solid #bbb">
                                    <span style="word-break: break-word;">&nbsp;</span>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </td>
        </tr>
    </tbody>
</table>"""
