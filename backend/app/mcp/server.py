# Dunne MCP-laag: roept uitsluitend Core-services aan, nooit de API.
# Skeleton - de exacte run-aanroep (transport/poort) hangt af van de
# geïnstalleerde 'mcp'-SDK-versie; controleer dit in het MCP-ticket.
from mcp.server.fastmcp import FastMCP

mcp_server = FastMCP("EnergySupplyChat")

# MCP-tools (bv. zoek_klanten, klant_detail, stel_vraag) worden toegevoegd
# in het MCP-ticket en roepen daar rechtstreeks app.core.services aan.

if __name__ == "__main__":
    mcp_server.run(transport="streamable-http")
