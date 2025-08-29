#!/usr/bin/env python3
"""Linkwarden API client for the organizer."""

import json
import logging
from typing import List, Dict, Any, Optional

import requests
import time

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

        # Configure SSL verification based on config
        if not config.verify_ssl:
            self.session.verify = False
            # Suppress SSL warnings when verification is disabled
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    def get_collections(self) -> List[LWCollection]:
        """Fetch all collections from Linkwarden."""
        response = self.session.get(f"{self.config.linkwarden_url}/api/v1/collections")
        response.raise_for_status()

        data = response.json()
        logger.debug(f"Collections API response: {data}")
        collections: List[LWCollection] = []

        # Handle the actual API response format
        if isinstance(data, dict) and "response" in data:
            collections_data = data["response"]
        elif isinstance(data, list):
            collections_data = data
        else:
            logger.warning(f"Unexpected collections response format: {type(data)}")
            collections_data = []

        for collection_data in collections_data:
            if not isinstance(collection_data, dict):
                logger.warning(f"Skipping invalid collection data: {collection_data}")
                continue

            collection = LWCollection(
                id=collection_data.get("id", 0),
                name=collection_data.get("name", ""),
                description=collection_data.get("description", ""),
                color=collection_data.get("color", "#000000"),
                is_public=collection_data.get("isPublic", False),
                parent_id=collection_data.get("parentId")
            )
            collections.append(collection)

        return collections

    def create_collection(self, name: str, parent_id: Optional[int] = None) -> LWCollection:
        """Create a new collection in Linkwarden."""
        payload: Dict[str, Any] = {"name": name}
        if parent_id is not None:
            payload["parentId"] = parent_id

        response = self.session.post(
            f"{self.config.linkwarden_url}/api/v1/collections",
            data=json.dumps(payload)
        )
        response.raise_for_status()

        created_data = response.json() or {}
        if isinstance(created_data, dict) and "response" in created_data:
            created_data = created_data["response"] or {}
        return LWCollection(
            id=created_data.get("id"),
            name=created_data.get("name", name),
            description=created_data.get("description"),
            color=created_data.get("color"),
            is_public=created_data.get("isPublic", False),
            parent_id=created_data.get("parentId")
        )

    def update_collection(self, collection: LWCollection) -> LWCollection:
        """Update an existing collection in Linkwarden."""
        payload = {
            "id": collection.id,
            "name": collection.name,
            "description": collection.description or "",
            "color": collection.color or "#000000",
            "isPublic": collection.is_public
        }
        if collection.parent_id is not None:
            payload["parentId"] = collection.parent_id

        response = self.session.put(
            f"{self.config.linkwarden_url}/api/v1/collections/{collection.id}",
            json=payload
        )
        response.raise_for_status()

        updated_data = response.json()
        if isinstance(updated_data, dict) and "response" in updated_data:
            updated_data = updated_data["response"]

        collection.name = updated_data.get("name", collection.name)
        collection.description = updated_data.get("description", collection.description)
        collection.color = updated_data.get("color", collection.color)
        collection.is_public = updated_data.get("isPublic", collection.is_public)
        collection.parent_id = updated_data.get("parentId", collection.parent_id)

        return collection

    def verify_collection_empty(self, collection_id: int) -> bool:
        """Double-check that a collection is truly empty before deletion."""
        count = self.get_collection_links_count(collection_id)
        if count == 0:
            logger.info(f"Collection {collection_id} verified as empty (0 links)")
            return True
        else:
            logger.warning(f"Collection {collection_id} has {count} links - will not delete")
            return False

    def delete_collection(self, collection_id: int) -> None:
        """Delete a collection from Linkwarden."""
        response = self.session.delete(
            f"{self.config.linkwarden_url}/api/v1/collections/{collection_id}"
        )
        if response.status_code == 403:
            return
        response.raise_for_status()

    def list_links(self) -> List[LWLink]:
        """Fetch all links from Linkwarden with pagination support."""
        try:
            links = self._fetch_links_via_search()
            if links:
                return links
        except Exception as e:
            logger.warning(f"Search API failed, falling back to deprecated links API: {e}")

        logger.info("Falling back to deprecated /api/v1/links listing.")
        return self._fetch_links_via_deprecated_api()

    def _fetch_links_via_search(self) -> List[LWLink]:
        """Fetch links using the search API with robust stop conditions."""
        links: List[LWLink] = []
        seen_ids = set()
        page = 1
        per_page = 200
        max_pages = 100  # hard safety cap

        while True:
            r = self.session.get(
                f"{self.config.linkwarden_url}/api/v1/search",
                params={"page": page, "perPage": per_page}
                # If your server requires a query to paginate, try: {"q": "*", ...}
            )
            r.raise_for_status()
            payload = r.json() or {}
            data = payload.get("data") or {}

            # Common shapes:
            # data = {"links": [...], "total": N, "totalPages": P}
            items = (
                data.get("links")
                or data.get("items")
                or payload.get("links")
                or payload.get("items")
                or []
            )
            if isinstance(items, dict):  # rare double-nesting
                items = items.get("links") or items.get("items") or []

            # Stop if the server is actually empty for this page
            if not items:
                break

            # Collect only *new* items to detect no-progress loops
            new_count = 0
            for it in items:
                if not isinstance(it, dict):
                    continue
                lid = it.get("id")
                if lid is None or lid in seen_ids:
                    continue
                seen_ids.add(lid)
                links.append(self._parse_link(it))
                new_count += 1

            # If this page contributed no new IDs, paging is broken → stop
            if new_count == 0:
                logger.debug("Search paging produced no new IDs; stopping to avoid loop.")
                break

            # Prefer server-provided totals if available
            total = (data.get("total") or data.get("totalCount")
                    or payload.get("total") or payload.get("totalCount"))
            total_pages = (data.get("totalPages") or data.get("pages")
                          or payload.get("totalPages") or payload.get("pages"))

            if total_pages:
                try:
                    if page >= int(total_pages):
                        break
                except Exception:
                    pass
            elif total:
                try:
                    from math import ceil
                    if page >= int(ceil(int(total) / per_page)):
                        break
                except Exception:
                    pass

            # Hard safety cap (if server ignores page param)
            if page >= max_pages:
                logger.warning(f"Hit search page cap ({max_pages}) — stopping to avoid infinite loop.")
                break

            page += 1

        # If paging looked broken and we got suspiciously few or zero links,
        # fall back to the deprecated endpoint once.
        if not links and page > 2:
            logger.warning("Search endpoint returned no results with many pages — falling back to /api/v1/links once.")
            return self._fetch_links_via_deprecated_api()

        return links


    def _fetch_links_via_deprecated_api(self) -> List[LWLink]:
        """Fetch links using the deprecated links API (robust parser)."""
        all_links: List[LWLink] = []
        page = 1
        per_page = 200
        seen_ids = set()

        while True:
            response = self.session.get(
                f"{self.config.linkwarden_url}/api/v1/links",
                params={"page": page, "perPage": per_page}
            )
            response.raise_for_status()
            data = response.json()

            items = []
            if isinstance(data, dict):
                if isinstance(data.get("items"), list):
                    items = data["items"]
                elif isinstance(data.get("links"), list):
                    items = data["links"]
                elif "data" in data:
                    d = data["data"]
                    if isinstance(d, list):
                        items = d
                    elif isinstance(d, dict):
                        if isinstance(d.get("links"), list):
                            items = d["links"]
                        elif isinstance(d.get("items"), list):
                            items = d["items"]
            elif isinstance(data, list):
                items = data

            if not items:
                break

            new_count = 0
            for item in items:
                if not isinstance(item, dict):
                    continue
                lid = item.get("id")
                if lid is not None and lid in seen_ids:
                    continue
                if lid is not None:
                    seen_ids.add(lid)
                all_links.append(self._parse_link(item))
                new_count += 1

            # If the server repeats the same page, stop
            if new_count == 0:
                logger.debug("Deprecated /links paging produced no new IDs; stopping.")
                break

            # Usual early-exit when short page
            if len(items) < per_page:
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
                (tag.get("name") if isinstance(tag, dict) else tag)
                for tag in (link_data.get("tags") or [])
            ]
        )

    def update_link(self, link_id: int, *, title: Optional[str] = None,
                    collection_id: Optional[int] = None) -> None:
        """Update a single link."""
        payload: Dict[str, Any] = {}
        if title is not None:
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

    def bulk_update_links(self, link_ids: List[int], *, collection_id: Optional[int] = None,
                          tags: Optional[List[Dict[str, Any]]] = None,
                          remove_previous_tags: bool = False) -> None:
        """Bulk update links with shared data (collection/tags)."""
        if not link_ids:
            return

        payload: Dict[str, Any] = {"links": [{"id": lid} for lid in link_ids]}
        new_data: Dict[str, Any] = {}
        if collection_id is not None:
            new_data["collectionId"] = collection_id
        if tags:
            new_data["tags"] = tags
        if new_data:
            payload["newData"] = new_data
        if remove_previous_tags:
            payload["removePreviousTags"] = True

        response = self.session.put(
            f"{self.config.linkwarden_url}/api/v1/links",
            json=payload
        )
        if response.status_code not in (200, 204):
            response.raise_for_status()

    def get_collection_links_count(self, collection_id: int) -> int:
        """Return total links in a collection using the search endpoint."""
        r = self.session.get(
            f"{self.config.linkwarden_url}/api/v1/search",
            params={"collectionId": collection_id, "perPage": 1, "page": 1}
        )
        if r.status_code == 200:
            payload = r.json() or {}
            return int(payload.get("total", 0))

        r2 = self.session.get(
            f"{self.config.linkwarden_url}/api/v1/links",
            params={"collectionId": collection_id}
        )
        r2.raise_for_status()
        payload2 = r2.json() or {}
        return int(payload2.get("total", 0))
