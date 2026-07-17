"""
Segment API client for MoEngage Custom Segments.

Endpoints (official docs, moengage.com/docs/api):
    POST  /v3/custom-segments            — create a filter segment
    GET   /v3/custom-segments            — list segments
    GET   /v3/custom-segments/{id}       — get a segment by id
    PATCH /v2/custom-segments/archive    — archive (deferred deletion: purged ~30d later)
    PATCH /v2/custom-segments/unarchive  — restore an archived segment

Auth: Basic (workspace_id:api_key) + MOE-APPKEY header, but with the workspace's
DATA API key — segments are MoEngage's Data API family, and the campaign/template
key gets a 401 "APP_SECRET key mismatch" here (verified live). The key lives in
the dashboard under Settings → Account → APIs → Data. Note the version split:
CRUD is v3, archive is v2.
"""

import os
from typing import Optional

from moengage_mcp.shared.moengage_client import MoEngageClient


class SegmentAPI(MoEngageClient):
    """
    Client for MoEngage Custom Segments APIs.

    Attributes:
        base_url: API host root (version prefix lives in each endpoint path,
            because create/get are v3 while archive/unarchive are v2)
        dashboard_base_url: Dashboard root for human-facing links
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        workspace_id: Optional[str] = None,
        data_center: Optional[str] = None,
    ):
        """
        Initialize the SegmentAPI client.

        Calls MoEngageClient.__init__ to resolve credentials and build auth headers,
        then overrides base_url to the host root and injects the MOE-APPKEY header.

        Args:
            api_key: MoEngage DATA API key (loads from MOENGAGE_DATA_API_KEY env var
                if not provided, then falls back to MOENGAGE_API_KEY — the fallback
                only works on workspaces where the two keys are identical)
            workspace_id: Workspace ID (loads from MOENGAGE_WORKSPACE_ID env var if not provided)
            data_center: Data center code (loads from MOENGAGE_DATA_CENTER env var, defaults to "02")

        Raises:
            ValueError: If API key or workspace ID are missing
        """
        super().__init__(
            api_key=api_key or os.getenv("MOENGAGE_DATA_API_KEY"),
            workspace_id=workspace_id,
            data_center=data_center,
        )
        # Host root only — endpoints carry their own version prefix (v3 CRUD, v2 archive).
        self.base_url = f"https://api-{self.data_center}.moengage.com"
        self.dashboard_base_url = f"https://dashboard-{self.data_center}.moengage.com"

        # Segments API requires MOE-APPKEY header alongside Basic Auth
        # (same convention as the campaigns API).
        self.headers["MOE-APPKEY"] = self.workspace_id

    def create(self, payload: dict) -> dict:
        """POST /v3/custom-segments — create a filter segment.

        Returns the standard client envelope; on success response["data"] holds
        the segment record (id, name, type, description, included_filters).
        Duplicate name OR duplicate definition returns HTTP 409.
        Rate limits: 50/min, 200/hr, 1000/day.
        """
        return self._request("POST", "/v3/custom-segments", payload)

    def list(self) -> dict:
        """GET /v3/custom-segments — list custom segments (definitions only, no sizes)."""
        return self._request("GET", "/v3/custom-segments")

    def get(self, segment_id: str) -> dict:
        """GET /v3/custom-segments/{id} — fetch one segment's definition/metadata.

        The response carries NO user-count field — segment size is dashboard-only.
        """
        return self._request("GET", f"/v3/custom-segments/{segment_id}")

    def archive(self, cs_id: Optional[str] = None, name: Optional[str] = None) -> dict:
        """PATCH /v2/custom-segments/archive — archive by cs_id or name (cs_id wins)."""
        return self._request("PATCH", "/v2/custom-segments/archive", self._selector(cs_id, name))

    def unarchive(self, cs_id: Optional[str] = None, name: Optional[str] = None) -> dict:
        """PATCH /v2/custom-segments/unarchive — restore an archived segment."""
        return self._request("PATCH", "/v2/custom-segments/unarchive", self._selector(cs_id, name))

    @staticmethod
    def _selector(cs_id: Optional[str], name: Optional[str]) -> dict:
        # Send exactly one identifier: precedence is enforced here, not left to
        # whatever the API does with a two-key body.
        return {"cs_id": cs_id} if cs_id else {"name": name}
