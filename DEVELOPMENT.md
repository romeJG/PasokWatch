# Development Guide

## Project Structure

```
PasokWatch/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Configuration settings
│   ├── database.py          # Database connection management
│   ├── worker.py            # Celery worker configuration
│   ├── models/              # SQLAlchemy database models
│   ├── schemas/             # Pydantic validation schemas
│   ├── api/                 # API route handlers
│   │   └── v1/
│   ├── scrapers/            # Web scraping engines
│   ├── nlp/                 # NLP processing pipeline
│   ├── ocr/                 # OCR processing
│   ├── scoring/             # Confidence scoring
│   └── tasks/               # Celery tasks
├── migrations/              # Database migrations
├── tests/                   # Test suite
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

## Development Workflow

### 1. Set Up Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Start Services

```bash
# Start PostgreSQL and Redis
docker-compose up -d db redis

# Wait for services
sleep 5

# Run migrations
alembic upgrade head
```

### 3. Run the Application

```bash
# Terminal 1: API server
uvicorn app.main:app --reload

# Terminal 2: Celery worker
celery -A app.worker.celery worker --loglevel=info

# Terminal 3: Celery beat (scheduler)
celery -A app.worker.celery beat --loglevel=info
```

### 4. Access the API

- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health
- Metrics: http://localhost:8000/metrics

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_nlp.py -v

# Run specific test
pytest tests/test_nlp.py::TestSuspensionDetector::test_detect_english_suspension -v
```

## Code Quality

```bash
# Format code
black app tests
ruff check --fix app tests

# Lint
ruff check app tests
```

## Database Migrations

```bash
# Create new migration (auto-generate from models)
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# View migration history
alembic history
```

## Adding New Scrapers

1. Create a new scraper class in `app/scrapers/`:

```python
from app.scrapers.base import BaseScraper, ScraperResult

class NewScraper(BaseScraper):
    async def scrape(self, url: str) -> ScraperResult:
        # Implement scraping logic
        pass
```

2. Register the scraper in the scraping tasks

3. Add the source to `monitored_sources` table

## Adding New NLP Patterns

1. Edit `app/nlp/patterns.py`:

```python
class SuspensionPatterns:
    NEW_PATTERNS = [
        r'\b(your_pattern_here)\b',
    ]
```

2. Update the detector in `app/nlp/detector.py`

3. Add tests in `tests/test_nlp.py`

## Configuration

Environment variables in `.env`:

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

# API
API_DEBUG=true
LOG_LEVEL=DEBUG
```

## Debugging

### Enable Debug Logging

```bash
# In .env
LOG_LEVEL=DEBUG
API_DEBUG=true
```

### View Logs

```bash
# Docker logs
docker-compose logs -f api
docker-compose logs -f worker

# Application logs (structured JSON)
# Check logs/ directory or stdout
```

### Database Inspection

```bash
# Connect to PostgreSQL
docker-compose exec db psql -U postgres -d pasokwatch

# Useful queries:
SELECT * FROM suspension_announcements ORDER BY created_at DESC LIMIT 10;
SELECT * FROM raw_sources ORDER BY scraped_at DESC LIMIT 10;
SELECT city, COUNT(*) FROM suspension_announcements GROUP BY city;
```

## Performance Tuning

### Database Connection Pool

```python
# In app/database.py
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=20,        # Increase for high traffic
    max_overflow=40,     # Allow extra connections
    pool_pre_ping=True,  # Check connection health
)
```

### Celery Worker Scaling

```bash
# Run multiple workers
celery -A app.worker.celery worker --loglevel=info --concurrency=4

# With autoscaling
celery -A app.worker.celery worker --loglevel=info --autoscale=10,4
```

### Caching

```python
# Use Redis for response caching
from redis import Redis

redis = Redis.from_url(settings.REDIS_URL)

# Cache API response
@cache.cached(timeout=300)
async def get_suspensions():
    ...
```

## Deployment

### Production Docker

```bash
# Build production image
docker-compose -f docker-compose.prod.yml build

# Deploy
docker-compose -f docker-compose.prod.yml up -d
```

### Environment Variables for Production

```bash
# .env.production
DATABASE_URL=postgresql+asyncpg://user:pass@prod-db:5432/pasokwatch
REDIS_URL=redis://prod-redis:6379/0
SECRET_KEY=<strong-random-key>
API_DEBUG=false
LOG_LEVEL=INFO
```

## Troubleshooting

### Database Connection Issues

```bash
# Check if PostgreSQL is running
docker-compose ps db

# View PostgreSQL logs
docker-compose logs db

# Test connection
docker-compose exec db pg_isready -U postgres
```

### Redis Connection Issues

```bash
# Check if Redis is running
docker-compose ps redis

# Test connection
docker-compose exec redis redis-cli ping
```

### Celery Worker Not Processing Tasks

```bash
# Check worker logs
docker-compose logs worker

# Inspect Celery queue
docker-compose exec worker celery -A app.worker.celery inspect active
docker-compose exec worker celery -A app.worker.celery inspect registered
```

### High Memory Usage

```bash
# Check OCR memory (EasyOCR can be heavy)
# Consider disabling OCR if not needed:
# ENABLE_OCR=false in .env

# Limit worker concurrency
celery -A app.worker.celery worker --concurrency=2
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`make test`)
5. Format code (`make format`)
6. Commit with clear messages
7. Submit a pull request

## Code Style

- Follow PEP 8
- Use type hints
- Write docstrings for public methods
- Keep functions small and focused
- Write tests for new features

## Security Considerations

- Never commit `.env` files
- Use strong SECRET_KEY in production
- Enable CORS only for trusted origins
- Implement rate limiting for API
- Sanitize all user inputs
- Use parameterized queries (SQLAlchemy does this)
