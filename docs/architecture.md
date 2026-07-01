# Architecture Documentation

## 1. System Overview

This project is a local multi-agent system that gathers technology news, identifies AI/ML-relevant content, summarizes it by topic, and produces a Markdown newsletter.

The system combines asynchronous data collection, a local SQLite database, Gemini-based agents, MCP tools, automated tests, and a small evaluation framework.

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
````

## 2. Design Goals

The project was designed around the following goals:

1. **Modularity**
   Each component has a focused responsibility, making the pipeline easier to test, extend, and debug.

2. **Provider-aware AI workflows**
   Gemini API calls are handled with pacing, retries, and explicit error reporting to avoid treating provider failures as model decisions.

3. **Local-first development**
   Articles, intermediate artifacts, SQLite data, and newsletters are generated locally. No cloud infrastructure is required.

4. **Reusability**
   MCP servers and skills expose database capabilities that can be reused by multiple agents or future workflows.

5. **Testability**
   Dependencies are injected where appropriate, and LLM interactions are mocked in unit tests.

6. **Traceability**
   Intermediate Markdown files make it possible to inspect what was fetched, filtered, summarized, and written at every stage.

---

## 3. Core Design Patterns

### Template Method: `BaseAgent`

`BaseAgent` defines the common agent lifecycle:

```text
load context → process context → save result
```

Each concrete agent implements its own versions of:

* `_load_context()`
* `_process()`
* `_save_result()`

This creates a consistent workflow across filtering, summarization, and writing.

### Dependency Injection

Fetchers and supporting components can receive dependencies through their constructors. This makes tests independent from live APIs and allows components to be substituted with mocks.

### Factory Pattern

The fetcher layer includes a factory-based approach for resolving supported news sources and creating the appropriate fetcher implementation.

### Strategy-Oriented Rate Limiting

Rate limiting is handled as a configurable behavior. For Gemini free-tier use, `NewsFilterAgent` applies a default 13-second delay between article classifications.

### MCP Client/Server Separation

Database access is exposed through an MCP server. Agents and skills interact with the database through a client abstraction instead of directly coupling every component to SQLite internals.

---

## 4. Component Architecture

## 4.1 Fetching Layer

### Purpose

The fetching layer retrieves articles from external technology-news sources and transforms them into a common article representation.

### Sources

The complete pipeline currently includes:

* Hacker News
* RSS feeds
* GitHub Trending

### Responsibilities

Fetchers are responsible for:

* Calling external APIs or feeds.
* Handling network and parsing errors.
* Returning normalized article objects.
* Supporting asynchronous collection.
* Respecting concurrency constraints where required.

### Main Components

```text
src/fetchers/
├── base_fetcher.py
├── hackernews_fetcher.py
├── rss_fetcher.py
└── github_trending_fetcher.py
```

The fetch orchestrator coordinates multiple fetchers and saves combined results to Markdown.

### Output

Fetched articles are written to:

```text
data/articles/
├── hackernews_articles.md
├── github_trending_articles.md
└── all_articles.md
```

---

## 4.2 Article Model and Storage

### Article Model

The project uses an article model to represent common fields across different sources:

* Title
* URL
* Publication date
* Source
* Summary
* Optional relevance score

This normalized representation allows fetchers, storage, agents, and tests to work with the same conceptual data structure.

### Markdown Storage

Markdown is used as an intermediate storage format because it is:

* Human-readable
* Easy to inspect during debugging
* Easy to version-control selectively
* Portable across operating systems

### SQLite Database

The project also stores article metadata in a local SQLite database.

```text
data/news_agent.db
```

The database enables:

* Persistent local article storage
* Querying by source
* Searching article records
* Inspecting source coverage
* Reusing fetched data across workflows

The database layer uses `aiosqlite` to support asynchronous database operations.

---

## 4.3 AI Agent Layer

All agents inherit from `BaseAgent`.

```text
src/agents/
├── base_agent.py
├── news_filter_agent.py
├── summarizer_agent.py
└── writer_agent.py
```

### BaseAgent

`BaseAgent` provides:

* Gemini client initialization through `google-genai`
* Environment-variable loading with `python-dotenv`
* A shared execution lifecycle
* Optional Python tool support
* Common output handling conventions

The Gemini API key is loaded from:

```env
GEMINI_API_KEY=your_key_here
```

### NewsFilterAgent

#### Purpose

`NewsFilterAgent` classifies articles as relevant or not relevant to AI/ML.

Relevant topics include examples such as:

* Machine learning
* Large language models
* Neural networks
* Computer vision
* Natural language processing
* Generative AI
* AI applications
* AI safety
* AI ethics

#### Classification Output

For each article, Gemini is asked to return JSON with:

