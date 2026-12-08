import asyncio

from localresearch.server_info import format_tool_catalog, server_info_text
from localresearch.version import __version__


def test_server_info_has_version_section():
    text = asyncio.run(server_info_text())
    assert text.splitlines()[0] == "# localresearch-mcp"
    assert "## Version" in text
    assert f"| Release (laufend) | {__version__} |" in text
    assert text.index("## Version") < text.index("## MCP-Endpunkte")


def test_server_info_has_param_tables():
    text = asyncio.run(server_info_text())
    assert "| Parameter | Typ | Pflicht | Beschreibung |" in text
    assert "| question | string | ja |" in text


def test_tool_catalog_lists_deep_research():
    cat = format_tool_catalog()
    assert "### localresearch_deep_research" in cat
    assert "Quellenverzeichnis" in cat
    assert "### localresearch_server_info" in cat