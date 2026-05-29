import os
from dotenv import load_dotenv
load_dotenv()
"""Verify the converted sheet structure using correct tool signatures."""
import os, json, asyncio
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

os.environ["GOOGLE_OAUTH_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET")
os.environ["USER_GOOGLE_EMAIL"] = "brian22kane@gmail.com"

EMAIL = "brian22kane@gmail.com"
SHEET_ID = "1MqyU34kNOV9lJY99eHKRUY1ZMpm6rREg7i92oa6OL6c"

async def main():
    params = StdioServerParameters(
        command="/home/brian/.cache/uv/archive-v0/wJ5ruXItMs9Mw71M/bin/workspace-mcp",
        args=["--transport", "stdio"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 1. Get spreadsheet info (lists sheets/tabs)
            result = await session.call_tool("get_spreadsheet_info", {
                "user_google_email": EMAIL,
                "spreadsheet_id": SHEET_ID,
            })
            print("=== SPREADSHEET INFO ===")
            for c in result.content:
                print(c.text)

            # 2. Read RAW_DATA headers
            result = await session.call_tool("read_sheet_values", {
                "user_google_email": EMAIL,
                "spreadsheet_id": SHEET_ID,
                "range_name": "RAW_DATA!A1:K2",
            })
            print("\n=== RAW_DATA HEADERS (A1:K2) ===")
            for c in result.content:
                print(c.text)

            # 3. Read CHART_OF_ACCOUNTS headers
            result = await session.call_tool("read_sheet_values", {
                "user_google_email": EMAIL,
                "spreadsheet_id": SHEET_ID,
                "range_name": "CHART_OF_ACCOUNTS!A1:E5",
            })
            print("\n=== CHART_OF_ACCOUNTS (A1:E5) ===")
            for c in result.content:
                print(c.text)

asyncio.run(main())
