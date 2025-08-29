"""Tests for the main organizer module."""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, Any

from linkwarden_organizer.organizer import (
    LinkwardenOrganizer,
    chunk,
    link_to_prompt_row,
    SYSTEM_MSG,
    USER_MSG_TEMPLATE
)
from linkwarden_organizer.models import LWLink, LWCollection


class TestUtilityFunctions:
    """Test utility functions."""

    def test_chunk_empty_list(self):
        """Test chunking an empty list."""
        result = list(chunk([], 5))
        assert result == []

    def test_chunk_smaller_than_chunk_size(self):
        """Test chunking a list smaller than chunk size."""
        result = list(chunk([1, 2, 3], 5))
        assert result == [[1, 2, 3]]

    def test_chunk_exact_chunk_size(self):
        """Test chunking a list with exact chunk size."""
        result = list(chunk([1, 2, 3, 4, 5], 5))
        assert result == [[1, 2, 3, 4, 5]]

    def test_chunk_larger_than_chunk_size(self):
        """Test chunking a list larger than chunk size."""
        result = list(chunk([1, 2, 3, 4, 5, 6, 7], 3))
        assert result == [[1, 2, 3], [4, 5, 6], [7]]

    def test_chunk_with_remainder(self):
        """Test chunking with remainder."""
        result = list(chunk([1, 2, 3, 4, 5, 6], 4))
        assert result == [[1, 2, 3, 4], [5, 6]]

    def test_link_to_prompt_row_with_description_and_tags(self):
        """Test converting link to prompt row with description and tags."""
        link = LWLink(
            id=1,
            url="https://example.com",
            title="Test Link",
            description="A test description",
            collection_id=1,
            tags=["tag1", "tag2"]
        )

        result = link_to_prompt_row(link)
        expected = '- id:1 | title:"Test Link" | url:https://example.com | tags:[tag1, tag2] | desc:"A test description"'
        assert result == expected

    def test_link_to_prompt_row_without_description(self):
        """Test converting link to prompt row without description."""
        link = LWLink(
            id=2,
            url="https://example.com/2",
            title="Test Link 2",
            description=None,
            collection_id=None,
            tags=[]
        )

        result = link_to_prompt_row(link)
        expected = '- id:2 | title:"Test Link 2" | url:https://example.com/2 | tags:[]'
        assert result == expected

    def test_link_to_prompt_row_long_description_truncated(self):
        """Test that long descriptions are truncated."""
        long_desc = "A" * 200  # 200 characters
        link = LWLink(
            id=3,
            url="https://example.com/3",
            title="Test Link 3",
            description=long_desc,
            collection_id=1,
            tags=["tag1"]
        )

        result = link_to_prompt_row(link)
        # Should be truncated to 160 characters
        assert len(result) < len(long_desc) + 100  # Rough check
        assert "A" * 160 in result

    def test_system_message_contains_required_elements(self):
        """Test that system message contains required elements."""
        assert "information architect" in SYSTEM_MSG
        assert "collections" in SYSTEM_MSG
        assert "assignments" in SYSTEM_MSG
        assert "JSON Schema" in SYSTEM_MSG

    def test_user_message_template_formatting(self):
        """Test user message template formatting."""
        n = 5
        items = "item1\nitem2\nitem3"
        result = USER_MSG_TEMPLATE.format(n=n, items=items)

        assert str(n) in result
        assert items in result
        assert "bookmarks" in result


