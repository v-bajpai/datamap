"""Real MCP client/server transport test. This is NOT an AI-triggered-call demonstration."""
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from scanner import HERE


def unpack(result):
    if result.isError:
        raise AssertionError(result)
    return json.loads(next(item.text for item in result.content if item.type == "text"))


async def main():
    parameters = StdioServerParameters(command=sys.executable, args=[str(HERE / "mcp_server.py")])
    async with stdio_client(parameters) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert {t.name for t in tools.tools} == {"scan_repo", "get_evidence", "generate_report"}
            scan = unpack(await session.call_tool("scan_repo", {"path_or_url": str(HERE / "fixtures/notewell")}))
            evidence = unpack(await session.call_tool("get_evidence", {"service": "Sentry", "file": "telemetry.py", "line": 12}))
            assert "capture_event" in evidence["snippet"]
            paths = unpack(await session.call_tool("generate_report", {"scan_id": scan["scan_id"]}))
            print(json.dumps({"mcp_transport": "PASS", "tools": [t.name for t in tools.tools], "scan_id": scan["scan_id"], "reports": paths}, indent=2))
            print("This proves MCP transport, not an AI-selected call. Follow demo_script.md for the AI test.")


if __name__ == "__main__":
    asyncio.run(main())
