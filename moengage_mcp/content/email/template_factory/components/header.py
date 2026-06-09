"""
Header component for email templates.
Creates a header banner with an image and clickable link.
"""


def create_header(image_url: str, link_url: str) -> str:
    """
    Create an email header with a clickable banner image.

    Args:
        image_url: URL of the header banner image
        link_url: URL to link when the banner is clicked

    Returns:
        HTML string for the header component
    """
    return f"""<table class="row row-1" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9;background-size:auto">
    <tbody>
        <tr>
            <td>
                <table class="row-content" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;color:#000;border-radius:0;background-size:auto;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:middle">
                                <table class="image_block block-2" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0">
                                    <tbody>
                                        <tr>
                                            <td class="pad" style="width:100%">
                                                <div class="alignment" align="center">
                                                    <div style="max-width:480px">
                                                        <a href="{link_url}" target="_blank">
                                                            <img src="{image_url}" style="display:block;height:auto;border:0;width:100%" width="480" height="auto">
                                                        </a>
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
