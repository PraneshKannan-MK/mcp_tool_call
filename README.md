# 🛒 DealHunter AI

> Multi-agent purchase decision assistant powered by **LangGraph + 5 MCP servers**.
> Gathers live web intelligence to help you make smart buying decisions.

---

## 🎯 What It Does

You ask: *"Best gaming laptop under ₹1.5 lakh"*

DealHunter runs **5 specialist agents in parallel-sequence**, each using different MCP tools:

| Agent | Tools | Purpose |
|---|---|---|
| **Classifier** | LLM only | Decides if product is tech or consumer |
| **ProductAgent** | Brave + Tavily + Fetch MCPs | Finds top options, prices, specs |
| **RedditAgent** | Reddit MCP | Real user opinions & complaints |
| **GitHubAgent** (tech only) | GitHub MCP | Popular repos, alternatives |
| **ReportAgent** | LLM only | Synthesizes final recommendation |

Result: a single coherent buying recommendation with sources.

---

## 🌐 MCP Servers Used (All Open Source, MIT Licensed)

| # | MCP Server | NPM/PyPI Package | Repo | API Key? |
|---|---|---|---|---|
| 1 | **Brave Search** | `@modelcontextprotocol/server-brave-search` | [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers/tree/main/src/brave-search) | ✅ Free (2000/mo) |
| 2 | **Fetch** | `mcp-server-fetch` | [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers/tree/main/src/fetch) | ❌ Not needed |
| 3 | **Tavily** | `tavily-mcp` | [tavily-ai/tavily-mcp](https://github.com/tavily-ai/tavily-mcp) | ✅ Free (1000/mo) |
| 4 | **Reddit** | `@adhikasp/mcp-reddit` | [adhikasp/mcp-reddit](https://github.com/adhikasp/mcp-reddit) | ❌ Not needed |
| 5 | **GitHub** | `@modelcontextprotocol/server-github` | [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers/tree/main/src/github) | ✅ Free PAT |

---

## 📦 Prerequisites

You need:
- **Python 3.10+** (you have this)
- **Node.js 18+** (for `npx` to run JavaScript MCP servers)
- **uv** (for `uvx` to run Python MCP servers)
- **Ollama** running locally with `qwen2.5:3b` (or better, `qwen2.5:7b-instruct`)

### Install Node.js (Windows):
Download from https://nodejs.org/ → install → verify with `node --version`

### Install uv:
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

---

## 🔑 Get Free API Keys (5 min total)

1. **Brave Search:** https://api.search.brave.com/app/keys → Sign up → Get key
2. **Tavily:** https://app.tavily.com/home → Sign up → Copy API key
3. **GitHub PAT:** https://github.com/settings/tokens → "Generate new token (classic)" → tick `public_repo` only → Generate

Paste all 3 into `.env` file.

---

## 🚀 Setup & Run

```powershell
# 1. Navigate to project
cd dealhunter-ai

# 2. Create + activate venv
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Install Python deps
pip install -r requirements.txt

# 4. Pull Ollama model
ollama pull qwen2.5:3b
# Better (more reliable for tool use):
# ollama pull qwen2.5:7b-instruct

# 5. Copy .env.example to .env and fill in your API keys
copy .env.example .env
notepad .env

# 6. Launch
streamlit run app.py
```

First run downloads MCP server packages (~30s). Subsequent runs are fast.

---

## 🏗️ Architecture

```
┌────────────────────────────────────────────────┐
│              Streamlit UI (app.py)             │
└───────────────────┬────────────────────────────┘
                    │
            ┌───────▼───────┐
            │   LangGraph   │  (workflow.py)
            │  Multi-Agent  │
            │   Supervisor  │
            └───────┬───────┘
                    │
       ┌────────────┼────────────┬──────────────┐
       ▼            ▼            ▼              ▼
  ┌────────┐  ┌────────┐  ┌──────────┐  ┌──────────┐
  │Product │  │ Reddit │  │  GitHub  │  │  Report  │
  │ Agent  │  │ Agent  │  │  Agent   │  │  Agent   │
  └───┬────┘  └───┬────┘  └────┬─────┘  └──────────┘
      │           │            │
   ┌──▼──┐     ┌──▼──┐      ┌──▼──┐
   │Brave│     │Reddit│      │GitHub│
   │Tavily│    │ MCP  │      │ MCP  │
   │Fetch │    └─────┘      └─────┘
   └─────┘
      ↑
   All MCP servers managed by mcp_loader.py
   via langchain-mcp-adapters
```

---

## 📁 Project Structure

```
dealhunter-ai/
├── .env                       # Your API keys (don't commit!)
├── .env.example               # Template
├── requirements.txt           # Python deps
├── mcp_loader.py              # Loads & categorizes MCP tools
├── agents.py                  # All agent node definitions
├── workflow.py                # LangGraph workflow assembly
├── app.py                     # Streamlit UI
└── README.md
```

---

## ⚙️ Model Recommendations

| Model | Pros | Cons |
|---|---|---|
| `qwen2.5:3b` | Fast, low RAM | Sometimes fumbles multi-tool calls |
| `qwen2.5:7b-instruct` | **Reliable tool use** ✅ | Needs ~6GB RAM |
| `llama3.1:8b` | Excellent reasoning | Needs ~8GB RAM |

**For demo:** use `qwen2.5:7b-instruct` if your machine allows.

---

## 🐛 Troubleshooting

**"npx not found"** → Install Node.js
**"uvx not found"** → Install uv (see Prerequisites)
**MCP server timeout** → First run downloads packages; wait 30-60s
**Agent loops without answering** → Switch to qwen2.5:7b-instruct
**"BRAVE_API_KEY missing"** → Add it to `.env`

---

## 💡 Why This is a Cool Project

- **5 real MCP servers** — not toy connectors, actual production tools
- **Multi-agent + RAG-style synthesis** — modern agentic pattern
- **Fully local LLM** — no OpenAI API costs
- **Conditional routing** — GitHub agent only runs for tech products
- **Real-time web data** — live Reddit threads, GitHub stars, product prices
- **Resume gold** — "Built LangGraph multi-agent system with 5 MCP integrations"
