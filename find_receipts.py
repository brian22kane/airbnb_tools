import os
from dotenv import load_dotenv
load_dotenv()
"""Find and download the two May3rd receipts from VT House Folder."""
import os, json, asyncio
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

os.environ["GOOGLE_OAUTH_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET")
os.environ["USER_GOOGLE_EMAIL"] = "brian22kane@gmail.com"

EMAIL = "brian22kane@gmail.com"

async def main():
    params = StdioServerParameters(
        command="/home/brian/.cache/uv/archive-v0/wJ5ruXItMs9Mw71M/bin/workspace-mcp",
        args=["--transport", "stdio"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # List all tools to find drive search/list tools
            tools = await session.list_tools()
            drive_tools = [t.name for t in tools.tools if "drive" in t.name.lower() or "search" in t.name.lower() or "file" in t.name.lower()]
            print("Drive/File tools:", drive_tools)

            # Search for the VT House Folder
            result = await session.call_tool("search_drive_files", {
                "user_google_email": EMAIL,
                "query": "VT House Folder",
            })
            print("\n=== SEARCH: VT House Folder ===")
            for c in result.content:
                print(c.text)

            # Also search directly for May3rd files
            result = await session.call_tool("search_drive_files", {
                "user_google_email": EMAIL,
                "query": "May3rd",
            })
            print("\n=== SEARCH: May3rd ===")
            for c in result.content:
                print(c.text)

asyncio.run(main())
