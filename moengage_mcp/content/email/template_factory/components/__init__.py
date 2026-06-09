"""
Email template components for modular email creation.
"""

from .jinja_block import create_jinja_block
from .header import create_header
from .disclaimer import create_disclaimer
from .footer import create_footer
from .title import create_title
from .text import create_text
from .spacer import create_spacer
from .divider import create_divider
from .button import create_button
from .image import create_image

__all__ = [
    "create_jinja_block",
    "create_header",
    "create_disclaimer",
    "create_footer",
    "create_title",
    "create_text",
    "create_spacer",
    "create_divider",
    "create_button",
    "create_image",
]
