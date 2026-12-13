"""
MCP tools: meta information
"""

from fastmcp import FastMCP
from fastmcp.tools.base import ToolResult

from meteostat_api.core import meta
from meteostat_api.core.context import Context
from meteostat_api.core.models import ParametersResponse, ProvidersResponse
from meteostat_api.mcp.dependencies import context_dependency
from meteostat_api.mcp.errors import map_errors
from meteostat_api.mcp.params import Units
from meteostat_api.mcp.results import READ_ONLY, output_schema, result


def register(mcp: FastMCP, context: Context) -> None:
    """
    Register the meta information tools
    """
    ContextDep = context_dependency(context)

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(ParametersResponse),
    )
    @map_errors
    def list_parameters(
        units: Units = "metric",
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        """
        List all meteorological parameters (e.g. temp, prcp, wspd) with their
        name, unit and data type, once per granularity (hourly, daily,
        monthly, normals) that offers them. The IDs of a granularity are the
        allowed values of the `parameters` argument of its tools.
        """
        return result(meta.list_parameters(context, units))

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(ProvidersResponse),
    )
    @map_errors
    def list_providers(
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        """
        List the data providers (e.g. national weather services) with their
        license, data quality grade and coverage (period, countries). Data
        results name their providers in `sources` and in `meta.licenses`.
        """
        return result(meta.list_providers(context))
