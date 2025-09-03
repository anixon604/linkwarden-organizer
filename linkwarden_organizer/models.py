#!/usr/bin/env python3
"""Data models for Linkwarden Organizer."""

from dataclasses import dataclass
from typing import List, Optional

@dataclass
class LWLink:
    """Represents a Linkwarden bookmark/link."""
    id: int
    url: str
    title: str
    description: Optional[str]
    collection_id: Optional[int]
    tags: List[str]

    @property
    def collectionId(self) -> Optional[int]:
        """Backward compatibility property."""
        return self.collection_id

@dataclass
class LWCollection:
    """Represents a Linkwarden collection/folder."""
    id: int
    name: str
    description: Optional[str] = ""
    color: str = "#000000"
    is_public: bool = False
    parent_id: Optional[int] = None

    @property
    def parentId(self) -> Optional[int]:
        """Backward compatibility property."""
        return self.parent_id
