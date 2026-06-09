"""Shared singletons for campaign tool implementations."""

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from moengage_mcp.campaigns.campaign_api import CampaignAPI

_api = CampaignAPI()
