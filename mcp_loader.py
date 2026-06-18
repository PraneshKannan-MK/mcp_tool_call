"""
mcp_loader.py — Resilient MCP server loader
Loads each MCP server individually so one failure doesn't kill the rest.
Reports clearly which servers loaded and which failed.
"""

import os
import asyncio
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()


def build_server_configs():
    """Build MCP server config dict, omitting servers without API keys."""

    configs = {}

    # 1. Tavily MCP — needs API key (free 1000/mo) — primary web search
    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    if tavily_key and not tavily_key.startswith("your_"):
        configs["tavily"] = {
            "command": "npx",
            "args": ["-y", "tavily-mcp@latest"],
            "env": {"TAVILY_API_KEY": tavily_key},
            "transport": "stdio",
        }

    # 2. Fetch MCP — no API key needed (scrapes web pages)
    configs["fetch"] = {
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "transport": "stdio",
    }

    # 3. GitHub MCP — needs PAT (free)
    gh_pat = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN", "").strip()
    if gh_pat and not gh_pat.startswith("your_"):
        configs["github"] = {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-github"],
            "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": gh_pat},
            "transport": "stdio",
        }

    # 4. Reddit MCP — optional, no key needed (uses public Reddit JSON)
    # Set ENABLE_REDDIT_MCP=false in .env to disable if it fails
    if os.getenv("ENABLE_REDDIT_MCP", "false").lower() == "true":
        configs["reddit"] = {
            "command": "npx",
            "args": ["-y", "@adhikasp/mcp-reddit"],
            "transport": "stdio",
        }

    return configs


async def _load_single_server(name: str, config: dict, timeout: int = 200):
    """Try to load a single MCP server with timeout."""
    client = MultiServerMCPClient({name: config})
    tools = await asyncio.wait_for(client.get_tools(), timeout=timeout)
    return client, tools


async def load_mcp_tools():
    """Load each MCP server individually. Skip failures gracefully."""
    configs = build_server_configs()

    if not configs:
        raise RuntimeError(
            "No MCP servers configured!\n"
            "Add at least TAVILY_API_KEY to your .env file."
        )

    print(f"🔌 Attempting {len(configs)} MCP servers: {list(configs.keys())}")
    print("-" * 60)

    all_tools = []
    clients = []
    successful = []
    failed = {}

    for name, config in configs.items():
        print(f"  → Loading '{name}'...", flush=True)
        try:
            client, tools = await _load_single_server(name, config)
            all_tools.extend(tools)
            clients.append(client)
            successful.append(name)
            tool_names = [t.name for t in tools]
            print(f"  ✅ '{name}' OK ({len(tools)} tools: {tool_names})")
        except asyncio.TimeoutError:
            failed[name] = "Timeout (200s) — server didn't start"
            print(f"  ⏱️  '{name}' TIMED OUT — skipped")
        except Exception as e:
            failed[name] = str(e)[:200]
            print(f"  ❌ '{name}' FAILED: {str(e)[:150]} — skipped")

    print("-" * 60)
    if not all_tools:
        raise RuntimeError(
            f"All MCP servers failed!\n"
            f"Failures: {failed}\n\n"
            "Check: Node.js installed? uv installed? API keys valid?"
        )

    print(f"✅ Loaded {len(all_tools)} tools from {len(successful)} server(s): {successful}")
    if failed:
        print(f"⚠️  Skipped {len(failed)}: {list(failed.keys())}")

    return clients, all_tools, successful, failed


def categorize_tools(tools):
    """Group MCP tools by purpose for agent assignment."""
    categories = {
        "search": [],
        "fetch": [],
        "reddit": [],
        "github": [],
    }

    for tool in tools:
        name = tool.name.lower()

        if any(kw in name for kw in ["tavily", "search", "brave"]):
            categories["search"].append(tool)
        elif "fetch" in name:
            categories["fetch"].append(tool)
        elif "reddit" in name:
            categories["reddit"].append(tool)
        elif any(kw in name for kw in ["github", "repo", "issue", "pull"]):
            categories["github"].append(tool)

    return categories