```json
{
  "relevant": true,
  "relevance_score": 1,
  "reasoning": "brief explanation",
  "key_topics": ["topic1", "topic2"]
}
```

Articles with a relevance score of at least `6` are included in the filtered output.

#### Rate Limiting and Reliability

Gemini free-tier projects can be limited to approximately five requests per minute. To account for this:

* The filter waits 13 seconds between article classifications by default.
* Temporary provider failures are retried up to three times.
* Retry waits increase by attempt.
* Provider failures are recorded separately from “not relevant” decisions.
* The agent stops after three consecutive provider failures to avoid continuing through a persistent API outage.
* If no article can be classified, the pipeline stops instead of producing a misleading empty newsletter.

This distinction is important:

```text
Provider failure ≠ article is not relevant
```

#### Output

```text
data/context/filtered_articles.md
```

The file includes relevant articles and, when applicable, a separate section for articles that could not be classified because of provider errors.

### SummarizerAgent

#### Purpose

`SummarizerAgent` receives filtered articles and creates concise topic-based summaries.

#### Responsibilities

* Parses the filtered Markdown output.
* Groups articles using available topic information.
* Generates concise summaries through Gemini.
* Saves a structured digest for the writer agent.

#### Output

```text
data/context/summary.md
```

### WriterAgent

#### Purpose

`WriterAgent` converts the topic summaries into a readable AI/ML newsletter.

#### Responsibilities

* Loads the topic digest.
* Produces a professional newsletter format.
* Saves final content in Markdown.

#### Output

```text
data/output/newsletter.md
```

---

## 4.4 Tools and Skills

### Python Tools

The project includes reusable Python-callable tools in:

```text
src/tools/
```

Examples include:

* A calculator tool
* A mock web-search tool

`BaseAgent` supports registering Python functions as Gemini tools when an agent needs tool access.

### SearchSkill

`SearchSkill` is a reusable abstraction over the database MCP server.

```text
src/skills/search_skill.py
```

It allows higher-level workflows to search stored articles without embedding database protocol details directly inside an agent.

---

## 4.5 MCP Integration

### Purpose

The Model Context Protocol (MCP) provides a standardized way to expose tools and resources to AI systems.

This project uses MCP to make the SQLite article database available through local tools.

### MCP Components

```text
src/mcp/
├── hello_server.py
├── simple_client.py
├── database_server.py
└── test_database_server.py
```

### Database MCP Server

The database MCP server exposes tools for:

* `query_articles`
* `search_articles`
* `get_sources`

The server communicates through standard input/output transport.

### Why Standard Error Is Used for Logs

MCP uses standard output for protocol communication. Database initialization and diagnostic messages are sent to standard error so that they do not corrupt the MCP message stream.

### Benefits of MCP in This Project

* Separates agent logic from database implementation details.
* Makes database tools reusable.
* Supports future agents without duplicating integration code.
* Introduces an industry-relevant tool protocol.

---

## 4.6 Evaluation Framework

### Purpose

The evaluation framework measures the quality of relevance classification.

### Golden Dataset

The dataset is stored at:

```text
data/evaluation/golden_dataset.json
```

It contains 10 hand-labeled cases:

* 6 relevant AI/ML examples
* 4 non-relevant examples

The examples include intentionally clear positive and negative cases, such as LLM releases, machine-learning applications, databases, JavaScript frameworks, and food content.

### Evaluator

The evaluator is implemented in:

```text
src/evaluation/evaluator.py
```

It runs the filter classification logic against the labeled examples and produces:

* Accuracy
* Precision
* Recall
* F1 score
* Per-case predictions
* Provider-failure counts

### Provider Failures in Evaluation

Provider errors are excluded from quality metrics.

This prevents a temporary Gemini quota error from being incorrectly counted as a model classification mistake.

The evaluator also spaces Gemini calls by default to avoid rate-limit errors.

### Evaluation Report

```text
data/evaluation/evaluation_report.md
```

The most recent local evaluation completed successfully with:

```text
Accuracy:  100.0%
Precision: 100.0%
Recall:    100.0%
F1 Score:  1.000
Evaluated: 10/10
Provider failures: 0
```

These results represent performance on a small, hand-designed baseline dataset. They should not be interpreted as proof of identical performance on ambiguous or real-world news articles.

---

## 5. Complete Pipeline Flow

The complete pipeline is implemented in:

```text
src/complete_pipeline.py
```

Run it with:

```bash
python -m src.complete_pipeline
```

### Execution Flow

```text
1. Fetch external articles
        ↓
2. Save source-specific and combined Markdown files
        ↓
3. Store article records in SQLite
        ↓
4. Filter AI/ML-relevant content with Gemini
        ↓
5. Summarize filtered articles by topic
        ↓
6. Generate newsletter Markdown
```

### Error Handling Philosophy

