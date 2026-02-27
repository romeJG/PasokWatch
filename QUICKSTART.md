# PasokWatch - Quick Start Guide

## What is PasokWatch?

PasokWatch monitors government websites in Metro Manila (NCR) for suspension announcements (classes, work) during typhoons and emergencies.

**What it does:**
- 🕷️ Scrapes official sources (DepEd, MMDA, LGUs, news outlets)
- 🧠 Analyzes content using NLP (Filipino/English)
- 📊 Stores structured data with confidence scores
- 🚀 Exposes data via REST API

---

## Prerequisites Checklist

Before starting, make sure you have:

- [ ] **Docker Desktop** installed and running
  - Download: https://www.docker.com/products/docker-desktop/
  - After installing, open Docker Desktop and wait for "Docker Desktop is running"

- [ ] **Python 3.11+** installed
  - Check: Open Command Prompt, type `python --version`
  - Download: https://www.python.org/downloads/

---

## First-Time Setup

Open Command Prompt in the PasokWatch folder and run:

```bash
setup.bat
```

This will:
1. Create a Python virtual environment
2. Install all required packages
3. Start PostgreSQL and Redis (via Docker)
4. Set up the database

**Wait for it to say "Setup Complete!"**

---

## Starting PasokWatch

### Step 1: Start the API Server

Double-click `start.bat` or run:

```bash
start.bat
```

Keep the Command Prompt window **open** while using the system.

You should see:
```
INFO:    Starting PasokWatch API v1.0.0
INFO:    Database initialized
INFO:    Uvicorn running on http://0.0.0.0:8000
```

### Step 2: Verify It's Working

Open your browser to:
- **http://localhost:8000/docs** - API documentation
- **http://localhost:8000/health** - Health check

---

## Activating Scraping

### Option 1: Manual Scrape (Quick Test)

Open a **new Command Prompt** and run:

```bash
scrape.bat
```

This will immediately scrape:
- DepEd (deped.gov.ph)
- MMDA (mmda.gov.ph)
- PCOO (pco.gov.ph)

You should see output like:
```
Result: {'results': [
  {'url': 'https://www.deped.gov.ph/', 'status': 'saved', 'text_length': 5432},
  {'url': 'https://www.mmda.gov.ph/', 'status': 'saved', 'text_length': 3210},
  ...
]}
```

### Option 2: Automatic Scraping (Continuous)

For continuous background scraping, open **two new Command Prompt windows**:

**Window 1 - Worker:**
```bash
cd C:\Users\j.guillermo\PROJECTS\RANDOMS\PasokWatch
venv\Scripts\activate
celery -A app.worker.celery worker --loglevel=info
```

**Window 2 - Scheduler:**
```bash
cd C:\Users\j.guillermo\PROJECTS\RANDOMS\PasokWatch
venv\Scripts\activate
celery -A app.worker.celery beat --loglevel=info
```

This will automatically scrape:
- **Tier 1 sources**: Every 15 minutes (business hours) / Every hour (off-hours)
- **Tier 2 sources**: Every 30 minutes
- **Tier 3 sources**: Every hour

---

## Accessing the System

Once started, use these URLs:

| Purpose | URL | What it shows |
|---------|-----|---------------|
| **API Docs** | http://localhost:8000/docs | Interactive API documentation |
| **Health** | http://localhost:8000/health | System health status |
| **Cities** | http://localhost:8000/api/v1/cities | All 17 NCR cities monitored |
| **Suspensions** | http://localhost:8000/api/v1/suspensions | List of suspension announcements |
| **Active** | http://localhost:8000/api/v1/suspensions/active | Currently active suspensions |
| **Sources** | http://localhost:8000/api/v1/sources | Monitored data sources |

### Try the API:

1. Open http://localhost:8000/docs
2. Click on `GET /api/v1/cities` → "Try it out" → "Execute"
3. You should see all 17 NCR cities listed

---

## After Scraping

### Check Scraped Data

```bash
# View raw scraped content
curl http://localhost:8000/api/v1/sources

# Or open in browser:
http://localhost:8000/api/v1/sources
```

### View Database Content

