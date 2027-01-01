---
title: Tools | MCP Server
sidebar_label: Tools
sidebar_position: 2
description: The tools AI agents can use through the Meteostat MCP server.
---

# Tools

The [Meteostat MCP server](/mcp) provides a small set of tools for weather data, climate normals and weather stations. All tools are read-only. Your agent chooses between them on its own, so you don't need to know their names. The MCP server is in beta, so tools may change at any time.

| Tool | What it does |
| :--- | :--- |
| `get_weather` | Gets hourly, daily, monthly or annual weather data for a weather station or any location, optionally compared with the climate normals |
| `get_climate_normals` | Gets long-term monthly averages, e.g. to describe a typical July, and the climate class |
| `find_stations` | Finds weather stations by name, country, region, identifier or distance to a location |
| `get_station` | Gets details about a weather station and which data is available |
| `list_parameters` | Lists the available [meteorological parameters](/parameters) and their units |
| `list_providers` | Lists the [data providers](/providers) and their licenses |

Data for a location is computed from nearby weather stations. By default, gaps are filled with model data. Ask for observations only if you don't want that.
