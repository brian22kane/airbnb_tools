import os
from dotenv import load_dotenv
load_dotenv()
"""Discover available MCP tool names and signatures."""
import os, json, asyncio
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

os.environ["GOOGLE_OAUTH_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET")
os.environ["USER_GOOGLE_EMAIL"] = "brian22kane@gmail.com"

async def main():
    params = StdioServerParameters(
        command="/home/brian/.cache/uv/archive-v0/wJ5ruXItMs9Mw71M/bin/workspace-mcp",
        args=["--transport", "stdio"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            # Print only sheets-related tools
            for t in tools.tools:
                if "sheet" in t.name.lower() or "spread" in t.name.lower():
                    print(f"\n=== {t.name} ===")
                    print(f"  Description: {t.description[:120] if t.description else 'N/A'}")
                    if t.inputSchema and "properties" in t.inputSchema:
                        for k, v in t.inputSchema["properties"].items():
                            req = "REQUIRED" if k in t.inputSchema.get("required", []) else "optional"
                            print(f"  - {k}: {v.get('type','?')} ({req}) — {v.get('description','')[:80]}")

asyncio.run(main())
