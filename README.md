# PasokWatch - NCR Suspension Detection System

A production-ready system that detects work and school suspension announcements in NCR (Metro Manila) cities and exposes them through a REST API.

## Features

- 📊 **Multi-source monitoring**: DepEd, MMDA, LGU official pages, verified news outlets
- 🤖 **Intelligent scraping**: Rate-limited, robots.txt compliant, handles HTML/PDF/Images
- 🧠 **NLP pipeline**: Filipino/English text processing for suspension detection
- 📸 **OCR support**: Extract text from image-based announcements
- 🎯 **Confidence scoring**: Automated verification with traceable sources
- 🚀 **FastAPI**: High-performance REST API with automatic documentation
- 📈 **Monitoring**: Prometheus metrics, structured logging, health checks

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)

### Using Docker (Recommended)

```bash
# Clone the repository
git clone <repo-url>
cd PasokWatch

# Copy environment file
cp .env.example .env

# Start all services
docker-compose up -d

# Run database migrations
docker-compose exec api alembic upgrade head

# Check API health
curl http://localhost:8000/health

# Access API documentation
open http://localhost:8000/docs
```

### Local Development

```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (optional, for JS-heavy sites)
playwright install

# Set up environment
cp .env.example .env

# Start PostgreSQL and Redis (using Docker)
docker-compose up -d db redis

# Run migrations
alembic upgrade head

# Run the API
uvicorn app.main:app --reload

# Run worker (for async tasks)
celery -A app.worker.celery worker --loglevel=info

# Run scheduler (for periodic scraping)
celery -A app.worker.celery beat --loglevel=info
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/suspensions` | GET | List suspension announcements |
| `/api/v1/suspensions/active` | GET | Get currently active suspensions |
| `/api/v1/suspensions/{id}` | GET | Get specific suspension details |
| `/api/v1/cities` | GET | List monitored NCR cities |
| `/api/v1/sources` | GET | List data sources with status |
| `/health` | GET | Health check |
| `/metrics` | GET | Prometheus metrics |
| `/docs` | GET | Swagger UI documentation |

## Data Sources

### Tier 1 (Primary - Official)
- DepEd Central Office (deped.gov.ph)
- DepEd NCR Regional Office
- MMDA (mmda.gov.ph)
- NDRRMC Dashboard (monitoring-dashboard.ndrrmc.gov.ph)
- PAGASA (panahon.gov.ph)
- PCOO (pco.gov.ph)

### Tier 2 (LGU Official)
All 17 NCR cities: Quezon City, Manila, Makati, Taguig, Pasig, Mandaluyong, San Juan, Pasay, Caloocan, Malabon, Navotas, Valenzuela, Marikina, Parañaque, Las Piñas, Muntinlupa, Pateros

### Tier 3 (Verified News)
- ABS-CBN News
- GMA News
- Manila Bulletin
- Philippine News Agency
- Rappler

## Confidence Scoring

Announcements are scored based on:
- **Source tier** (0-0.4): Official sources get higher weight
- **Corroboration** (0-0.3): Multiple sources confirming
- **Document format** (0-0.15): Official memos/PDFs
- **Date clarity** (0-0.1): Specific dates mentioned
- **Keyword clarity** (0-0.05): Explicit suspension language

Thresholds:
- **≥ 0.85**: VERIFIED (auto-publish)
- **0.60-0.84**: PENDING (manual review)
- **< 0.60**: FLAGGED (log only)

## Project Structure

```
PasokWatch/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── models/              # SQLAlchemy models
│   │   ├── __init__.py
│   │   ├── raw_source.py
│   │   └── suspension.py
│   ├── schemas/             # Pydantic schemas
│   │   ├── __init__.py
│   │   └── ...
│   ├── api/                 # API routes
│   │   ├── __init__.py
│   │   ├── v1/
│   │   └── ...
│   ├── scrapers/            # Scraping engines
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── html_scraper.py
│   │   ├── pdf_scraper.py
│   │   └── image_scraper.py
│   ├── nlp/                 # NLP pipeline
│   │   ├── __init__.py
│   │   ├── detector.py
│   │   └── patterns.py
│   ├── ocr/                 # OCR pipeline
│   │   ├── __init__.py
│   │   └── processor.py
│   ├── scoring/             # Confidence scoring
│   │   ├── __init__.py
│   │   └── calculator.py
│   ├── worker.py            # Celery worker
│   └── tasks/               # Scheduled tasks
│       ├── __init__.py
│       └── scraping.py
├── migrations/              # Alembic migrations
├── tests/                   # Test suite
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

## Configuration

See `.env.example` for all configuration options:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/pasokwatch

# Redis
REDIS_URL=redis://localhost:6379/0

# Scraping
SCRAPER_RATE_LIMIT_SECONDS=5
SCRAPER_TIMEOUT_SECONDS=30

# OCR
OCR_LANGUAGES=en,fil
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_nlp.py -v
```

## Monitoring

- **Health Check**: `GET /health`
- **Metrics**: `GET /metrics` (Prometheus format)
- **Logs**: Structured JSON logging via structlog

## License

MIT License

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## Disclaimer

This system is designed to aggregate publicly available information from official sources. Always verify with official channels before making decisions based on this data.
