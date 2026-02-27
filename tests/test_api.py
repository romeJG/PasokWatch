"""
Test API endpoints
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import date

from app.main import app
from app.models.suspension import SuspensionAnnouncement


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_db_session():
    """Create mock database session."""
    session = AsyncMock()
    return session


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check(self, client):
        """Test health check returns healthy status."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] in ["healthy", "degraded", "unhealthy"]
        assert "version" in data
        assert "components" in data


class TestRootEndpoint:
    """Test root endpoint."""
    
    def test_root(self, client):
        """Test root endpoint returns API info."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "name" in data
        assert "version" in data
        assert data["docs"] == "/docs"
        assert data["health"] == "/health"


class TestSuspensionsEndpoint:
    """Test suspensions API endpoints."""
    
    @pytest.mark.asyncio
    async def test_list_suspensions_empty(self, client):
        """Test listing suspensions when empty."""
        with patch('app.api.v1.suspensions.get_db') as mock_get_db:
            mock_db = AsyncMock()
            mock_get_db.return_value = mock_db
            
            # Mock empty result
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = []
            mock_result.scalar.return_value = 0
            mock_db.execute.return_value = mock_result
            
            response = client.get("/api/v1/suspensions")
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["data"] == []
            assert data["meta"]["total"] == 0
    
    @pytest.mark.asyncio
    async def test_list_suspensions_with_data(self, client):
        """Test listing suspensions with data."""
        with patch('app.api.v1.suspensions.get_db') as mock_get_db:
            mock_db = AsyncMock()
            mock_get_db.return_value = mock_db
            
            # Mock suspension data
            mock_suspension = MagicMock(spec=SuspensionAnnouncement)
            mock_suspension.id = "test-uuid"
            mock_suspension.city = "Quezon City"
            mock_suspension.suspension_type = "classes"
            mock_suspension.effective_date = date(2025, 10, 13)
            mock_suspension.verification_status = "verified"
            
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = [mock_suspension]
            mock_result.scalar.return_value = 1
            mock_db.execute.return_value = mock_result
            
            response = client.get("/api/v1/suspensions")
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["meta"]["total"] == 1
    
    @pytest.mark.asyncio
    async def test_filter_by_city(self, client):
        """Test filtering suspensions by city."""
        response = client.get("/api/v1/suspensions?city=Quezon+City")
        
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_filter_by_date(self, client):
        """Test filtering suspensions by date."""
        response = client.get("/api/v1/suspensions?date=2025-10-13")
        
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_filter_by_type(self, client):
        """Test filtering suspensions by type."""
        response = client.get("/api/v1/suspensions?type=classes")
        
        assert response.status_code == 200


class TestCitiesEndpoint:
    """Test cities API endpoints."""
    
    def test_list_cities(self, client):
        """Test listing all monitored cities."""
        response = client.get("/api/v1/cities")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "cities" in data
        assert "total" in data
        assert data["total"] == 17  # All NCR cities
    
    def test_get_city(self, client):
        """Test getting specific city."""
        response = client.get("/api/v1/cities/Quezon City")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["name"] == "Quezon City"
        assert data["region"] == "NCR"


class TestSourcesEndpoint:
    """Test sources API endpoints."""
    
    @pytest.mark.asyncio
    async def test_list_sources(self, client):
        """Test listing all monitored sources."""
        with patch('app.api.v1.sources.get_db') as mock_get_db:
            mock_db = AsyncMock()
            mock_get_db.return_value = mock_db
            
            # Mock empty result
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = []
            mock_db.execute.return_value = mock_result
            
            response = client.get("/api/v1/sources")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "sources" in data
            assert "total" in data
            assert "by_tier" in data


class TestActiveSuspensionsEndpoint:
    """Test active suspensions endpoint."""
    
    @pytest.mark.asyncio
    async def test_active_suspensions(self, client):
        """Test getting active suspensions."""
        response = client.get("/api/v1/suspensions/active")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "data" in data
        assert "meta" in data
    
    @pytest.mark.asyncio
    async def test_active_ncr_only(self, client):
        """Test active suspensions with NCR filter."""
        response = client.get("/api/v1/suspensions/active?ncr_only=true")
        
        assert response.status_code == 200


class TestSuspensionDetailEndpoint:
    """Test suspension detail endpoint."""
    
    @pytest.mark.asyncio
    async def test_suspension_not_found(self, client):
        """Test 404 for non-existent suspension."""
        with patch('app.api.v1.suspensions.get_db') as mock_get_db:
            mock_db = AsyncMock()
            mock_get_db.return_value = mock_db
            
            mock_result = MagicMock()
            mock_result.scalars.return_value.first.return_value = None
            mock_db.execute.return_value = mock_result
            
            response = client.get("/api/v1/suspensions/non-existent-id")
            
            assert response.status_code == 404
