#!/bin/bash
# Setup script for PasokWatch
# Run this to initialize the development environment

set -e

echo "=== PasokWatch Setup ==="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.11"

if [[ "$python_version" != "$required_version" ]]; then
    echo "Warning: Python $required_version is recommended (you have $python_version)"
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python -m venv venv
    echo "Virtual environment created."
else
    echo "Virtual environment already exists."
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate  # For Linux/Mac
# For Windows: venv\Scripts\activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt

# Install Playwright browsers (optional)
echo ""
echo "Installing Playwright browsers (optional, for JS-heavy sites)..."
playwright install

# Create .env file
echo ""
echo "Creating .env file..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ".env file created. Please update with your settings."
else
    echo ".env file already exists."
fi

# Start Docker services (optional)
echo ""
echo "Starting Docker services (PostgreSQL and Redis)..."
docker-compose up -d db redis

# Wait for services to be ready
echo ""
echo "Waiting for services to be ready..."
sleep 5

# Run migrations
echo ""
echo "Running database migrations..."
alembic upgrade head

echo ""
echo "=== Setup Complete! ==="
echo ""
echo "Next steps:"
echo "1. Update .env with your settings"
echo "2. Start the API: uvicorn app.main:app --reload"
echo "3. Start the worker: celery -A app.worker.celery worker --loglevel=info"
echo "4. Start the scheduler: celery -A app.worker.celery beat --loglevel=info"
echo "5. Access API docs: http://localhost:8000/docs"
echo ""
