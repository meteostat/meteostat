---
title: MCP Server
sidebar_label: Overview
id: mcp-overview
slug: /mcp
sidebar_position: 1
description: Connect Claude, ChatGPT, Copilot and other AI agents to Meteostat's historical weather and climate data.
---

# MCP Server

The Meteostat MCP server gives AI agents access to historical weather and climate data, so you can ask questions in natural language. It works with any agent that supports remote servers using the [Model Context Protocol](https://modelcontextprotocol.io) (MCP).

![Claude uses the Meteostat MCP server to find the hottest day in Frankfurt in the 2020s: 27 June 2026, with a high of 41.1 °C](./demo.gif)

This is the server URL:

```
https://api.meteostat.net/mcp
```

You don't need an account or an API key.

:::warning[Beta]
The MCP server is in beta. Its tools, including their names, parameters and output, may change at any time without notice.
:::

:::info[Rate Limits]
The public MCP server is rate limited. If you send too many requests, it may return the status code 429 (_Too Many Requests_). In that case, please try again later.
:::

## 📚 Installation {#installation}

Choose your agent:

::::::tabs
:::::tab{label="Claude" value="claude" default}

In Claude (web and desktop):

1. Open the [Connectors directory](https://claude.ai/customize/connectors).
2. Select **Add**, then **Add custom connector**.
3. Enter the server URL and confirm. If you're asked about authentication, choose **No sign-in**.

On Team and Enterprise plans, an owner has to add the connector for the organization first.

For Claude Code, run the following command:

```bash
claude mcp add --transport http --scope user meteostat https://api.meteostat.net/mcp
```

:::::
:::::tab{label="ChatGPT" value="chatgpt"}

In ChatGPT on the web:

1. Open [Plugins](https://chatgpt.com/plugins).
2. Select the plus button, then **Add custom MCP server**.
3. Enter a name and the server URL, and choose **No authentication**.
4. Confirm the notice and select **Create as a plugin**.
5. Install the plugin, then type `@` in a chat to select it.

Whether you can add custom MCP servers depends on your plan and workspace permissions.

:::::
:::::tab{label="GitHub Copilot" value="github-copilot"}

In VS Code, run **MCP: Add Server** from the Command Palette, choose **HTTP** and enter the server URL.

For Copilot CLI, run the following command:

```bash
copilot mcp add --transport http meteostat https://api.meteostat.net/mcp
```

:::::
:::::tab{label="Microsoft Copilot" value="microsoft-copilot"}

You can add the server to agents built with Microsoft Copilot Studio:

1. Open the **Tools** page of your agent.
2. Select **Add a tool**, **New tool**, then **Model Context Protocol**.
3. Enter a name, a short description and the server URL.
4. Choose **None** as the authentication type and select **Create**.
5. Create a connection and add the server to your agent.

:::::
:::::tab{label="OpenCode" value="opencode"}

Run the following command:

```bash
opencode mcp add meteostat --global --url https://api.meteostat.net/mcp
```

On OpenCode 1.x, run `opencode mcp add` without arguments and follow the prompts.

:::::
:::::tab{label="Kiro" value="kiro"}

For Kiro CLI, run the following command:

```bash
kiro-cli mcp add --name meteostat --url https://api.meteostat.net/mcp --scope global
```

For the Kiro IDE, add the server to `~/.kiro/settings/mcp.json`, or to `.kiro/settings/mcp.json` for a single workspace:

```json
{
  "mcpServers": {
    "meteostat": {
      "url": "https://api.meteostat.net/mcp"
    }
  }
}
```

:::::
:::::tab{label="Other" value="other"}

Most other agents only need the server URL. Choose **HTTP** or **Streamable HTTP** as the transport and no authentication. Many agents also accept a JSON configuration like this one, although the exact format varies:

```json
{
  "mcpServers": {
    "meteostat": {
      "type": "http",
      "url": "https://api.meteostat.net/mcp"
    }
  }
}
```

:::::
::::::

## 🚀 Usage {#usage}

Now you can ask questions about weather and climate. For example:

> What was the hottest day in Frankfurt in the 2020s?

> Compare the climate of Lisbon and Barcelona. Which city gets more rain in winter?

> Which weather stations are close to Lake Tahoe, and how far back does their data go?

Your agent picks the right tools and answers based on the data it receives. If it answers from memory or searches the web instead, ask it to use Meteostat.

See [Tools](/mcp/tools) for what the server can do.

When you publish results, please credit Meteostat and its data providers as described in the [license](/license).

:::tip[Building with Meteostat?]
The MCP server provides weather data, not documentation. To give your AI agent access to the entire Meteostat documentation, [set up Context7](https://github.com/upstash/context7#installation) and use the [Meteostat docs](https://context7.com/websites/dev_meteostat_net). This is useful if you're building software with one of the Meteostat interfaces.
:::
