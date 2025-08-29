#!/usr/bin/env python3
"""Linkwarden API client for the organizer."""

import json
import logging
from typing import List, Dict, Any, Optional

import requests

from linkwarden_organizer.config import Config
from linkwarden_organizer.models import LWLink, LWCollection

logger = logging.getLogger(__name__)

class LinkwardenClient:
    """Client for interacting with the Linkwarden API."""

    def __init__(self, config: Config):
        """Initialize the client with configuration."""
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {config.linkwarden_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        })

    def get_collections(self) -> List[LWCollection]:
        """Fetch all collections from Linkwarden."""
        response = self.session.get(f"{self.config.linkwarden_url}/api/v1/collections")
        response.raise_for_status()

        data = response.json()
        collections = []

        for collection_data in data or []:
            collection = LWCollection(
                id=collection_data.get("id"),
                name=collection_data.get("name"),
                parent_id=collection_data.get("parentId")
            )
            collections.append(collection)

        return collections

    def create_collection(self, name: str, parent_id: Optional[int] = None) -> LWCollection:
        """Create a new collection in Linkwarden."""
        payload = {"name": name}
        if parent_id is not None:
            payload["parentId"] = parent_id

        response = self.session.post(
            f"{self.config.linkwarden_url}/api/v1/collections",
            data=json.dumps(payload)
        )
        response.raise_for_status()

        collection_data = response.json()
        return LWCollection(
            id=collection_data["id"],
            name=collection_data["name"],
            parent_id=collection_data.get("parentId")
        )

    def delete_collection(self, collection_id: int) -> None:
        """Delete a collection from Linkwarden."""
        response = self.session.delete(f"{self.config.linkwarden_url}/api/v1/collections/{collection_id}")

        # 403 can occur for shared collections; ignore those gracefully
        if response.status_code not in (200, 204, 403):
            response.raise_for_status()

    def list_links(self) -> List[LWLink]:
        """Fetch all links from Linkwarden with pagination support."""
        # Try search API first (preferred method)
        try:
            links = self._fetch_links_via_search()
            if links:
                return links
        except Exception as e:
            logger.warning(f"Search API failed, falling back to deprecated links API: {e}")

        # Fallback to deprecated links API
        logger.info("Falling back to deprecated /api/v1/links listing.")
        return self._fetch_links_via_deprecated_api()

    def _fetch_links_via_search(self) -> List[LWLink]:
        """Fetch links using the search API."""
        links = []
        page = 1

        while True:
            response = self.session.get(
                f"{self.config.linkwarden_url}/api/v1/search",
                params={"page": page, "perPage": 200}
            )

            if response.status_code != 200:
                break

            payload = response.json() or {}
            items = payload.get("items") or payload.get("data") or payload.get("results") or payload

            if not items:
                break

            for item in items:
                links.append(self._parse_link(item))

            # Check pagination
            total_pages = payload.get("totalPages") or payload.get("pages")
            if total_pages and page >= int(total_pages):
                break

            if len(items) < 200:
                break

            page += 1

        return links

    def _fetch_links_via_deprecated_api(self) -> List[LWLink]:
        """Fetch links using the deprecated links API."""
        all_links = []
        page = 1

        while True:
            response = self.session.get(
                f"{self.config.linkwarden_url}/api/v1/links",
                params={"page": page, "perPage": 200}
            )

            if response.status_code != 200:
                response.raise_for_status()

            data = response.json()

            if isinstance(data, dict) and "items" in data:
                items = data["items"]
            else:
                items = data

            if not items:
                break

            for item in items:
                all_links.append(self._parse_link(item))

            if len(items) < 200:
                break

            page += 1

        return all_links

    def _parse_link(self, link_data: Dict[str, Any]) -> LWLink:
        """Parse link data from API response."""
        return LWLink(
            id=link_data.get("id"),
            url=link_data.get("url") or "",
            title=link_data.get("name") or link_data.get("title") or "",
            description=link_data.get("description"),
            collection_id=link_data.get("collectionId"),
            tags=[
                tag.get("name") if isinstance(tag, dict) else tag
                for tag in (link_data.get("tags") or [])
            ]
        )

    def update_link(self, link_id: int, *, title: Optional[str] = None,
                   collection_id: Optional[int] = None) -> None:
        """Update a single link."""
        payload: Dict[str, Any] = {}

        if title is not None:
            # Field commonly called 'name' in Linkwarden UI; API accepts both
            payload["name"] = title
            payload["title"] = title

        if collection_id is not None:
            payload["collectionId"] = collection_id

        response = self.session.put(
            f"{self.config.linkwarden_url}/api/v1/links/{link_id}",
            data=json.dumps(payload)
        )

        if response.status_code not in (200, 204):
            response.raise_for_status()

    def bulk_update_links(self, updates: List[Dict[str, Any]]) -> None:
        """Bulk update multiple links."""
        response = self.session.put(
            f"{self.config.linkwarden_url}/api/v1/links",
            data=json.dumps(updates)
        )

        if response.status_code not in (200, 204):
            response.raise_for_status()

    def get_collection_links_count(self, collection_id: int) -> int:
        """Get the number of links in a collection."""
        try:
            # Try search API first
            response = self.session.get(
                f"{self.config.linkwarden_url}/api/v1/search",
                params={"collectionId": collection_id, "perPage": 1, "page": 1}
            )

            if response.status_code == 200:
                payload = response.json() or {}
                return int(payload.get("total") or payload.get("totalCount") or 0)
        except Exception:
            pass

        # Fallback to deprecated API
        try:
            response = self.session.get(
                f"{self.config.linkwarden_url}/api/v1/links",
                params={"collectionId": collection_id, "perPage": 1, "page": 1}
            )

            if response.status_code != 200:
                return 0

            data = response.json()

            if isinstance(data, dict) and "total" in data:
                return int(data["total"])

            return len(data) if isinstance(data, list) else 0

        except Exception:
            return 0

