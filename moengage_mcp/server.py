"""MoEngage MCP Server — root entry point.

Registers campaign and email-template tools. Resources and prompts are
intentionally omitted — orchestration logic belongs in the consuming agent.

Usage:
    moengage-mcp                      # stdio (console script)
    python -m moengage_mcp.server     # stdio (module form)
    fastmcp run moengage_mcp/server.py --transport sse --port 8000   # SSE
"""

from dotenv import load_dotenv

# Pick up a local .env if present; deployments normally pass env directly
# (an absent .env is a no-op and never overrides existing process env).
load_dotenv()

from fastmcp import FastMCP

mcp = FastMCP(
    name="MoEngage MCP",
    instructions=(
        "Campaign and email-template tools for the MoEngage marketing platform. "
        "Covers campaigns (create/update/status/search/stats), custom segments, "
        "and email templates. MoEngage Flows have NO public API — no tool here "
        "can read or write a Flow; that surface is dashboard-only."
    ),
    version="0.5.4",
)

# ── Content: Email Templates ──────────────────────────────────────────────────
from moengage_mcp.content.email.tools import register as reg_email_tools

reg_email_tools(mcp)

# ── Campaigns ─────────────────────────────────────────────────────────────────
from moengage_mcp.campaigns.tools import register as reg_campaign_tools

reg_campaign_tools(mcp)

# ── Custom Segments ───────────────────────────────────────────────────────────
from moengage_mcp.segments.tools import register as reg_segment_tools

reg_segment_tools(mcp)


def main() -> None:
    """Console-script entry point (stdio transport)."""
    mcp.run()


if __name__ == "__main__":
    main()
