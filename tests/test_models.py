"""Tests for the data models module."""

import pytest
from linkwarden_organizer.models import LWLink, LWCollection


class TestLWLink:
    """Test the LWLink dataclass."""

    def test_lwlink_creation(self):
        """Test creating a LWLink instance."""
        link = LWLink(
            id=1,
            url="https://example.com",
            title="Test Link",
            description="A test description",
            collection_id=1,
            tags=["test", "example"]
        )

        assert link.id == 1
        assert link.url == "https://example.com"
        assert link.title == "Test Link"
        assert link.description == "A test description"
        assert link.collection_id == 1
        assert link.tags == ["test", "example"]

    def test_lwlink_with_optional_fields_none(self):
        """Test creating a LWLink with optional fields as None."""
        link = LWLink(
            id=2,
            url="https://example.com/2",
            title="Test Link 2",
            description=None,
            collection_id=None,
            tags=[]
        )

        assert link.id == 2
        assert link.url == "https://example.com/2"
        assert link.title == "Test Link 2"
        assert link.description is None
        assert link.collection_id is None
        assert link.tags == []

    def test_lwlink_collection_id_property(self):
        """Test the collectionId backward compatibility property."""
        link = LWLink(
            id=3,
            url="https://example.com/3",
            title="Test Link 3",
            description="Test",
            collection_id=5,
            tags=["test"]
        )

        assert link.collectionId == 5
        assert link.collectionId == link.collection_id

    def test_lwlink_collection_id_property_none(self):
        """Test the collectionId property when collection_id is None."""
        link = LWLink(
            id=4,
            url="https://example.com/4",
            title="Test Link 4",
            description="Test",
            collection_id=None,
            tags=["test"]
        )

        assert link.collectionId is None


class TestLWCollection:
    """Test the LWCollection dataclass."""

    def test_lwcollection_creation(self):
        """Test creating a LWCollection instance."""
        collection = LWCollection(
            id=1,
            name="Test Collection",
            parent_id=None
        )

        assert collection.id == 1
        assert collection.name == "Test Collection"
        assert collection.parent_id is None

    def test_lwcollection_with_parent(self):
        """Test creating a LWCollection with a parent."""
        collection = LWCollection(
            id=2,
            name="Child Collection",
            parent_id=1
        )

        assert collection.id == 2
        assert collection.name == "Child Collection"
        assert collection.parent_id == 1

    def test_lwcollection_parent_id_property(self):
        """Test the parentId backward compatibility property."""
        collection = LWCollection(
            id=3,
            name="Test Collection 3",
            parent_id=10
        )

        assert collection.parentId == 10
        assert collection.parentId == collection.parent_id

    def test_lwcollection_parent_id_property_none(self):
        """Test the parentId property when parent_id is None."""
        collection = LWCollection(
            id=4,
            name="Root Collection",
            parent_id=None
        )

        assert collection.parentId is None


class TestModelsIntegration:
    """Test integration between models."""

    def test_link_collection_relationship(self):
        """Test the relationship between links and collections."""
        collection = LWCollection(id=1, name="Test Collection", parent_id=None)
        link = LWLink(
            id=1,
            url="https://example.com",
            title="Test Link",
            description="Test",
            collection_id=collection.id,
            tags=["test"]
        )

        assert link.collection_id == collection.id
        assert link.collectionId == collection.id

    def test_collection_hierarchy(self):
        """Test collection hierarchy with parent-child relationships."""
        parent = LWCollection(id=1, name="Parent Collection", parent_id=None)
        child = LWCollection(id=2, name="Child Collection", parent_id=parent.id)

        assert child.parent_id == parent.id
        assert child.parentId == parent.id
        assert parent.parent_id is None
        assert parent.parentId is None
