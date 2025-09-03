"""Pytest configuration and common fixtures for Linkwarden Organizer tests."""

import pytest
from unittest.mock import Mock, patch
from typing import Dict, Any

from linkwarden_organizer.config import Config
from linkwarden_organizer.models import LWLink, LWCollection


@pytest.fixture
def sample_config():
    """Sample configuration for testing."""
    return Config(
        openai_api_key="test-api-key",
        openai_model="gpt-4o-mini",
        linkwarden_url="https://linkwarden.example.com",
        linkwarden_token="test-token",
        dry_run=False,
        batch_size=10
    )


@pytest.fixture
def sample_links():
    """Sample links for testing."""
    return [
        LWLink(
            id=1,
            url="https://example.com/1",
            title="Example Link 1",
            description="A test link",
            collection_id=1,
            tags=["test", "example"]
        ),
        LWLink(
            id=2,
            url="https://example.com/2",
            title="Example Link 2",
            description="Another test link",
            collection_id=2,
            tags=["test", "demo"]
        ),
        LWLink(
            id=3,
            url="https://example.com/3",
            title="Example Link 3",
            description=None,
            collection_id=None,
            tags=[]
        )
    ]


@pytest.fixture
def sample_collections():
    """Sample collections for testing."""
    return [
        LWCollection(id=1, name="Test Collection 1", parent_id=None),
        LWCollection(id=2, name="Test Collection 2", parent_id=None),
        LWCollection(id=3, name="Nested Collection", parent_id=1)
    ]


@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response."""
    return {
        "collections": [
            {"name": "Development", "description": "Software development resources"},
            {"name": "Design", "description": "Design and UX resources"}
        ],
        "assignments": [
            {"id": 1, "collection": "Development", "new_title": "Better Title 1"},
            {"id": 2, "collection": "Design", "new_title": None},
            {"id": 3, "collection": "Development", "new_title": "Better Title 3"}
        ]
    }


@pytest.fixture
def mock_linkwarden_api_response():
    """Mock Linkwarden API response."""
    return {
        "items": [
            {
                "id": 1,
                "url": "https://example.com/1",
                "name": "Example Link 1",
                "description": "A test link",
                "collectionId": 1,
                "tags": [{"name": "test"}, {"name": "example"}]
            }
        ],
        "total": 1,
        "totalPages": 1
    }


@pytest.fixture
def mock_requests_session():
    """Mock requests session for testing."""
    with patch('requests.Session') as mock_session:
        mock_session_instance = Mock()
        mock_session.return_value = mock_session_instance
        yield mock_session_instance


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client for testing."""
    with patch('openai.OpenAI') as mock_client:
        mock_client_instance = Mock()
        mock_client.return_value = mock_client_instance
        yield mock_client_instance


@pytest.fixture
def mock_environment_vars():
    """Mock environment variables for testing."""
    env_vars = {
        "OPENAI_API_KEY": "test-api-key",
        "OPENAI_MODEL": "gpt-4o-mini",
        "LINKWARDEN_URL": "https://linkwarden.example.com",
        "LINKWARDEN_TOKEN": "test-token",
        "DRY_RUN": "true",
        "BATCH_SIZE": "10"
    }

    with patch.dict('os.environ', env_vars, clear=True):
        yield env_vars
