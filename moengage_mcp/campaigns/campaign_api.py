"""
CampaignAPI — MoEngage Campaigns API client.

Extends MoEngageClient with the MOE-APPKEY header required by the campaigns API
in addition to Basic Auth. All campaign tool implementations use this client.
"""

from typing import Optional
from moengage_mcp.shared.moengage_client import MoEngageClient


class CampaignAPI(MoEngageClient):
    """
    API client for MoEngage Campaign operations.

    Inherits authentication, headers, and request handling from MoEngageClient.
    Adds the MOE-APPKEY header required by the campaigns API alongside Basic Auth.

    Attributes:
        api_key: MoEngage API key (inherited)
        workspace_id: MoEngage workspace identifier (inherited; also used as MOE-APPKEY value)
        data_center: Data center code (inherited)
        base_url: Campaigns API base URL (overridden post-super-init)
        headers: HTTP headers including Basic Auth and MOE-APPKEY (inherited + extended)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        workspace_id: Optional[str] = None,
        data_center: Optional[str] = None,
    ):
        """
        Initialize the CampaignAPI client.

        Calls MoEngageClient.__init__ to resolve credentials and build auth headers,
        then overrides base_url to the campaigns API base and injects the MOE-APPKEY header.

        Args:
            api_key: MoEngage API key (loads from MOENGAGE_API_KEY env var if not provided)
            workspace_id: Workspace ID (loads from MOENGAGE_WORKSPACE_ID env var if not provided)
            data_center: Data center code (loads from MOENGAGE_DATA_CENTER env var, defaults to "02")

        Raises:
            ValueError: If API key or workspace ID are missing
        """
        super().__init__(
            api_key=api_key,
            workspace_id=workspace_id,
            data_center=data_center,
        )
        # Override base_url after super().__init__ so self.data_center is already resolved.
        # Campaigns API base confirmed from official MoEngage docs: core-services/v1 (NOT v1.0).
        # Using v1.0 causes HTTP 404 on every call — must be core-services/v1.
        self.base_url = f"https://api-{self.data_center}.moengage.com/core-services/v1"

        # Dashboard URL for constructing campaign links in success responses.
        # Pattern from moengage/content/email/tool_impl/server_info.py.
        self.dashboard_base_url = f"https://dashboard-{self.data_center}.moengage.com"

        # Campaigns API requires MOE-APPKEY header alongside Basic Auth.
        # The header value is the workspace_id (MoEngage uses "workspace ID" and "App Key"
        # interchangeably; the workspace_id is the correct value here).
        self.headers["MOE-APPKEY"] = self.workspace_id

    def create(self, payload: dict) -> dict:
        """Submit a campaign creation request to MoEngage.

        Args:
            payload: Complete campaign payload dict (built by tool_impl/create.py).

        Returns:
            On success: {success: True, response: {"campaign_id": "..."}, status_code: 201}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("POST", "/campaigns", payload)

    def search(self, payload: dict) -> dict:
        """Search campaigns via POST /campaigns/search.

        Args:
            payload: Search body with request_id, page, limit, campaign_fields, and flags.

        Returns:
            On success: {success: True, response: list_of_campaigns, status_code: 200}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("POST", "/campaigns/search", payload)

    def get_meta(self, payload: dict) -> dict:
        """Get campaign metadata via POST /campaigns/meta.

        Args:
            payload: Meta body with request_id, page, limit, campaign_fields.

        Returns:
            On success: {success: True, response: list_of_campaign_meta, status_code: 200}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("POST", "/campaigns/meta", payload)

    def get_child_executions(self, parent_campaign_id: str, payload: dict) -> dict:
        """Get child executions via POST /campaigns/{id}/executions.

        Args:
            parent_campaign_id: The parent campaign's ID.
            payload: Body with request_id, page, limit.

        Returns:
            On success: {success: True, response: {executions: [...], total_instances: N}, status_code: 200}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("POST", f"/campaigns/{parent_campaign_id}/executions", payload)

    def update(self, campaign_id: str, payload: dict) -> dict:
        """Update a campaign via PATCH /campaigns/{id}.

        Args:
            campaign_id: The campaign to update.
            payload: Body with request_id, updated_by, and only the fields to change.

        Returns:
            On success: {success: True, response: {}, status_code: 204}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("PATCH", f"/campaigns/{campaign_id}", payload)

    def change_status(self, payload: dict) -> dict:
        """Change campaign status via POST /campaigns/status.

        Returns:
            On success: {success: True, response: {}, status_code: 200}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("POST", "/campaigns/status", payload)

    def test_send(self, payload: dict) -> dict:
        """Send a test campaign via POST /campaigns/test.

        Returns:
            On success: {success: True, response: {data: {...}, message: str}, status_code: 200}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("POST", "/campaigns/test", payload)

    def personalized_preview(self, payload: dict) -> dict:
        """Get personalized preview via POST /personalization/preview.

        Note: endpoint path prefix is /personalization/, NOT /campaigns/.
        Same base URL (core-services/v1) — just a different path.

        Returns:
            On success: {success: True, response: {personalized_content: {payload: {...}}}, status_code: 200}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("POST", "/personalization/preview", payload)

    def get_stats(self, payload: dict) -> dict:
        """Get campaign performance statistics via POST /campaign-stats.

        Note: /campaign-stats is on the same base URL (core-services/v1) as other
        campaign endpoints. Uses same Basic Auth + MOE-APPKEY headers.

        Rate limit for this endpoint: 100 requests/minute (separate from campaign
        create/update limits of 5/min).

        Args:
            payload: Request body with request_id, start_date, end_date,
                     attribution_type, metric_type, and optional campaign_ids,
                     offset, limit.

        Returns:
            On success: {success: True, response: {response_id, total_campaigns,
                         current_page, total_pages, data}, status_code: 200}
            On failure: {success: False, error: str, status_code: int, response: str}
        """
        return self._request("POST", "/campaign-stats", payload)
