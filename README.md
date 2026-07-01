# AI Upskill Project

**Multi-agent AI/ML news aggregation system with MCP integration**

A local AI-agent pipeline that fetches technology news, identifies AI/ML-relevant articles with Gemini, creates topic summaries, and generates a newsletter in Markdown.

## Features

- **Async news fetching** from Hacker News, RSS feeds, and GitHub Trending
- **AI-powered filtering** with Gemini through the `google-genai` SDK
- **Rate-limit-aware processing** with paced requests and retry handling
- **Multi-agent workflow:** Filter → Summarize → Write
- **MCP integration** for reusable SQLite database tools
- **SQLite storage** for fetched articles
- **Evaluation framework** with Accuracy, Precision, Recall, and F1
- **Automated tests** and Ruff formatting/linting

## Architecture at a Glance

```text
News Sources
Hacker News | RSS | GitHub Trending
              │
              ▼
     Fetch Orchestrator
              │
              ▼
 Markdown article files + SQLite database
              │
              ▼
      NewsFilterAgent
       (Gemini + pacing)
              │
              ▼
      SummarizerAgent
              │
              ▼
        WriterAgent
              │
              ▼
      Markdown newsletter

## Quick Start

### Prerequisites

- Python 3.11+
- A Gemini API key

### Installation

```bash
# Clone repo
git clone https://github.com/JDEMIER/ai-upskill-project.git
cd ai-upskill-project

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your provider API key

# Run the Complete Pipeline
python -m src.complete_pipeline

The pipeline performs these steps:

Fetches articles from external sources.
Saves the fetched articles as Markdown.
Stores article metadata in SQLite.
Filters AI/ML-relevant news with Gemini.
Summarizes the filtered articles by topic.
Produces a newsletter in Markdown.

Generated output is saved locally:

data/articles/             # Raw and combined fetched articles
data/news_agent.db         # SQLite article database
data/context/              # Filtered articles and summaries
data/output/newsletter.md  # Final newsletter


Gemini Rate Limits

The free Gemini tier can limit request frequency. NewsFilterAgent uses a default delay of 13 seconds between article classifications and retries temporary provider failures.

A run with many articles may take several minutes. For example, filtering 47 articles at the default pace can take roughly 10 minutes, excluding retries and network latency.

Provider errors are treated separately from “not relevant” classifications. The agent stops after repeated consecutive provider failures rather than generating a misleading newsletter from incomplete results.

# Architecture

AIUpskillProject/
├── src/
│   ├── agents/
│   │   ├── base_agent.py
│   │   ├── news_filter_agent.py
│   │   ├── summarizer_agent.py
│   │   └── writer_agent.py
│   ├── database/
│   │   └── db_manager.py
│   ├── evaluation/
│   │   └── evaluator.py
│   ├── fetchers/
│   ├── mcp/
│   │   ├── database_server.py
│   │   ├── hello_server.py
│   │   └── simple_client.py
│   ├── skills/
│   │   └── search_skill.py
│   ├── tools/
│   ├── complete_pipeline.py
│   └── main.py
├── tests/
├── data/
│   └── evaluation/
│       └── golden_dataset.json
├── docs/
│   ├── architecture.md
│   └── deployment.md
├── requirements.txt
└── README.md
