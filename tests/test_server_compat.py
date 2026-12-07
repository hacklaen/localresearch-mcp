import importlib, sys, types
import pytest

def _fake_mcp(kind):
    class Srv:
        def __init__(self, name, **kwargs): self.name = name; self.tools = {}
        def tool(self):
            return lambda f: (self.tools.__setitem__(f.__name__, f), f)[1]
        def run(self, transport): self.ran = transport
    mods = {"mcp": types.ModuleType("mcp"), "mcp.server": types.ModuleType("mcp.server")}
    mods["mcp"].__path__ = []; mods["mcp.server"].__path__ = []
    if kind == "v1":
        m = types.ModuleType("mcp.server.fastmcp"); m.FastMCP = Srv; mods["mcp.server.fastmcp"] = m
    else:
        m = types.ModuleType("mcp.server.mcpserver"); m.MCPServer = Srv; mods["mcp.server.mcpserver"] = m
    return mods

@pytest.mark.parametrize("kind", ["v1", "v2"])
def test_server_imports_with_both_sdk_versions(monkeypatch, kind):
    for k in [k for k in sys.modules if k == "mcp" or k.startswith("mcp.") or k == "localresearch.server"]:
        monkeypatch.delitem(sys.modules, k, raising=False)
    for k, v in _fake_mcp(kind).items():
        monkeypatch.setitem(sys.modules, k, v)
    srv = importlib.import_module("localresearch.server")
    assert set(srv.mcp.tools) == {"research", "fetch_page", "list_sources", "sync_local_config"}
    assert "Jahr" in srv.research.__doc__ and "neueste" in srv.research.__doc__
    monkeypatch.setattr(srv, "install_cleanup", lambda: None)
    srv.main()
    assert srv.mcp.ran == "stdio"
    monkeypatch.delitem(sys.modules, "localresearch.server", raising=False)
