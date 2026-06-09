"""get_server_info implementation — MCP server metadata."""

import os


def get_server_info() -> dict:
    """Return MCP server metadata including data_center and dashboard base URL.

    Returns:
        Dict with data_center and dashboard_base_url.
    """
    dc = os.getenv("MOENGAGE_DATA_CENTER", "dc_2")
    # dc_2 → "02", dc_1 → "01", etc.
    dc_num = dc.replace("dc_", "0")
    return {
        "data_center": dc,
        "dashboard_base_url": f"https://dashboard-{dc_num}.moengage.com/v4",
    }
