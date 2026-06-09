"""
Button component for email templates.
Creates a clickable CTA button.
"""


def create_button(
    text: str,
    link: str,
    align: str = "left",
) -> str:
    """
    Create a CTA button.

    Args:
        text: Button text (CTA)
        link: URL to link to when button is clicked
        align: Button alignment ('left', 'center', 'right')

    Returns:
        HTML string for the button component
    """
    return f"""<table class="row row-content" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;color:#000;border-radius:0;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:middle">
                                <table class="button_block block-1" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0">
                                    <tbody>
                                        <tr>
                                            <td class="pad" style="padding-left:32px;padding-right:32px;text-align:{align}">
                                                <div class="alignment" align="{align}">
                                                    <a href="{link}" target="_blank" style="color:#ffffff;text-decoration:none;">
                                                        <!--[if mso]>
                                                        <v:roundrect xmlns:v="urn:schemas-microsoft-com:vml" xmlns:w="urn:schemas-microsoft-com:office:word" href="{link}" style="height:56px;v-text-anchor:middle;" arcsize="25%" fillcolor="#ff0d75">
                                                        <v:stroke dashstyle="Solid" weight="0px" color="#ff0d75"/>
                                                        <w:anchorlock/>
                                                        <v:textbox inset="0px,0px,0px,0px">
                                                        <center dir="false" style="color:#ffffff;font-family:sans-serif;font-size:16px">
                                                        <![endif]-->
                                                        <span class="button" style="background-color:#ff0d75;mso-shading:transparent;border-bottom:0px solid transparent;border-left:0px solid transparent;border-radius:14px;border-right:0px solid transparent;border-top:0px solid transparent;color:#ffffff;display:inline-block;font-family:'Gilroy-Bold','Arial',sans-serif;font-size:16px;font-weight:700;mso-border-alt:none;padding-bottom:12px;padding-top:12px;padding-left:32px;padding-right:32px;text-align:center;width:auto;word-break:keep-all;letter-spacing:normal;">
                                                            <span style="word-break: break-word; line-height: 32px;">{text}</span>
                                                        </span>
                                                        <!--[if mso]></center></v:textbox></v:roundrect><![endif]-->
                                                    </a>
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
