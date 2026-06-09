"""
Disclaimer component for email templates.
Creates a disclaimer text block with standard crypto investment warning.
"""


def create_disclaimer() -> str:
    """
    Create a disclaimer block for crypto-related emails.

    Returns:
        HTML string for the disclaimer component
    """
    return """<table class="row row-5" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;color:#000;border-radius:0;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:top">
                                <table class="html_block block-1" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0">
                                    <tbody>
                                        <tr>
                                            <td class="pad">
                                                <div style="font-family:Arial,'Helvetica Neue',Helvetica,sans-serif;text-align:center" align="center">
                                                    <table class="nl-container" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:transparent;background-size:auto;background-image:none;background-position:top left;background-repeat:no-repeat">
                                                        <tbody>
                                                            <tr>
                                                                <td>
                                                                    <table class="row row-1" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9;background-size:auto">
                                                                        <tbody>
                                                                            <tr>
                                                                                <td>
                                                                                    <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-size:auto;border-left:24px solid #fff;border-radius:12px;border-right:24px solid #fff;color:#000;width:480px;margin:0 auto" width="480">
                                                                                        <tbody>
                                                                                            <tr>
                                                                                                <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;background-color:#f9f9f9;border-bottom:10px solid #f9f9f9;border-left:10px solid #f9f9f9;border-right:10px solid #f9f9f9;border-top:10px solid #f9f9f9;vertical-align:top">
                                                                                                    <table class="paragraph_block block-1" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;word-break:break-word">
                                                                                                        <tbody>
                                                                                                            <tr>
                                                                                                                <td class="pad" style="padding-bottom:10px;padding-left:30px;padding-right:30px;padding-top:10px">
                                                                                                                    <div style="color:#000;direction:ltr;font-family:Gilroy-Medium,Arial,sans-serif;font-size:11px;font-weight:400;letter-spacing:0;line-height:1.2;text-align:justify;mso-line-height-alt:13px">
                                                                                                                        <p style="margin:0">
                                                                                                                            <span style="word-break: break-word; color: #8c8c8c;"><strong>Disclaimer</strong></span><br><br>
                                                                                                                            These materials are for informational purposes only and are not investment advice or an invitation, recommendation or solicitation to buy, sell or hold any crypto asset or to engage in any particular trading strategy. Many crypto products and markets are unregulated, and you likely will not be protected by government compensation and/or regulatory protection schemes. Crypto assets are high-risk investments and the unpredictable nature of crypto asset markets can lead to loss of funds. Tax may be payable on any return and/or on any increase in value of your crypto assets. You should seek independent professional counsel from your investment advisor and tax advisor in connection with any acquisition or disposition of crypto assets.
                                                                                                                        </p>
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
                                                                </td>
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
</table>"""
