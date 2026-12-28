"""End-to-end: start the real server over stdio, as Claude Desktop or Cursor would."""

import sys

import anyio
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def _run():
    params = StdioServerParameters(command=sys.executable, args=["-m", "nass_mcp.server"])
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()
        result = await session.call_tool("detect_dialect", {"text": "وش تبي الحين"})
        return {t.name for t in tools.tools}, str(result.content)


def test_stdio_round_trip():
    names, content = anyio.run(_run)
    assert "search_folder" in names and len(names) == 11
    assert "gulf" in content
