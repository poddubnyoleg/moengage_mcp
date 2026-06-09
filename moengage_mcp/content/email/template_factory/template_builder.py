"""
Email Template Builder - Orchestrates email template construction using components.
This module provides a clean API to build complete email templates from individual components.
"""

from typing import List


class EmailTemplateBuilder:
    """
    Builder class for constructing email templates from components.
    Handles HTML structure, CSS, and component assembly.
    """

    def __init__(self, title: str = "Email Template"):
        """
        Initialize the email template builder.

        Args:
            title: The email title (for HTML head)
        """
        self.title = title
        self.components: List[str] = []

    def add_component(self, component_html: str) -> "EmailTemplateBuilder":
        """
        Add a component to the template.

        Args:
            component_html: HTML string from any component function

        Returns:
            Self for method chaining
        """
        # Wrap component in row structure with 480px width constraint
        wrapped_component = f"""<table class="row row-{len(self.components)}" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9">
    <tbody>
        <tr>
            <td>
                <table class="row-content stack" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;color:#000;border-radius:0;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:top">
{component_html}
                            </td>
                        </tr>
                    </tbody>
                </table>
            </td>
        </tr>
    </tbody>
</table>"""
        self.components.append(wrapped_component)
        return self

    def build(self) -> str:
        """
        Build the complete email template HTML.

        Returns:
            Complete HTML string ready for email delivery
        """
        components_html = "\n".join(self.components)

        return f"""<!DOCTYPE html>
<html xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" lang="en">
<head>
    <title>{self.title}</title>
    <meta http-equiv="Content-Type" content="text/html; charset=utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <!--[if mso]>
    <xml>
        <w:WordDocument xmlns:w="urn:schemas-microsoft-com:office:word">
            <w:DontUseAdvancedTypographyReadingMail/>
        </w:WordDocument>
        <o:OfficeDocumentSettings>
            <o:PixelsPerInch>96</o:PixelsPerInch>
            <o:AllowPNG/>
        </o:OfficeDocumentSettings>
    </xml>
    <![endif]-->
    <!--[if !mso]><!-->
    <link href="https://cdn.shopify.com/s/files/1/0764/2808/3500/files/Speedo-Fonts.css?v=1748432755" rel="stylesheet" type="text/css">
    <!--<![endif]-->
    <style>
        * {{
            box-sizing: border-box;
        }}
        
        body {{
            margin: 0;
            padding: 0;
        }}
        
        a[x-apple-data-detectors] {{
            color: inherit !important;
            text-decoration: inherit !important;
        }}
        
        #MessageViewBody a {{
            color: inherit;
            text-decoration: none;
        }}
        
        p {{
            line-height: inherit;
        }}
        
        .desktop_hide,
        .desktop_hide table {{
            mso-hide: all;
            display: none;
            max-height: 0;
            overflow: hidden;
        }}
        
        .image_block img+div {{
            display: none;
        }}
        
        sub,
        sup {{
            font-size: 75%;
            line-height: 0;
        }}
        
        @media (max-width:500px) {{
            .social_block.desktop_hide .social-table {{
                display: inline-block !important;
            }}
            
            .mobile_hide {{
                display: none;
            }}
            
            .row-content {{
                width: 100% !important;
            }}
            
            .stack .column {{
                width: 100%;
                display: block;
            }}
            
            .mobile_hide {{
                min-height: 0;
                max-height: 0;
                max-width: 0;
                overflow: hidden;
                font-size: 0;
            }}
            
            .desktop_hide,
            .desktop_hide table {{
                display: table !important;
                max-height: none !important;
            }}
        }}
    </style>
    <!--[if mso]>
    <style>
        sup, sub {{ font-size: 100% !important; }}
        sup {{ mso-text-raise:10% }}
        sub {{ mso-text-raise:-10% }}
    </style>
    <![endif]-->
    <!--[if true]>
    <style>.forceBgColor{{background-color: white !important}}</style>
    <![endif]-->
</head>
<body style="margin:0;background-color:#fff;padding:0;-webkit-text-size-adjust:none;text-size-adjust:none">
    <table class="nl-container" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:transparent;background-size:auto;background-image:none;background-position:top left;background-repeat:no-repeat">
        <tbody>
            <tr>
                <td>
{components_html}
                </td>
            </tr>
        </tbody>
    </table>
</body>
</html>"""

    def save(self, filepath: str) -> None:
        """
        Build and save the template to a file.

        Args:
            filepath: Path where to save the HTML file
        """
        html = self.build()
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"Template saved to: {filepath}")

    def reset(self) -> "EmailTemplateBuilder":
        """
        Clear all components from the builder.

        Returns:
            Self for method chaining
        """
        self.components = []
        return self
