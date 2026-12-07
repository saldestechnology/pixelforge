"""The MCP server starts over stdio, lists its tools and returns images."""
import asyncio
import os
import sys
from pathlib import Path

import pytest

mcp = pytest.importorskip("mcp")
from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def test_server_roundtrip(tmp_path):
    async def run():
        params = StdioServerParameters(command=sys.executable, args=["-m", "pixelforge.server"], cwd=str(ROOT),
                                       env={**os.environ, "PIXELFORGE_DIR": str(tmp_path)})
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                names = {t.name for t in (await s.list_tools()).tools}
                assert {"new_canvas", "apply", "view_grid", "crop_view", "review", "undo"} <= names
                await s.call_tool("new_canvas", {"name": "t", "width": 16, "height": 16, "palette": "dusk"})
                res = await s.call_tool("apply", {"name": "t", "ops": [
                    {"op": "layer", "name": "a"},
                    {"op": "ellipse", "cx": 8, "cy": 8, "rx": 5, "ry": 5, "c": "red"},
                    {"op": "shade", "mask": {"layer": "a"}, "ramp": "red", "levels": [1, 2, 3, 4]},
                    {"op": "outline"}]})
                assert "0 errors" in res.content[0].text
                rev = await s.call_tool("review", {"name": "t"})
                assert [c.type for c in rev.content] == ["image", "text"]
    asyncio.run(run())
