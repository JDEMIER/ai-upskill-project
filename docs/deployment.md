# Deployment Guide

## 1. Deployment Model

This project is designed for **local deployment and learning**. It does not require cloud infrastructure, a web server, or managed databases.

The complete pipeline runs on one machine and produces local Markdown artifacts plus a local SQLite database.

```text
Local machine
    │
    ├── Fetch external news sources
    ├── Call Gemini API
    ├── Store articles in SQLite
    ├── Save intermediate Markdown files
    └── Generate newsletter.md
````

The project has been validated in a Windows PowerShell environment with Python 3.11.

---

## 2. Requirements

### Hardware

Minimum recommended local resources:

* 2 GB RAM
* 1 GB available disk space
* Stable internet connection

### Software

* Python 3.11+
* Git
* A Gemini API key
* Internet access for:

  * Hacker News
  * RSS feeds
  * GitHub Trending
  * Gemini API requests

Optional tools:

* Docker
* SQLite command-line client
* Windows Task Scheduler, cron, or another scheduler

---

## 3. Initial Setup

Clone the repository:

```bash
git clone https://github.com/JDEMIER/ai-upskill-project.git
cd ai-upskill-project
```

Create a virtual environment.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the repository root:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Do not commit `.env` to Git.

---

## 4. Verify the Installation

Activate the environment and run the test suite:

```powershell
pytest tests/ -v
```

Check formatting and linting:

```powershell
ruff format src/ tests/
ruff check src/ tests/
```

Run a simple Gemini connectivity check only when needed, because requests count toward API quota:

```powershell
python -c "import os; from dotenv import load_dotenv; from google import genai; load_dotenv(); client = genai.Client(api_key=os.getenv('GEMINI_API_KEY')); response = client.models.generate_content(model='gemini-3.5-flash', contents='Reply exactly: Gemini connection successful.'); print(response.text)"
```

Expected output:

```text
Gemini connection successful.
```

---

## 5. Run the Complete Pipeline

From the project root, with the virtual environment active:

```powershell
python -m src.complete_pipeline
```

The pipeline performs the following steps:

```text
1. Fetch articles from news sources
2. Save fetched articles as Markdown
3. Store article records in SQLite
4. Filter AI/ML-relevant articles with Gemini
5. Summarize filtered articles
6. Write a final newsletter
```

Generated files include:

```text
data/articles/all_articles.md
data/news_agent.db
data/context/filtered_articles.md
data/context/summary.md
data/output/newsletter.md
```

---

## 6. Gemini Rate Limits

The project uses Gemini through the `google-genai` SDK.

The free tier may limit requests to approximately five requests per minute. To handle this, `NewsFilterAgent` uses:

* A default 13-second pause between article classifications.
* Up to three classification attempts per article.
* Increasing waits between retries.
* Separate handling for provider failures and “not relevant” classifications.
* A safety stop after repeated consecutive provider failures.

For example:

```text
47 articles
× 13 seconds between classifications
≈ 10 minutes minimum runtime
```

Actual runtime can be longer because of network latency, retries, and Gemini response time.

Do not start multiple complete pipeline runs at the same time using the same Gemini project, because they can exceed the shared API quota.

---

## 7. Run Individual Components

Fetch articles only:

```powershell
python -m src.main
```

Run the filter evaluation:

```powershell
python -m src.evaluation.evaluator
```

The evaluation report is written to:

```text
data/evaluation/evaluation_report.md
```

Run all tests:

```powershell
pytest tests/ -v
```

Run tests with coverage:

```powershell
pytest tests/ --cov=src --cov-report=term-missing
```

---

## 8. Scheduling

## Windows Task Scheduler

Use Windows Task Scheduler to run the pipeline automatically.

1. Open **Task Scheduler**.
2. Select **Create Basic Task**.
3. Choose a name, such as `AI News Newsletter`.
4. Select a trigger, for example **Daily** at 9:00 AM.
5. Choose **Start a program**.
6. Configure the action:

```text
Program/script:
C:\path\to\ai-upskill-project\.venv\Scripts\python.exe

Add arguments:
-m src.complete_pipeline

