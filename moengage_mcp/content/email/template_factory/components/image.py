"""
Image component for email templates.
Creates an image block with padding and clickable link for use in email body.
"""


def create_image(image_url: str, link_url: str) -> str:
    """
    Create an email body image with clickable link and side padding.

    Args:
        image_url: URL of the image
        link_url: URL to link when the image is clicked

    Returns:
        HTML string for the image component
    """
    return f"""<table class="row row-image" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;border-radius:0;color:#000;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:top">
                                <table class="image_block block-1" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0">
                                    <tbody>
                                        <tr>
                                            <td class="pad" style="padding-left:32px;padding-right:32px;width:100%">
                                                <div class="alignment" align="center">
                                                    <div style="max-width:416px">
                                                        <a href="{link_url}" target="_blank">
                                                            <img src="{image_url}" style="display:block;height:auto;border:0;width:100%" width="416" height="auto">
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