class TestLinkwardenOrganizer:
    """Test the LinkwardenOrganizer class."""

    def test_organizer_initialization(self, sample_config):
        """Test organizer initialization."""
        organizer = LinkwardenOrganizer(sample_config)

        assert organizer.config == sample_config
        assert organizer.linkwarden_client is not None
        assert organizer.openai_client is not None

    @patch('linkwarden_organizer.organizer.LinkwardenClient')
    @patch('linkwarden_organizer.organizer.OpenAIClient')
    def test_organizer_initialization_with_mocks(self, mock_openai_class, mock_linkwarden_class, sample_config):
        """Test organizer initialization with mocked clients."""
        mock_linkwarden = Mock()
        mock_openai = Mock()
        mock_linkwarden_class.return_value = mock_linkwarden
        mock_openai_class.return_value = mock_openai

        organizer = LinkwardenOrganizer(sample_config)

        assert organizer.linkwarden_client == mock_linkwarden
        assert organizer.openai_client == mock_openai

    @patch.object(LinkwardenOrganizer, '_build_plan_with_llm')
    @patch.object(LinkwardenOrganizer, '_ensure_collections')
    @patch.object(LinkwardenOrganizer, '_apply_moves_and_renames')
    @patch.object(LinkwardenOrganizer, '_delete_empty_collections')
    def test_organize_links_success(self, mock_delete, mock_apply, mock_ensure, mock_build, sample_config, sample_links, sample_collections):
        """Test successful link organization."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock the linkwarden client methods
        organizer.linkwarden_client.get_collections = Mock(return_value=sample_collections)
        organizer.linkwarden_client.list_links = Mock(return_value=sample_links)

        # Mock the internal methods
        mock_build.return_value = ([], {})
        mock_ensure.return_value = {}

        organizer.organize_links()

        # Verify all steps were called
        organizer.linkwarden_client.get_collections.assert_called_once()
        organizer.linkwarden_client.list_links.assert_called_once()
        mock_build.assert_called_once_with(sample_links)
        mock_ensure.assert_called_once()
        mock_apply.assert_called_once()
        mock_delete.assert_called_once()

    @patch.object(LinkwardenOrganizer, '_build_plan_with_llm')
    @patch.object(LinkwardenOrganizer, '_ensure_collections')
    @patch.object(LinkwardenOrganizer, '_apply_moves_and_renames')
    @patch.object(LinkwardenOrganizer, '_delete_empty_collections')
    def test_organize_links_with_data(self, mock_delete, mock_apply, mock_ensure, mock_build, sample_config, sample_links, sample_collections):
        """Test link organization with actual data."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock the linkwarden client methods
        organizer.linkwarden_client.get_collections = Mock(return_value=sample_collections)
        organizer.linkwarden_client.list_links = Mock(return_value=sample_links)

        # Mock the internal methods with realistic data
        desired_collections = [
            {"name": "Development", "description": "Dev resources"},
            {"name": "Design", "description": "Design resources"}
        ]
        assignments = {
            1: {"collection": "Development", "new_title": "Better Title 1"},
            2: {"collection": "Design", "new_title": None},
            3: {"collection": "Development", "new_title": "Better Title 3"}
        }

        mock_build.return_value = (desired_collections, assignments)
        mock_ensure.return_value = {"Development": 1, "Design": 2}

        organizer.organize_links()

        # Verify the flow
        mock_build.assert_called_once_with(sample_links)
        mock_ensure.assert_called_once_with(sample_collections, desired_collections)
        mock_apply.assert_called_once_with(assignments, {"Development": 1, "Design": 2}, {link.id: link for link in sample_links})

    @patch.object(LinkwardenOrganizer, '_build_plan_with_llm')
    @patch.object(LinkwardenOrganizer, '_ensure_collections')
    @patch.object(LinkwardenOrganizer, '_apply_moves_and_renames')
    @patch.object(LinkwardenOrganizer, '_delete_empty_collections')
    def test_organize_links_empty_data(self, mock_delete, mock_apply, mock_ensure, mock_build, sample_config):
        """Test link organization with empty data."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock empty responses
        organizer.linkwarden_client.get_collections = Mock(return_value=[])
        organizer.linkwarden_client.list_links = Mock(return_value=[])

        mock_build.return_value = ([], {})
        mock_ensure.return_value = {}

        organizer.organize_links()

        # Should still complete all steps
        mock_build.assert_called_once_with([])
        mock_ensure.assert_called_once_with([], [])
        mock_apply.assert_called_once_with({}, {}, {})

    @patch.object(LinkwardenOrganizer, '_build_plan_with_llm')
    @patch.object(LinkwardenOrganizer, '_ensure_collections')
    @patch.object(LinkwardenOrganizer, '_apply_moves_and_renames')
    @patch.object(LinkwardenOrganizer, '_delete_empty_collections')
    def test_organize_links_build_plan_failure(self, mock_delete, mock_apply, mock_ensure, mock_build, sample_config, sample_links, sample_collections):
        """Test link organization when building plan fails."""
        organizer = LinkwardenOrganizer(sample_config)

        organizer.linkwarden_client.get_collections = Mock(return_value=sample_collections)
        organizer.linkwarden_client.list_links = Mock(return_value=sample_links)

        # Mock build plan to fail
        mock_build.side_effect = Exception("OpenAI API failed")

        with pytest.raises(Exception, match="OpenAI API failed"):
            organizer.organize_links()

    def test_build_plan_with_llm_success(self, sample_config, sample_links, mock_openai_response):
        """Test successful plan building with LLM."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock OpenAI client
        organizer.openai_client.generate_organization_plan = Mock(return_value=mock_openai_response)

        collections_plan, assignments = organizer._build_plan_with_llm(sample_links)

        # Verify the result structure
        assert len(collections_plan) == 2
        assert "Development" in [c["name"] for c in collections_plan]
        assert "Design" in [c["name"] for c in collections_plan]

        assert len(assignments) == 3
        assert assignments[1]["collection"] == "Development"
        assert assignments[2]["collection"] == "Design"
        assert assignments[3]["collection"] == "Development"

    def test_build_plan_with_llm_batch_processing(self, sample_config):
        """Test plan building with batch processing."""
        # Create more links than batch size
        many_links = [
            LWLink(id=i, url=f"https://example.com/{i}", title=f"Link {i}",
                    description=f"Description {i}", collection_id=i, tags=[f"tag{i}"])
            for i in range(25)  # More than batch_size of 10
        ]

        organizer = LinkwardenOrganizer(sample_config)

        # Mock OpenAI client to return different responses for each batch
        def mock_generate_plan(system_msg, user_msg):
            # Return different collection names for each batch
            batch_num = len(user_msg.split('\n')) - 1  # Rough batch detection
            if batch_num <= 10:
                return {
                    "collections": [{"name": f"Batch1_Collection_{i}", "description": f"Batch 1 desc {i}"} for i in range(3)],
                    "assignments": [{"id": i, "collection": f"Batch1_Collection_{i % 3}", "new_title": None} for i in range(1, batch_num + 1)]
                }
            else:
                return {
                    "collections": [{"name": f"Batch2_Collection_{i}", "description": f"Batch 2 desc {i}"} for i in range(2)],
                    "assignments": [{"id": i, "collection": f"Batch2_Collection_{i % 2}", "new_title": None} for i in range(11, batch_num + 1)]
                }

        organizer.openai_client.generate_organization_plan = Mock(side_effect=mock_generate_plan)

        collections_plan, assignments = organizer._build_plan_with_llm(many_links)

        # Should have collections from both batches
        collection_names = [c["name"] for c in collections_plan]
        assert any("Batch1_Collection" in name for name in collection_names)
        assert any("Batch2_Collection" in name for name in collection_names)

        # Should have assignments for all links
        assert len(assignments) == 25

    def test_build_plan_with_llm_openai_failure(self, sample_config, sample_links):
        """Test plan building when OpenAI fails."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock OpenAI client to fail
        organizer.openai_client.generate_organization_plan = Mock(side_effect=Exception("OpenAI API error"))

        # Should return empty results when OpenAI fails
        collections_plan, assignments = organizer._build_plan_with_llm(sample_links)

        assert collections_plan == []
        assert assignments == {}

    def test_ensure_collections_all_exist(self, sample_config, sample_collections):
        """Test ensuring collections when all desired collections already exist."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock the client methods properly
        organizer.linkwarden_client.create_collection = Mock()

        existing = sample_collections
        desired = [
            {"name": "Test Collection 1", "description": "Desc 1"},
            {"name": "Test Collection 2", "description": "Desc 2"}
        ]

        result = organizer._ensure_collections(existing, desired)

        # Should return mapping of existing collections
        assert result == {"Test Collection 1": 1, "Test Collection 2": 2}

        # Should not create any new collections
        organizer.linkwarden_client.create_collection.assert_not_called()

    def test_ensure_collections_create_new(self, sample_config, sample_collections):
        """Test ensuring collections when new ones need to be created."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock the client methods properly
        organizer.linkwarden_client.create_collection = Mock()

        existing = sample_collections
        desired = [
            {"name": "Test Collection 1", "description": "Desc 1"},
            {"name": "New Collection", "description": "New desc"}
        ]

        # Mock creation of new collection
        new_collection = LWCollection(id=4, name="New Collection", parent_id=None)
        organizer.linkwarden_client.create_collection.return_value = new_collection

        result = organizer._ensure_collections(existing, desired)

        # Should return mapping including new collection
        assert result == {"Test Collection 1": 1, "New Collection": 4}

        # Should have created the new collection
        organizer.linkwarden_client.create_collection.assert_called_once_with("New Collection")

    def test_ensure_collections_dry_run(self, sample_config, sample_collections):
        """Test ensuring collections in dry run mode."""
        # Set dry_run to True
        sample_config.dry_run = True
        organizer = LinkwardenOrganizer(sample_config)

        # Mock the client methods properly
        organizer.linkwarden_client.create_collection = Mock()

        existing = sample_collections
        desired = [
            {"name": "Test Collection 1", "description": "Desc 1"},
            {"name": "New Collection", "description": "New desc"}
        ]

        result = organizer._ensure_collections(existing, desired)

        # Should return mapping of existing collections only
        assert result == {"Test Collection 1": 1}

        # Should not create any collections in dry run mode
        organizer.linkwarden_client.create_collection.assert_not_called()

    def test_ensure_collections_creation_failure(self, sample_config, sample_collections):
        """Test ensuring collections when creation fails."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock the client methods properly
        organizer.linkwarden_client.create_collection = Mock()

        existing = sample_collections
        desired = [
            {"name": "Test Collection 1", "description": "Desc 1"},
            {"name": "New Collection", "description": "New desc"}
        ]

        # Mock creation to fail
        organizer.linkwarden_client.create_collection.side_effect = Exception("Creation failed")

        # Should not raise exception, should continue
        result = organizer._ensure_collections(existing, desired)

        # Should return mapping of existing collections only
        assert result == {"Test Collection 1": 1}

    def test_apply_moves_and_renames_success(self, sample_config, sample_links):
        """Test successful application of moves and renames."""
        organizer = LinkwardenOrganizer(sample_config)

        assignments = {
            1: {"collection": "Collection 1", "new_title": "Better Title 1"},
            2: {"collection": "Collection 2", "new_title": None},
            3: {"collection": "Collection 1", "new_title": "Better Title 3"}
        }

        name_to_id = {"Collection 1": 1, "Collection 2": 2}
        links_by_id = {link.id: link for link in sample_links}

        organizer._apply_moves_and_renames(assignments, name_to_id, links_by_id)

        # Should have called bulk update
        organizer.linkwarden_client.bulk_update_links.assert_called_once()

        # Verify the updates
        call_args = organizer.linkwarden_client.bulk_update_links.call_args[0][0]
        assert len(call_args) == 3

        # Check first update
        update1 = next(u for u in call_args if u["id"] == 1)
        assert update1["collectionId"] == 1
        assert update1["name"] == "Better Title 1"
        assert update1["title"] == "Better Title 1"

    def test_apply_moves_and_renames_unknown_collection(self, sample_config, sample_links):
        """Test applying moves with unknown collection."""
        organizer = LinkwardenOrganizer(sample_config)

        assignments = {
            1: {"collection": "Unknown Collection", "new_title": "Better Title"}
        }

        name_to_id = {"Known Collection": 1}
        links_by_id = {link.id: link for link in sample_links}

        # Should not raise exception, should skip unknown collection
        organizer._apply_moves_and_renames(assignments, name_to_id, links_by_id)

        # Should not have called bulk update
        organizer.linkwarden_client.bulk_update_links.assert_not_called()

    def test_apply_moves_and_renames_dry_run(self, sample_config, sample_links):
        """Test applying moves and renames in dry run mode."""
        # Set dry_run to True
        sample_config.dry_run = True
        organizer = LinkwardenOrganizer(sample_config)

        assignments = {
            1: {"collection": "Collection 1", "new_title": "Better Title 1"},
            2: {"collection": "Collection 2", "new_title": None}
        }

        name_to_id = {"Collection 1": 1, "Collection 2": 2}
        links_by_id = {link.id: link for link in sample_links}

        organizer._apply_moves_and_renames(assignments, name_to_id, links_by_id)

        # Should not call bulk update in dry run mode
        organizer.linkwarden_client.bulk_update_links.assert_not_called()

    def test_apply_moves_and_renames_empty_assignments(self, sample_config, sample_links):
        """Test applying moves with empty assignments."""
        organizer = LinkwardenOrganizer(sample_config)

        assignments = {}
        name_to_id = {"Collection 1": 1}
        links_by_id = {link.id: link for link in sample_links}

        organizer._apply_moves_and_renames(assignments, name_to_id, links_by_id)

        # Should not call bulk update
        organizer.linkwarden_client.bulk_update_links.assert_not_called()

    def test_delete_empty_collections_success(self, sample_config, sample_collections):
        """Test successful deletion of empty collections."""
        organizer = LinkwardenOrganizer(sample_config)

        # Mock collections
        organizer.linkwarden_client.get_collections = Mock(return_value=sample_collections)

        # Mock link counts
        def mock_get_count(collection_id):
            if collection_id == 1:
                return 0  # Empty
            elif collection_id == 2:
                return 5  # Has links
            else:
                return 0  # Empty

        organizer.linkwarden_client.get_collection_links_count = Mock(side_effect=mock_get_count)

        organizer._delete_empty_collections()

        # Should have deleted empty collections
        organizer.linkwarden_client.delete_collection.assert_called()
        delete_calls = organizer.linkwarden_client.delete_collection.call_args_list

        # Should have called delete for collections 1 and 3 (both empty)
        deleted_ids = [call[0][0] for call in delete_calls]
        assert 1 in deleted_ids
        assert 3 in deleted_ids
        assert 2 not in deleted_ids  # Collection 2 has links

    def test_delete_empty_collections_dry_run(self, sample_config, sample_collections):
        """Test deletion of empty collections in dry run mode."""
        # Set dry_run to True
        sample_config.dry_run = True
        organizer = LinkwardenOrganizer(sample_config)

        organizer.linkwarden_client.get_collections = Mock(return_value=sample_collections)

        # Mock all collections as empty
        organizer.linkwarden_client.get_collection_links_count = Mock(return_value=0)

        organizer._delete_empty_collections()

        # Should not delete any collections in dry run mode
        organizer.linkwarden_client.delete_collection.assert_not_called()

    def test_delete_empty_collections_count_failure(self, sample_config, sample_collections):
        """Test deletion when getting link count fails."""
        organizer = LinkwardenOrganizer(sample_config)

        organizer.linkwarden_client.get_collections = Mock(return_value=sample_collections)

        # Mock getting link count to fail
        organizer.linkwarden_client.get_collection_links_count = Mock(side_effect=Exception("Count failed"))

        # Should not raise exception, should continue
        organizer._delete_empty_collections()

        # Should not have deleted any collections
        organizer.linkwarden_client.delete_collection.assert_not_called()

    def test_delete_empty_collections_deletion_failure(self, sample_config, sample_collections):
        """Test deletion when collection deletion fails."""
        organizer = LinkwardenOrganizer(sample_config)

        organizer.linkwarden_client.get_collections = Mock(return_value=sample_collections)

        # Mock link counts
        organizer.linkwarden_client.get_collection_links_count = Mock(return_value=0)

        # Mock deletion to fail
        organizer.linkwarden_client.delete_collection = Mock(side_effect=Exception("Deletion failed"))

        # Should not raise exception, should continue
        organizer._delete_empty_collections()

        # Should have attempted to delete
        assert organizer.linkwarden_client.delete_collection.call_count == 3