The pipeline distinguishes between different types of issues:

| Type of issue                                             | Expected behavior                                            |
| --------------------------------------------------------- | ------------------------------------------------------------ |
| A source fetch fails                                      | Other sources can still return articles                      |
| One article cannot be classified                          | The failure is recorded separately                           |
| Gemini rate limit occurs                                  | The filter retries after waiting                             |
| Repeated provider failures occur                          | The filter stops rather than continuing unreliably           |
| No articles can be classified                             | The pipeline stops before generating a misleading newsletter |
| No relevant articles are found after valid classification | A minimal downstream output may still be generated           |

---

## 6. Data Flow

```text
External APIs and feeds
        ↓
Fetcher implementations
        ↓
Article model normalization
        ↓
Markdown storage and SQLite persistence
        ↓
NewsFilterAgent / Gemini classification
        ↓
Filtered articles Markdown
        ↓
SummarizerAgent / Gemini summaries
        ↓
Topic digest Markdown
        ↓
WriterAgent / Gemini newsletter generation
        ↓
Final newsletter Markdown
```

---

## 7. Technology Choices

| Technology       | Reason for Use                                                        |
| ---------------- | --------------------------------------------------------------------- |
| Python 3.11+     | Readable language with strong async and AI ecosystem support          |
| `aiohttp`        | Async HTTP requests for fetchers                                      |
| `feedparser`     | RSS feed parsing                                                      |
| `google-genai`   | Official-style Gemini SDK integration                                 |
| Gemini           | LLM-based relevance classification, summaries, and newsletter writing |
| MCP              | Standardized reusable local tools                                     |
| SQLite           | Lightweight local persistence without server infrastructure           |
| `aiosqlite`      | Async interface to SQLite                                             |
| `pytest`         | Automated testing                                                     |
| `pytest-asyncio` | Async test support                                                    |
| Ruff             | Formatting and linting                                                |
| Markdown         | Transparent, portable intermediate artifacts                          |

---

## 8. Performance Considerations

### Fetching

External source fetching is asynchronous and can retrieve multiple sources efficiently.

### LLM Calls

LLM calls are the main performance constraint.

With the default Gemini pacing:

```text
13 seconds per classification
× 47 articles
≈ 10 minutes minimum
```

This estimate does not include retries, response generation time, or network latency.

### Current Bottlenecks

* Gemini API request limits
* Network availability
* Sequential article classification
* External API response time

### Future Optimizations

Potential improvements include:

* Batch classification prompts
* Caching prior relevance decisions
* Deduplicating articles before LLM classification
* Configurable source limits
* Separate rate-limit profiles for different Gemini plans
* Background scheduling
* Persistent retry queues

---

## 9. Security and Configuration

### API Keys

Gemini credentials are stored in a local `.env` file:

```env
GEMINI_API_KEY=your_key_here
```

The `.env` file is excluded from version control.

### Safe Practices

* Never commit API keys.
* Never include API keys in logs, screenshots, or documentation.
* Keep `.venv/` excluded from Git.
* Review generated Markdown before sharing it externally.
* Treat external article content as untrusted input.
* Validate expected fields in structured LLM responses.

### Database Safety

Database access is isolated through the database manager and MCP layer. This reduces the need for agents to construct direct database queries.

---

## 10. Testing Strategy

The project includes automated tests for:

* Article model creation and validation
* Article transformation
* Fetchers
* Async orchestration
* Dependency injection
* Factory behavior
* Rate limiting
* Storage
* MCP-related components
* Filter-agent behavior
* Summarizer and writer agents
* Complete-pipeline orchestration
* Evaluation metrics and report generation

Run all tests with:

```bash
pytest tests/ -v
```

Run tests with coverage:

```bash
pytest tests/ --cov=src --cov-report=term-missing
```

Unit tests mock Gemini-dependent behavior where needed so they remain fast, deterministic, and independent from API quota availability.

---

## 11. Future Enhancements

### More Data Sources

* arXiv research papers
* Reddit communities
* Product announcements
* AI company blogs
* Industry newsletters

### Better Evaluation

* A larger and more ambiguous golden dataset
* Human review workflows
* Score-calibration metrics
* Prompt comparisons
* Model comparisons
* Regression testing across releases

### Stronger Reliability

* Structured provider-specific error types
* Retry-after parsing from API responses
* Persistent job queues
* Resumable pipeline runs
* Caching and deduplication
* Batch inference

### Deployment

* Docker containerization
* Scheduled runs through cron or Windows Task Scheduler
* Centralized logging
* Cloud-hosted storage
* Web dashboard for newsletters and evaluations

### Product Features

* Personalized topic preferences
* Email distribution
* Multi-language newsletter generation
* Semantic search
* Article ranking based on user interests
