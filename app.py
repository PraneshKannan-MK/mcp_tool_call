"""
app.py — DealHunter AI  |  Professional UI
"""

import os
import asyncio
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from mcp_loader import load_mcp_tools
from workflow import build_workflow, run_workflow

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="DealHunter AI",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Design System ─────────────────────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap');

*, *::before, *::after { box-sizing: border-box; }

.stApp {
    background: #0c0c0f;
    font-family: 'Inter', system-ui, sans-serif;
    color: #e2e2e8;
}

#MainMenu, footer, header { visibility: hidden; }
section[data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none; }
.stDeployButton, div[data-testid="stDecoration"] { display: none; }
.block-container { padding-top: 2rem !important; max-width: 1200px !important; }

/* ── Top bar ── */
.topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 0 24px 0;
    border-bottom: 1px solid #1e1e26;
    margin-bottom: 40px;
}
.topbar-logo {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.3rem;
    font-weight: 700;
    color: #fff;
    letter-spacing: -0.3px;
}
.topbar-logo span { color: #f59e0b; }
.topbar-status { font-size: 0.75rem; color: #52525b; letter-spacing: 0.3px; }
.dot-live {
    display: inline-block; width: 6px; height: 6px;
    background: #22c55e; border-radius: 50%;
    margin-right: 6px; vertical-align: middle;
    animation: pulse 2s infinite;
}
@keyframes pulse { 0%,100%{opacity:1;} 50%{opacity:0.3;} }

/* ── Hero ── */
.hero-section { text-align: center; padding: 20px 0 36px 0; }
.hero-eyebrow {
    font-size: 0.7rem; font-weight: 600;
    letter-spacing: 2.5px; text-transform: uppercase;
    color: #f59e0b; margin-bottom: 14px;
}
.hero-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: clamp(2rem, 5vw, 3.4rem);
    font-weight: 700; color: #fff;
    line-height: 1.08; letter-spacing: -1.5px;
    margin-bottom: 14px;
}
.hero-title em { font-style: normal; color: #f59e0b; }
.hero-sub {
    font-size: 0.98rem; color: #71717a;
    max-width: 460px; margin: 0 auto 28px auto;
    line-height: 1.6;
}

/* ── MCP pills ── */
.mcp-row {
    display: flex; justify-content: center;
    gap: 8px; flex-wrap: wrap;
}
.mcp-pill {
    display: inline-flex; align-items: center; gap: 5px;
    background: #18181f; border: 1px solid #2e2e3a;
    border-radius: 100px; padding: 5px 14px;
    font-size: 0.75rem; font-weight: 500; color: #a1a1aa;
}
.mcp-pill.active {
    border-color: #f59e0b44; color: #fff;
    background: #1c1a12;
}
.mcp-pill.active::before {
    content: ''; display: inline-block;
    width: 5px; height: 5px; background: #f59e0b;
    border-radius: 50%;
}
.mcp-pill.inactive { opacity: 0.3; text-decoration: line-through; }

/* ── Section heading ── */
.section-heading {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.7rem; font-weight: 600;
    letter-spacing: 2px; text-transform: uppercase;
    color: #52525b; margin: 36px 0 14px 0;
}

/* ── Pipeline ── */
.pipeline {
    display: flex; gap: 0;
    background: #111116; border: 1px solid #1e1e26;
    border-radius: 12px; overflow: hidden;
    margin: 16px 0;
}
.pipeline-step {
    flex: 1; padding: 14px 16px;
    border-right: 1px solid #1e1e26;
    font-size: 0.78rem; color: #52525b;
}
.pipeline-step:last-child { border-right: none; }
.pipeline-step.done { color: #a1a1aa; }
.pipeline-step.done .ps-icon { filter: grayscale(0); }
.pipeline-step.active { color: #fff; background: #16161c; }
.pipeline-step.active .ps-icon { color: #f59e0b; }
.pipeline-step:not(.done):not(.active) .ps-icon { filter: grayscale(1) opacity(0.4); }
.ps-icon { font-size: 1.1rem; display: block; margin-bottom: 4px; }
.ps-label { font-weight: 600; display: block; }
.ps-detail { color: #3f3f46; font-size: 0.7rem; margin-top: 2px; }

/* ── Image grid ── */
.img-section { margin: 24px 0 8px 0; }

/* ── Report box: render markdown beautifully ── */
.report-container {
    background: linear-gradient(180deg, #111116 0%, #0e0e12 100%);
    border: 1px solid #1e1e26;
    border-radius: 16px;
    padding: 36px 40px;
    margin: 16px 0;
}
.report-container h2 {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1.3rem !important;
    font-weight: 700 !important;
    color: #fff !important;
    margin: 28px 0 12px 0 !important;
    padding-bottom: 8px !important;
    border-bottom: 1px solid #1e1e26 !important;
    letter-spacing: -0.3px !important;
}
.report-container h2:first-child { margin-top: 0 !important; }
.report-container h2:contains("🥇") { color: #f59e0b !important; }
.report-container p {
    color: #d4d4d8 !important;
    font-size: 0.95rem !important;
    line-height: 1.7 !important;
    margin: 8px 0 12px 0 !important;
}
.report-container strong {
    color: #fff !important;
    font-weight: 600 !important;
}
.report-container em { color: #a1a1aa !important; }
.report-container ul, .report-container ol {
    color: #d4d4d8 !important;
    line-height: 1.75 !important;
    margin: 8px 0 14px 0 !important;
}
.report-container li { margin: 4px 0 !important; }
.report-container a {
    color: #f59e0b !important;
    text-decoration: none !important;
    border-bottom: 1px dashed #f59e0b66 !important;
}

/* ── Raw data box ── */
.raw-data {
    background: #0d0d11; border: 1px solid #1e1e26;
    border-radius: 10px; padding: 18px 22px;
    font-size: 0.85rem; color: #a1a1aa;
    line-height: 1.7; max-height: 360px; overflow-y: auto;
}
.raw-data h2, .raw-data h3 {
    color: #fff !important; font-size: 0.95rem !important;
    margin: 10px 0 6px 0 !important;
}
.raw-data strong { color: #e2e2e8 !important; }

/* ── Buttons ── */
.stButton > button {
    background: #f59e0b !important; color: #0c0c0f !important;
    font-weight: 700 !important; font-family: 'Inter', sans-serif !important;
    border: none !important; border-radius: 10px !important;
    padding: 12px 28px !important; font-size: 0.88rem !important;
    letter-spacing: 0.3px !important;
    transition: all 0.15s !important;
}
.stButton > button:hover {
    background: #fbbf24 !important;
    transform: translateY(-1px) !important;
}
.stButton > button[kind="secondary"] {
    background: #18181f !important; color: #a1a1aa !important;
    border: 1px solid #2e2e3a !important; font-weight: 500 !important;
    font-size: 0.78rem !important; padding: 8px 14px !important;
}
.stButton > button[kind="secondary"]:hover {
    background: #1e1e26 !important; color: #fff !important;
    border-color: #f59e0b66 !important;
    transform: none !important;
}

/* ── Text input ── */
div[data-testid="stTextInput"] input {
    background: #141418 !important;
    border: 1.5px solid #2e2e3a !important;
    border-radius: 12px !important;
    color: #fff !important;
    font-size: 1rem !important;
    padding: 14px 18px !important;
    font-family: 'Inter', sans-serif !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #f59e0b !important;
    box-shadow: 0 0 0 3px #f59e0b22 !important;
}

/* ── Expander ── */
.stExpander {
    background: #111116 !important;
    border: 1px solid #1e1e26 !important;
    border-radius: 10px !important;
    margin-bottom: 8px !important;
}
.stExpander summary { font-size: 0.88rem !important; font-weight: 500 !important; }

/* ── Alerts: clean look ── */
div[data-testid="stAlert"] {
    background: #111116 !important;
    border-color: #1e1e26 !important;
    color: #a1a1aa !important;
    border-radius: 10px !important;
    font-size: 0.82rem !important;
    padding: 10px 14px !important;
}

/* ── Images: clean cards ── */
div[data-testid="stImage"] img {
    border-radius: 12px !important;
    border: 1px solid #1e1e26 !important;
    background: #111116 !important;
}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


# ── Init MCP tools ────────────────────────────────────────────
@st.cache_resource(show_spinner=False)
def init_agents():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    clients, tools, successful, failed = loop.run_until_complete(load_mcp_tools())
    app_graph = build_workflow(tools)
    return clients, tools, app_graph, loop, successful, failed


try:
    with st.spinner(""):
        clients, tools, app_graph, loop, successful, failed = init_agents()
    init_ok = True
except Exception as e:
    init_ok = False
    init_error = str(e)


# ── Session state ─────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "pending_query" not in st.session_state:
    st.session_state.pending_query = None


# ── Top bar ───────────────────────────────────────────────────
if init_ok:
    status_html = (
        f'<span class="dot-live"></span>'
        f'{len(tools)} tools · {len(successful)} MCP servers live'
    )
else:
    status_html = "⚠️ MCP init failed"

st.markdown(f"""
<div class="topbar">
    <div class="topbar-logo">Deal<span>Hunter</span> AI</div>
    <div class="topbar-status">{status_html}</div>
</div>
""", unsafe_allow_html=True)


if not init_ok:
    st.error(f"Failed to connect to MCP servers: {init_error}")
    st.info("Check `.env` for TAVILY_API_KEY, ensure `node` and `uvx` are installed.")
    st.stop()


# ── Hero ──────────────────────────────────────────────────────
all_mcps = {"tavily": "Tavily Search", "fetch": "Web Fetch",
            "reddit": "Reddit", "github": "GitHub"}
pills = '<div class="mcp-row">'
for k, label in all_mcps.items():
    cls = "active" if k in successful else "inactive"
    pills += f'<span class="mcp-pill {cls}">{label}</span>'
pills += "</div>"

st.markdown(f"""
<div class="hero-section">
    <div class="hero-eyebrow">AI-Powered Purchase Intelligence</div>
    <h1 class="hero-title">Find the <em>best deal</em><br>before you buy</h1>
    <p class="hero-sub">
        Multi-agent research across the live web — product specs, prices,
        community reviews, and expert picks in one place.
    </p>
    {pills}
</div>
""", unsafe_allow_html=True)


# ── Search input ──────────────────────────────────────────────
c1, c2 = st.columns([5, 1])
with c1:
    query = st.text_input(
        "query",
        placeholder="e.g.  Best gaming laptop under ₹1.5 lakh",
        label_visibility="collapsed",
        key="main_query",
    )
with c2:
    search_clicked = st.button("Search →", type="primary", use_container_width=True)


# ── Quick chips ───────────────────────────────────────────────
SAMPLES = [
    "Gaming laptop under ₹1.5 lakh",
    "Noise cancelling headphones $200",
    "Mechanical keyboard under ₹5000",
    "Best mirrorless camera 2025",
    "Top open source LLM frameworks",
]
chip_cols = st.columns(len(SAMPLES))
for i, s in enumerate(SAMPLES):
    with chip_cols[i]:
        if st.button(s, key=f"chip_{i}", type="secondary", use_container_width=True):
            st.session_state.pending_query = s
            st.rerun()


# ── Resolve query ─────────────────────────────────────────────
query_to_process = None
if search_clicked and query.strip():
    query_to_process = query.strip()
elif st.session_state.pending_query:
    query_to_process = st.session_state.pending_query
    st.session_state.pending_query = None


# ══════════════════════════════════════════════════════════════
# RESULTS
# ══════════════════════════════════════════════════════════════
if query_to_process:
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Pipeline ──────────────────────────────────────────────
    STEPS = [
        ("🏷️", "Classify", "type detection"),
        ("🔍", "Research", "live product data"),
        ("💬", "Community", "reddit opinions"),
        ("✍️", "Synthesize", "final verdict"),
    ]
    pipe_placeholder = st.empty()

    def render_pipeline(done_idx: int):
        h = '<div class="pipeline">'
        for i, (icon, label, detail) in enumerate(STEPS):
            cls = "done" if i < done_idx else ("active" if i == done_idx else "")
            h += f"""<div class="pipeline-step {cls}">
                <span class="ps-icon">{icon}</span>
                <span class="ps-label">{label}</span>
                <span class="ps-detail">{detail}</span>
            </div>"""
        h += "</div>"
        pipe_placeholder.markdown(h, unsafe_allow_html=True)

    render_pipeline(0)

    try:
        final_state = loop.run_until_complete(run_workflow(app_graph, query_to_process))
        render_pipeline(4)

        # ── Product images ────────────────────────────────────
        images = final_state.get("product_images", [])
        if images:
            st.markdown('<div class="section-heading">Product Images</div>',
                        unsafe_allow_html=True)
            img_cols = st.columns(min(len(images), 4))
            for i, img_url in enumerate(images[:4]):
                with img_cols[i]:
                    try:
                        st.image(img_url, use_container_width=True)
                    except Exception:
                        pass

        # ── Final report (render markdown directly) ───────────
        report = final_state.get("final_report", "")
        st.markdown('<div class="section-heading">Recommendation</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="report-container">', unsafe_allow_html=True)
        st.markdown(report)
        st.markdown('</div>', unsafe_allow_html=True)

        # ── Source data ───────────────────────────────────────
        st.markdown('<div class="section-heading">Source Data</div>',
                    unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)
        with col1:
            with st.expander("🔍 Web Research (Tavily)"):
                st.markdown(final_state.get("product_research", "No data"))
        with col2:
            with st.expander("💬 Community Opinions"):
                st.markdown(final_state.get("reddit_sentiment", "No data"))
        with col3:
            if final_state.get("is_tech_product"):
                with st.expander("🐙 GitHub"):
                    st.markdown(final_state.get("github_info", "No data"))
            else:
                with st.expander("ℹ️ Session Log"):
                    for line in final_state.get("progress_log", []):
                        st.text(line)

        # Save history
        st.session_state.history.append({
            "query": query_to_process,
            "report": report,
            "images": images,
        })

    except Exception as e:
        st.error(f"Workflow failed: {e}")
        st.exception(e)


# ── History ───────────────────────────────────────────────────
elif st.session_state.history:
    st.markdown('<div class="section-heading">Recent Searches</div>',
                unsafe_allow_html=True)
    for item in reversed(st.session_state.history[-5:]):
        with st.expander(f"🔎  {item['query']}"):
            if item.get("images"):
                ic = st.columns(min(len(item["images"]), 4))
                for i, img in enumerate(item["images"][:4]):
                    with ic[i]:
                        try:
                            st.image(img, use_container_width=True)
                        except Exception:
                            pass
            st.markdown(item["report"])