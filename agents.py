"""
agents.py — DealHunter AI
Direct MCP tool calls (no ReAct loops). Much faster + reliable for small LLMs.
"""

import os
import re
import json
import asyncio
from typing import TypedDict, List, Optional
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage


# ── Shared state ────────────────────────────────────────────────
class DealHunterState(TypedDict):
    query: str
    is_tech_product: bool
    product_research: str
    product_urls: List[str]
    reddit_sentiment: str
    github_info: str
    product_images: List[str]
    final_report: str
    progress_log: List[str]


# ── LLM ─────────────────────────────────────────────────────────
def get_llm():
    return ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        temperature=0.1,
        num_ctx=4096,
        num_predict=900,
    )


# ── Direct tool invocation helper ───────────────────────────────
TOOL_TIMEOUT = int(os.getenv("TOOL_TIMEOUT_SECONDS", "60"))
LLM_TIMEOUT  = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))


def find_tool(tools, *keywords):
    """Find first tool whose name contains all keywords."""
    for t in tools:
        n = t.name.lower()
        if all(k.lower() in n for k in keywords):
            return t
    return None


async def call_tool_safe(tool, args: dict) -> str:
    """Call an MCP tool directly with timeout. Returns string result."""
    if tool is None:
        return "(tool not available)"
    try:
        result = await asyncio.wait_for(tool.ainvoke(args), timeout=TOOL_TIMEOUT)
        if isinstance(result, (dict, list)):
            return json.dumps(result, indent=2)[:5000]
        return str(result)[:5000]
    except asyncio.TimeoutError:
        return f"(tool '{tool.name}' timed out after {TOOL_TIMEOUT}s)"
    except Exception as e:
        return f"(tool '{tool.name}' error: {str(e)[:200]})"


async def llm_call_safe(prompt: str) -> str:
    """Single LLM call with timeout."""
    llm = get_llm()
    try:
        response = await asyncio.wait_for(
            llm.ainvoke([HumanMessage(content=prompt)]),
            timeout=LLM_TIMEOUT,
        )
        return response.content
    except asyncio.TimeoutError:
        return "(LLM timed out)"
    except Exception as e:
        return f"(LLM error: {str(e)[:200]})"


# ── URL extractors ───────────────────────────────────────────────
IMAGE_REGEX = re.compile(
    r'https?://[^\s\)<>"\'\\]+?\.(?:jpg|jpeg|png|webp)(?:\?[^\s\)<>"\'\\]{0,200})?',
    re.IGNORECASE,
)
PRODUCT_URL_REGEX = re.compile(
    r'https?://(?:www\.)?(?:amazon\.[a-z.]+|flipkart\.com|bestbuy\.com|'
    r'bhphotovideo\.com|rtings\.com|gsmarena\.com|notebookcheck\.net)'
    r'[^\s\)<>"\'\\]{0,300}',
    re.IGNORECASE,
)
SKIP_IMG = ["favicon", "logo", "sprite", "icon-", "avatar", "banner", "pixel",
            "badge", "rating", "star-", "thumb_", "/sm-", "_sm.", "spacer"]


def extract_image_urls(text: str, max_n: int = 8) -> List[str]:
    if not text:
        return []
    urls, seen = [], set()
    for u in IMAGE_REGEX.findall(text):
        u = u.rstrip(".,;)'\"")
        if any(s in u.lower() for s in SKIP_IMG):
            continue
        if u not in seen and len(u) > 40:
            seen.add(u)
            urls.append(u)
        if len(urls) >= max_n:
            break
    return urls


def extract_product_urls(text: str, max_n: int = 4) -> List[str]:
    urls, seen = [], set()
    for u in PRODUCT_URL_REGEX.findall(text):
        u = u.rstrip(".,;)'\"")
        if u not in seen:
            seen.add(u)
            urls.append(u)
        if len(urls) >= max_n:
            break
    return urls


# ══════════════════════════════════════════════════════════════
# NODE 1: CLASSIFIER  (LLM only)
# ══════════════════════════════════════════════════════════════
async def classify_node(state: DealHunterState) -> dict:
    prompt = (
        f'Is "{state["query"]}" a TECH product (software, framework, library, AI tool) '
        f'or a CONSUMER product (laptop, phone, headphones, appliance, watch)? '
        f'Reply with ONLY one word: TECH or CONSUMER'
    )
    answer = await llm_call_safe(prompt)
    is_tech = "TECH" in answer.strip().upper()[:20]

    log = state.get("progress_log", [])
    log.append(f"🏷️  Classified: {'Tech' if is_tech else 'Consumer'} product")
    return {"is_tech_product": is_tech, "progress_log": log}


