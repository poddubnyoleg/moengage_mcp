"""
Jinja personalization block component for email templates.
Creates an invisible block for Jinja variables and logic that can be used throughout the email.
"""


def create_jinja_block(jinja_code: str) -> str:
    """
    Create an invisible Jinja personalization block.

    This component MUST be placed first in the email template, before the header.
    The Jinja code is wrapped in a way that makes it invisible to email recipients
    while allowing MoEngage to process the template variables.

    Args:
        jinja_code: Jinja template code (variable assignments, conditionals, etc.)
                   Should NOT include surrounding <p> tags - they will be added automatically.
                   Each line of Jinja code will be wrapped in its own <p> tag.

    Returns:
        HTML string for the invisible Jinja block component

    Example:
        >>> create_jinja_block(
        ...     "{# User attributes #}\\n"
        ...     "{% set first_name = UserAttribute['first_name']|default('there') %}\\n"
        ...     "{% set is_premium = UserAttribute['is_premium']|default(false) %}\\n"
        ...     "{# Conditional logic #}\\n"
        ...     "{% if is_premium %}\\n"
        ...     "{% set cta_text = 'Access Premium Features' %}\\n"
        ...     "{% else %}\\n"
        ...     "{% set cta_text = 'Upgrade to Premium' %}\\n"
        ...     "{% endif %}"
        ... )

    Best Practices:
        1. Always use |default() filter for all UserAttribute accesses
        2. Group related variables with comments ({# comment #})
        3. Keep logic simple and readable
        4. Place this component FIRST in your email (before header)
        5. Use double curly braces {{variable}} to output variables in other components
    """
    # Split jinja_code into individual lines and wrap each in <p> tag
    lines = jinja_code.strip().split("\n")
    wrapped_lines = []

    for line in lines:
        line = line.strip()
        if not line:
            # Skip empty lines to avoid creating unnecessary <p> tags
            continue
        # Escape any quotes in the line for HTML safety, but preserve Jinja syntax
        wrapped_lines.append(
            f'<p style="margin:0;font-size:14px;mso-line-height-alt:16.8px">{line}</p>'
        )

    jinja_content = "".join(wrapped_lines)

    return f"""<table class="row row-jinja" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#f9f9f9;background-size:auto">
    <tbody>
        <tr>
            <td>
                <table class="row-content" align="center" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;background-color:#fff;color:#000;border-radius:0;background-size:auto;width:480px;margin:0 auto" width="480">
                    <tbody>
                        <tr>
                            <td class="column column-1" width="100%" style="mso-table-lspace:0;mso-table-rspace:0;font-weight:400;text-align:left;vertical-align:middle">
                                <table class="text_block block-1" width="100%" border="0" cellpadding="0" cellspacing="0" role="presentation" style="mso-table-lspace:0;mso-table-rspace:0;word-break:break-word">
                                    <tbody>
                                        <tr>
                                            <td class="pad">
                                                <div style="font-family:sans-serif">
                                                    <div style="font-size:14px;font-family:Arial,'Helvetica Neue',Helvetica,sans-serif;mso-line-height-alt:16.8px;color:#555;line-height:1.2">
                                                        {jinja_content}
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
