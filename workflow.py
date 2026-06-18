"""
workflow.py — LangGraph workflow

Flow: classify → product (with images) → reddit → [github if tech] → report
"""

from langgraph.graph import StateGraph, END
from agents import (
    DealHunterState,
    classify_node,
    make_product_node,
    make_reddit_node,
    make_github_node,
    report_node,
    should_run_github,
)
from mcp_loader import categorize_tools


def build_workflow(mcp_tools):
    cats = categorize_tools(mcp_tools)

    product_node = make_product_node(cats["search"], cats["fetch"])
    reddit_node  = make_reddit_node(cats["reddit"], cats["search"])
    github_node  = make_github_node(cats["github"])

    workflow = StateGraph(DealHunterState)

    workflow.add_node("classify", classify_node)
    workflow.add_node("product",  product_node)
    workflow.add_node("reddit",   reddit_node)
    workflow.add_node("github",   github_node)
    workflow.add_node("report",   report_node)

    workflow.set_entry_point("classify")
    workflow.add_edge("classify", "product")
    workflow.add_edge("product",  "reddit")

    workflow.add_conditional_edges(
        "reddit",
        should_run_github,
        {"github": "github", "report": "report"},
    )
    workflow.add_edge("github", "report")
    workflow.add_edge("report", END)

    return workflow.compile()


async def run_workflow(app, query: str):
    initial_state = {
        "query": query,
        "is_tech_product": False,
        "product_research": "",
        "product_urls": [],
        "reddit_sentiment": "",
        "github_info": "",
        "product_images": [],
        "final_report": "",
        "progress_log": [],
    }
    return await app.ainvoke(initial_state)