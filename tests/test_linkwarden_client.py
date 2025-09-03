"""Tests for the Linkwarden client module."""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock
from requests.exceptions import HTTPError, RequestException

from linkwarden_organizer.linkwarden_client import LinkwardenClient
from linkwarden_organizer.models import LWLink, LWCollection


class TestLinkwardenClient:
    """Test the LinkwardenClient class."""

    def test_client_initialization(self, sample_config):
        """Test client initialization with configuration."""
        client = LinkwardenClient(sample_config)

        assert client.config == sample_config
        assert client.session.headers["Authorization"] == f"Bearer {sample_config.linkwarden_token}"
        assert client.session.headers["Content-Type"] == "application/json"
        assert client.session.headers["Accept"] == "application/json"

    @patch('requests.Session')
    def test_get_collections_success(self, mock_session_class, sample_config):
        """Test successful collection retrieval."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.json.return_value = [
            {"id": 1, "name": "Collection 1", "parentId": None},
            {"id": 2, "name": "Collection 2", "parentId": 1}
        ]
        mock_response.raise_for_status.return_value = None
        mock_session.get.return_value = mock_response

        client = LinkwardenClient(sample_config)
        collections = client.get_collections()

        assert len(collections) == 2
        assert collections[0].id == 1
        assert collections[0].name == "Collection 1"
        assert collections[0].parent_id is None
        assert collections[1].id == 2
        assert collections[1].name == "Collection 2"
        assert collections[1].parent_id == 1

        mock_session.get.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/collections"
        )

    @patch('requests.Session')
    def test_get_collections_empty_response(self, mock_session_class, sample_config):
        """Test collection retrieval with empty response."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.json.return_value = []
        mock_response.raise_for_status.return_value = None
        mock_session.get.return_value = mock_response

        client = LinkwardenClient(sample_config)
        collections = client.get_collections()

        assert len(collections) == 0

    @patch('requests.Session')
    def test_get_collections_none_response(self, mock_session_class, sample_config):
        """Test collection retrieval with None response."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.json.return_value = None
        mock_response.raise_for_status.return_value = None
        mock_session.get.return_value = mock_response

        client = LinkwardenClient(sample_config)
        collections = client.get_collections()

        assert len(collections) == 0

    @patch('requests.Session')
    def test_get_collections_http_error(self, mock_session_class, sample_config):
        """Test collection retrieval with HTTP error."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.raise_for_status.side_effect = HTTPError("404 Not Found")
        mock_session.get.return_value = mock_response

        client = LinkwardenClient(sample_config)

        with pytest.raises(HTTPError):
            client.get_collections()

    @patch('requests.Session')
    def test_create_collection_success(self, mock_session_class, sample_config):
        """Test successful collection creation."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.json.return_value = {
            "response": {
                "id": 3,
                "name": "New Collection",
                "parentId": None
            }
        }
        mock_response.raise_for_status.return_value = None
        mock_session.post.return_value = mock_response

        client = LinkwardenClient(sample_config)
        collection = client.create_collection("New Collection")

        assert collection.id == 3
        assert collection.name == "New Collection"
        assert collection.parent_id is None

        mock_session.post.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/collections",
            data=json.dumps({"name": "New Collection"})
        )

    @patch('requests.Session')
    def test_create_collection_with_parent(self, mock_session_class, sample_config):
        """Test collection creation with parent ID."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.json.return_value = {
            "response": {
                "id": 4,
                "name": "Child Collection",
                "parentId": 1
            }
        }
        mock_response.raise_for_status.return_value = None
        mock_session.post.return_value = mock_response

        client = LinkwardenClient(sample_config)
        collection = client.create_collection("Child Collection", parent_id=1)

        assert collection.id == 4
        assert collection.name == "Child Collection"
        assert collection.parent_id == 1

        mock_session.post.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/collections",
            data=json.dumps({"name": "Child Collection", "parentId": 1})
        )

    @patch('requests.Session')
    def test_delete_collection_success(self, mock_session_class, sample_config):
        """Test successful collection deletion."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 200
        mock_session.delete.return_value = mock_response

        client = LinkwardenClient(sample_config)
        client.delete_collection(1)

        mock_session.delete.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/collections/1"
        )

    @patch('requests.Session')
    def test_delete_collection_403_ignored(self, mock_session_class, sample_config):
        """Test that 403 errors are ignored during deletion."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 403
        mock_session.delete.return_value = mock_response

        client = LinkwardenClient(sample_config)
        # Should not raise an exception
        client.delete_collection(1)

    @patch('requests.Session')
    def test_delete_collection_other_error(self, mock_session_class, sample_config):
        """Test that other errors are raised during deletion."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = HTTPError("500 Internal Server Error")
        mock_session.delete.return_value = mock_response

        client = LinkwardenClient(sample_config)

        with pytest.raises(HTTPError):
            client.delete_collection(1)

    @patch('requests.Session')
    def test_list_links_search_api_success(self, mock_session_class, sample_config):
        """Test successful link listing via search API."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "items": [
                {
                    "id": 1,
                    "url": "https://example.com/1",
                    "name": "Link 1",
                    "description": "Description 1",
                    "collectionId": 1,
                    "tags": [{"name": "tag1"}]
                }
            ],
            "totalPages": 1
        }
        mock_session.get.return_value = mock_response

        client = LinkwardenClient(sample_config)
        links = client.list_links()

        assert len(links) == 1
        assert links[0].id == 1
        assert links[0].url == "https://example.com/1"
        assert links[0].title == "Link 1"
        assert links[0].description == "Description 1"
        assert links[0].collection_id == 1
        assert links[0].tags == ["tag1"]

    @patch('requests.Session')
    def test_list_links_search_api_fallback(self, mock_session_class, sample_config):
        """Test fallback to deprecated API when search API fails."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        # Search API fails
        mock_search_response = Mock()
        mock_search_response.status_code = 500
        mock_search_response.raise_for_status.side_effect = HTTPError("500 Error")

        # Deprecated API succeeds
        mock_links_response = Mock()
        mock_links_response.status_code = 200
        mock_links_response.json.return_value = [
            {
                "id": 1,
                "url": "https://example.com/1",
                "name": "Link 1",
                "description": "Description 1",
                "collectionId": 1,
                "tags": [{"name": "tag1"}]
            }
        ]

        mock_session.get.side_effect = [mock_search_response, mock_links_response]

        client = LinkwardenClient(sample_config)
        links = client.list_links()

        assert len(links) == 1
        assert links[0].id == 1

    def test_parse_link_with_dict_tags(self):
        """Test parsing link with dictionary tags."""
        link_data = {
            "id": 1,
            "url": "https://example.com",
            "name": "Test Link",
            "description": "Test Description",
            "collectionId": 1,
            "tags": [{"name": "tag1"}, {"name": "tag2"}]
        }

        client = LinkwardenClient(Mock())
        link = client._parse_link(link_data)

        assert link.id == 1
        assert link.url == "https://example.com"
        assert link.title == "Test Link"
        assert link.description == "Test Description"
        assert link.collection_id == 1
        assert link.tags == ["tag1", "tag2"]

    def test_parse_link_with_string_tags(self):
        """Test parsing link with string tags."""
        link_data = {
            "id": 2,
            "url": "https://example.com/2",
            "title": "Test Link 2",
            "description": None,
            "collectionId": None,
            "tags": ["tag1", "tag2"]
        }

        client = LinkwardenClient(Mock())
        link = client._parse_link(link_data)

        assert link.id == 2
        assert link.url == "https://example.com/2"
        assert link.title == "Test Link 2"
        assert link.description is None
        assert link.collection_id is None
        assert link.tags == ["tag1", "tag2"]

    def test_parse_link_missing_fields(self):
        """Test parsing link with missing optional fields."""
        link_data = {
            "id": 3,
            "url": "https://example.com/3"
        }

        client = LinkwardenClient(Mock())
        link = client._parse_link(link_data)

        assert link.id == 3
        assert link.url == "https://example.com/3"
        assert link.title == ""  # default empty string
        assert link.description is None
        assert link.collection_id is None
        assert link.tags == []

    @patch('requests.Session')
    def test_update_link_success(self, mock_session_class, sample_config):
        """Test successful link update."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 200
        mock_session.put.return_value = mock_response

        client = LinkwardenClient(sample_config)
        client.update_link(1, title="New Title", collection_id=2)

        expected_payload = json.dumps({
            "name": "New Title",
            "title": "New Title",
            "collectionId": 2
        })

        mock_session.put.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/links/1",
            data=expected_payload
        )

    @patch('requests.Session')
    def test_update_link_title_only(self, mock_session_class, sample_config):
        """Test link update with title only."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 200
        mock_session.put.return_value = mock_response

        client = LinkwardenClient(sample_config)
        client.update_link(1, title="New Title")

        expected_payload = json.dumps({
            "name": "New Title",
            "title": "New Title"
        })

        mock_session.put.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/links/1",
            data=expected_payload
        )

    @patch('requests.Session')
    def test_update_link_collection_only(self, mock_session_class, sample_config):
        """Test link update with collection ID only."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 200
        mock_session.put.return_value = mock_response

        client = LinkwardenClient(sample_config)
        client.update_link(1, collection_id=3)

        expected_payload = json.dumps({
            "collectionId": 3
        })

        mock_session.put.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/links/1",
            data=expected_payload
        )

    @patch('requests.Session')
    def test_bulk_update_links_success(self, mock_session_class, sample_config):
        """Test successful bulk link update."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 200
        mock_session.put.return_value = mock_response

        client = LinkwardenClient(sample_config)
        client.bulk_update_links([1, 2], collection_id=5)

        expected_payload = {
            "links": [{"id": 1}, {"id": 2}],
            "newData": {"collectionId": 5},
        }

        mock_session.put.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/links",
            json=expected_payload
        )

    @patch('requests.Session')
    def test_get_collection_links_count_success(self, mock_session_class, sample_config):
        """Test successful collection link count retrieval."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"total": 42}
        mock_session.get.return_value = mock_response

        client = LinkwardenClient(sample_config)
        count = client.get_collection_links_count(1)

        assert count == 42

        mock_session.get.assert_called_once_with(
            f"{sample_config.linkwarden_url}/api/v1/search",
            params={"collectionId": 1, "perPage": 1, "page": 1}
        )

    @patch('requests.Session')
    def test_get_collection_links_count_fallback(self, mock_session_class, sample_config):
        """Test fallback to deprecated API for link count."""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        # Search API fails
        mock_search_response = Mock()
        mock_search_response.status_code = 500

        # Deprecated API succeeds
        mock_links_response = Mock()
        mock_links_response.status_code = 200
        mock_links_response.json.return_value = {"total": 25}

        mock_session.get.side_effect = [mock_search_response, mock_links_response]

        client = LinkwardenClient(sample_config)
        count = client.get_collection_links_count(1)

        assert count == 25