# ══════════════════════════════════════════════════════════════
# NODE 2: PRODUCT AGENT  (direct tavily_search call with images=True)
# ══════════════════════════════════════════════════════════════
def make_product_node(search_tools, fetch_tools):
    async def product_node(state: DealHunterState) -> dict:
        log = state.get("progress_log", [])
        log.append("🔍 ProductAgent: calling tavily_search...")

        tavily = find_tool(search_tools, "tavily", "search") or \
                 find_tool(search_tools, "search")

        if tavily is None:
            log.append("❌ No search tool available")
            return {
                "product_research": "No search tool available",
                "product_urls": [],
                "product_images": [],
                "progress_log": log,
            }

        # Direct call to tavily_search — this is fast & deterministic
        raw = await call_tool_safe(tavily, {
            "query": f"best {state['query']} 2025 review buy",
            "max_results": 6,
            "include_images": True,
            "search_depth": "basic",
        })

        # Extract images & product URLs from raw response
        images = extract_image_urls(raw)
        product_urls = extract_product_urls(raw)

        log.append(f"   → tavily returned {len(images)} images, {len(product_urls)} product links")

        # Summarize with LLM (no tools, just text in/out)
        log.append("   → summarizing with LLM...")
        summary_prompt = f"""Based on these web search results, list the top 3 products for: "{state['query']}"

SEARCH RESULTS:
{raw[:3500]}

For EACH product, output:
- **Name**
- Price (with currency)
- Where to buy
- 2 key specs
- 1 pro, 1 con

Use markdown. Be concise."""

        summary = await llm_call_safe(summary_prompt)

        log.append(f"✅ ProductAgent done")
        return {
            "product_research": summary,
            "product_urls": product_urls,
            "product_images": images[:6],
            "progress_log": log,
        }

    return product_node


# ══════════════════════════════════════════════════════════════
# NODE 3: REDDIT AGENT  (direct call: tavily_search site:reddit.com)
# ══════════════════════════════════════════════════════════════
def make_reddit_node(reddit_tools, search_tools):
    async def reddit_node(state: DealHunterState) -> dict:
        log = state.get("progress_log", [])

        # Try Reddit MCP first if loaded
        if reddit_tools:
            log.append("💬 RedditAgent: calling Reddit MCP...")
            tool = reddit_tools[0]
            raw = await call_tool_safe(tool, {"query": state["query"], "limit": 5})
        else:
            log.append("💬 RedditAgent: searching Reddit via Tavily...")
            tavily = find_tool(search_tools, "tavily", "search") or \
                     find_tool(search_tools, "search")
            if tavily is None:
                log.append("⚠️  No tool available for Reddit research")
                return {"reddit_sentiment": "(unavailable)", "progress_log": log}

            raw = await call_tool_safe(tavily, {
                "query": f"site:reddit.com {state['query']} best recommendation review",
                "max_results": 5,
                "search_depth": "basic",
            })

        # Summarize Reddit data
        log.append("   → summarizing community opinions...")
        prompt = f"""From these Reddit/community discussions about "{state['query']}",
extract real user opinions in 5-7 bullet points:

DATA:
{raw[:3000]}

Cover:
- What users RECOMMEND
- What users COMPLAIN about
- Any specific models mentioned

Use markdown bullets. Be concise."""

        summary = await llm_call_safe(prompt)
        log.append("✅ RedditAgent done")
        return {"reddit_sentiment": summary, "progress_log": log}

    return reddit_node


# ══════════════════════════════════════════════════════════════
# NODE 4: GITHUB AGENT  (direct search_repositories call)
# ══════════════════════════════════════════════════════════════
def make_github_node(github_tools):
    async def github_node(state: DealHunterState) -> dict:
        log = state.get("progress_log", [])

        gh_search = find_tool(github_tools, "search_repositories")
        if gh_search is None:
            log.append("⚠️  GitHubAgent skipped — no search_repositories tool")
            return {"github_info": "(not available)", "progress_log": log}

        log.append("🐙 GitHubAgent: calling search_repositories...")
        raw = await call_tool_safe(gh_search, {
            "query": state["query"],
            "per_page": 5,
        })

        # Summarize
        log.append("   → summarizing top repos...")
        prompt = f"""From these GitHub search results, list the top 3 repos for "{state['query']}":

DATA:
{raw[:3000]}

For each:
- **Repo name** (owner/repo)
- ⭐ Stars
- Brief description
- Last updated (if known)

Use markdown. Be concise."""

        summary = await llm_call_safe(prompt)
        log.append("✅ GitHubAgent done")
        return {"github_info": summary, "progress_log": log}

    return github_node


# ══════════════════════════════════════════════════════════════
# NODE 5: REPORT AGENT  (pure LLM synthesis)
# ══════════════════════════════════════════════════════════════
async def report_node(state: DealHunterState) -> dict:
    log = state.get("progress_log", [])
    log.append("✍️  ReportAgent: writing final recommendation...")

    github_part = ""
    if state.get("is_tech_product") and state.get("github_info", ""):
        github_part = f"\n## GitHub Data\n{state['github_info'][:600]}\n"

    prompt = f"""You are an expert purchase advisor. Write a sharp, decisive buying recommendation.

USER WANTS: {state['query']}

## Product Research
{state.get('product_research', '')[:1800]}

## Community Opinions (Reddit)
{state.get('reddit_sentiment', '')[:900]}
{github_part}

Write in clean markdown with these EXACT headers:

## 🥇 Top Pick
**[Product Name]** — [Price with currency]

[1-2 sentence reason]

**Buy at:** [Retailer with link if available]

## 🥈 Runner-up
**[Product Name]** — [Price]

[1-2 sentence reason]

## ⚠️ Avoid
**[Product/issue]**

[Brief reason from Reddit complaints]

## ✅ Final Verdict

[2 decisive sentences combining price, performance, and community sentiment]

Be specific. Include real prices. Don't say "not specified"."""

    report = await llm_call_safe(prompt)
    log.append("✅ Report ready!")
    return {"final_report": report, "progress_log": log}


# ── Routing ──────────────────────────────────────────────────────
def should_run_github(state: DealHunterState) -> str:
    return "github" if state.get("is_tech_product") else "report"