Start in:
C:\path\to\ai-upskill-project
```

Use absolute paths that match your local repository location.

## macOS/Linux Cron

Open the crontab editor:

```bash
crontab -e
```

Add a daily run at 9:00 AM:

```cron
0 9 * * * cd /path/to/ai-upskill-project && /path/to/ai-upskill-project/.venv/bin/python -m src.complete_pipeline
```

Because the pipeline may take several minutes, avoid scheduling it too frequently on the Gemini free tier.

---

## 9. Local Monitoring

The project currently relies on console output and generated local artifacts rather than centralized logging.

Useful files to inspect after a run:

```text
data/articles/all_articles.md
data/context/filtered_articles.md
data/context/summary.md
data/output/newsletter.md
data/evaluation/evaluation_report.md
```

Check the number of stored articles with Python:

```powershell
python -c "import sqlite3; connection = sqlite3.connect('data/news_agent.db'); print(connection.execute('SELECT COUNT(*) FROM articles').fetchone()[0]); connection.close()"
```

Check available article sources:

```powershell
python -c "import sqlite3; connection = sqlite3.connect('data/news_agent.db'); print(connection.execute('SELECT DISTINCT source FROM articles ORDER BY source').fetchall()); connection.close()"
```

---

## 10. Troubleshooting

### `GEMINI_API_KEY not found in environment`

Confirm that:

* `.env` exists in the project root.
* The variable is spelled exactly as `GEMINI_API_KEY`.
* The virtual environment is active.
* The pipeline is started from the project root.

Example `.env` file:

```env
GEMINI_API_KEY=your_key_here
```

### Gemini `429 RESOURCE_EXHAUSTED`

This indicates that Gemini request quota or rate limits were exceeded.

Recommended actions:

1. Stop the running pipeline.
2. Wait for the retry period stated in the provider error.
3. Avoid running another Gemini-dependent command at the same time.
4. Keep the default 13-second delay in `NewsFilterAgent`.
5. Check Gemini quota and billing settings.

Do not interpret articles marked as provider failures as “not relevant.”

### Gemini `503` or temporary provider errors

A `503` usually indicates temporary provider unavailability.

The filter agent retries temporary failures. If repeated failures continue:

1. Wait several minutes.
2. Verify internet connectivity.
3. Retry later.
4. Inspect `data/context/filtered_articles.md` for unclassified articles.

### Empty or incomplete newsletter

Inspect these files in order:

```text
data/articles/all_articles.md
data/context/filtered_articles.md
data/context/summary.md
data/output/newsletter.md
```

Common causes:

* No articles were fetched.
* No articles were classified as AI/ML relevant.
* Gemini requests failed repeatedly.
* The pipeline was interrupted before completion.

### Import errors

Confirm that commands are run from the repository root and use module mode where documented:

```powershell
python -m src.complete_pipeline
```

Avoid running package files directly when they depend on project-root imports.

### Database problems

Delete the local generated database only when you are comfortable rebuilding it from fetched articles:

```powershell
Remove-Item data\news_agent.db
```

The next complete pipeline run will recreate the database.

---

## 11. Optional Docker Deployment

Docker is not required for the learning workflow, but the project can be containerized later.

A starting `Dockerfile` could look like:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "-m", "src.complete_pipeline"]
```

Build the image:

```bash
docker build -t ai-upskill-project .
```

Run it while mounting the local `data` directory and passing the Gemini key:

```bash
docker run --rm \
  --env-file .env \
  -v "$(pwd)/data:/app/data" \
  ai-upskill-project
```

On Windows PowerShell, Docker volume syntax may differ depending on the installed Docker environment.

Before using Docker in production, add:

* Persistent logging
* Scheduled execution
* Secret-management integration
* Retry monitoring
* Output delivery, such as email or cloud storage

---

## 12. Production Considerations

This project is production-inspired but remains a local educational implementation.

A production deployment would benefit from:

* A managed secret store instead of `.env`
* Structured logs and centralized monitoring
* Persistent job queues
* Retry-after parsing from provider responses
* Article deduplication
* Caching of previous LLM decisions
* A larger and more representative evaluation dataset
* Human review for borderline classifications
* Automated newsletter delivery
* Alerting for provider failures

````