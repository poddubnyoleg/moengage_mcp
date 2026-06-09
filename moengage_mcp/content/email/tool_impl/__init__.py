"""Shared singletons for email tool implementations."""

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from moengage_mcp.content.email.validator import TemplateValidator
from moengage_mcp.content.email.template_factory.template_api import TemplateAPI

_validator = TemplateValidator()
_api = TemplateAPI()