```bash
docker-compose exec db psql -U postgres -d pasokwatch -c "SELECT id, source_type, source_url, LEFT(extracted_text, 100) FROM raw_sources ORDER BY scraped_at DESC LIMIT 5;"
```

---

## Stopping PasokWatch

### Stop API Server
Press **Ctrl+C** in the window running `start.bat`

### Stop Scraping Workers
Press **Ctrl+C** in any worker/scheduler windows

### Stop Docker Services
```bash
stop.bat
```
or
```bash
docker-compose down
```

---

## Troubleshooting

### "Docker is not running"
1. Open Docker Desktop from Start Menu
2. Wait for "Docker Desktop is running" message
3. Try `start.bat` again

### "Virtual environment not found"
Run `setup.bat` first to create it.

### "Port 8000 already in use"
Another program is using port 8000. Either:
- Close that program, or
- Edit `.env` and change `API_PORT=8001`

### "Database connection error"
Wait 10-15 seconds after starting - PostgreSQL takes time to initialize.

### "Module not found" errors
Run `setup.bat` again to install dependencies.

### Scraping returns "failed" status
- The website may be down or blocking requests
- Check your internet connection
- Some sites may require JavaScript (enable Playwright in `.env`)

---

## What's Running?

| Service | Port | Purpose |
|---------|------|---------|
| **API Server** | 8000 | FastAPI web server |
| **PostgreSQL** | 5432 | Database (stores scraped data) |
| **Redis** | 6379 | Cache & task queue |

---

## Testing the System

### 1. Check Health
```bash
curl http://localhost:8000/health
```
Expected: `{"status":"healthy","version":"1.0.0",...}`

### 2. List Monitored Cities
```bash
curl http://localhost:8000/api/v1/cities
```
Expected: 17 NCR cities with status

### 3. Run Manual Scrape
```bash
scrape.bat
```
Expected: Results showing saved content

### 4. Check Scraped Data
```bash
docker-compose exec db psql -U postgres -d pasokwatch -c "SELECT COUNT(*) FROM raw_sources;"
```
Expected: Count > 0 after scraping

---

## Daily Use

**To start everything:**
```bash
start.bat          # Start API
scrape.bat         # Run one-time scrape
```

**To stop:**
```bash
Ctrl+C             # Stop API
stop.bat           # Stop Docker
```

**To check status:**
```bash
docker-compose ps  # Check Docker containers
```

---

## Data Sources Monitored

### Tier 1 (Official Government) - Highest Priority
| Source | URL |
|--------|-----|
| DepEd | https://www.deped.gov.ph/ |
| MMDA | https://www.mmda.gov.ph/ |
| PCOO | https://pco.gov.ph/ |

### Tier 2 (NCR Cities)
All 17 Metro Manila cities:
- Quezon City, Manila, Makati, Taguig, Pasig
- Mandaluyong, San Juan, Pasay, Caloocan
- Malabon, Navotas, Valenzuela, Marikina
- Parañaque, Las Piñas, Muntinlupa, Pateros

### Tier 3 (Verified News)
- ABS-CBN News
- GMA News
- Manila Bulletin
- Philippine News Agency
- Rappler

---

## Confidence Scoring

Announcements are scored based on:
- **Source tier** (0-0.4): Official sources get higher weight
- **Corroboration** (0-0.3): Multiple sources confirming
- **Format** (0-0.15): Official memos/PDFs
- **Date clarity** (0-0.1): Specific dates mentioned
- **Keywords** (0-0.05): Explicit suspension language

**Thresholds:**
- **≥ 0.85**: VERIFIED (auto-publish)
- **0.60-0.84**: PENDING (review needed)
- **< 0.60**: FLAGGED (do not publish)

---

## Need Help?

1. **Check logs:** `docker-compose logs`
2. **Verify Docker:** `docker info`
3. **Check status:** `status.bat`
4. **Restart:** `stop.bat` then `start.bat`

---

## Quick Reference

```bash
# First time setup
setup.bat

# Start API server
start.bat

# Run scraping
scrape.bat

# Check system status
status.bat

# Stop everything
stop.bat

# View API docs
http://localhost:8000/docs
```

---

Enjoy using PasokWatch! 🌀
