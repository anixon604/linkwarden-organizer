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
        collections = []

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

    def create_collection(self, collection: LWCollection) -> LWCollection:
        """Create a new collection in Linkwarden."""
        # According to Linkwarden API docs: POST /api/v1/collections
        payload = {
            "name": collection.name,
            "description": collection.description or "",
            "color": collection.color or "#000000",
            "isPublic": collection.is_public
        }

        # Only include parentId if it's a valid integer (not None)
        if collection.parent_id is not None:
            payload["parentId"] = collection.parent_id

        response = self.session.post(
            f"{self.config.linkwarden_url}/api/v1/collections",
            json=payload
        )
        response.raise_for_status()

        # Update the collection with the response data
        created_data = response.json()
        if isinstance(created_data, dict) and "response" in created_data:
            created_data = created_data["response"]

        collection.id = created_data.get("id", collection.id)
        collection.name = created_data.get("name", collection.name)
        collection.description = created_data.get("description", collection.description)
        collection.color = created_data.get("color", collection.color)
        collection.is_public = created_data.get("isPublic", collection.is_public)
        collection.parent_id = created_data.get("parentId", collection.parent_id)

        return collection

    def update_collection(self, collection: LWCollection) -> LWCollection:
        """Update an existing collection in Linkwarden."""
        # According to Linkwarden API docs: PUT /api/v1/collections/:id
        payload = {
            "id": collection.id,
            "name": collection.name,
            "description": collection.description or "",
            "color": collection.color or "#000000",
            "isPublic": collection.is_public
        }

        # Only include parentId if it's a valid integer (not None)
        if collection.parent_id is not None:
            payload["parentId"] = collection.parent_id

        response = self.session.put(
            f"{self.config.linkwarden_url}/api/v1/collections/{collection.id}",
            json=payload
        )
        response.raise_for_status()

        # Update the collection with the response data
        updated_data = response.json()
        if isinstance(updated_data, dict) and "response" in updated_data:
            updated_data = updated_data["response"]

        collection.name = updated_data.get("name", collection.name)
        collection.description = updated_data.get("description", collection.description)
        collection.color = updated_data.get("color", collection.color)
        collection.is_public = updated_data.get("isPublic", collection.is_public)
        collection.parent_id = updated_data.get("parentId", collection.parent_id)

        return collection

    def delete_collection(self, collection_id: int) -> bool:
        """Delete a collection from Linkwarden."""
        # According to Linkwarden API docs: DELETE /api/v1/collections/:id
        response = self.session.delete(
            f"{self.config.linkwarden_url}/api/v1/collections/{collection_id}"
        )
        response.raise_for_status()
        return True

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

        try:
            while True:
                response = self.session.get(
                    f"{self.config.linkwarden_url}/api/v1/search",
                    params={"page": page, "perPage": 200}
                )

                if response.status_code != 200:
                    logger.warning(f"Search API returned status {response.status_code}")
                    break

                payload = response.json() or {}
                logger.debug(f"Search API response for page {page}: {payload}")

                # Handle nested data structure
                if isinstance(payload, dict) and "data" in payload:
                    data = payload["data"]
                    if isinstance(data, dict) and "links" in data:
                        items = data["links"]
                    else:
                        items = data
                else:
                    items = payload.get("items") or payload.get("data") or payload.get("results") or payload

                if not items:
                    logger.debug(f"No items found in search API response for page {page}")
                    break

                for item in items:
                    if not isinstance(item, dict):
                        logger.warning(f"Skipping invalid item in search API: {item}")
                        continue
                    links.append(self._parse_link(item))

                # Check pagination
                total_pages = payload.get("totalPages") or payload.get("pages")
                if total_pages and page >= int(total_pages):
                    break

                if len(items) < 200:
                    break

                page += 1

        except Exception as e:
            logger.error(f"Error in search API: {e}")
            logger.debug(f"Search API response that caused error: {response.text if 'response' in locals() else 'No response'}")
            raise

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

            # Handle different response formats
            if isinstance(data, dict):
                if "items" in data:
                    items = data["items"]
                elif "data" in data and isinstance(data["data"], list):
                    items = data["data"]
                elif "links" in data and isinstance(data["links"], list):
                    items = data["links"]
                else:
                    items = []
            elif isinstance(data, list):
                items = data
            else:
                items = []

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
        # According to Linkwarden API docs: PUT /api/v1/links
        # The API expects this specific format:
        # {
        #   "links": [{"id": 123, ...}],
        #   "removePreviousTags": true,
        #   "newData": {"collectionId": 456, ...}
        # }

        try:
            # Extract the common update data from the first update
            if not updates:
                return

            first_update = updates[0]
            collection_id = first_update.get("collectionId")

            # Build the correct payload format
            payload = {
                "links": [{"id": update["id"]} for update in updates],  # Only need IDs for the links array
                "removePreviousTags": True,  # Remove existing tags when updating
                "newData": {
                    "collectionId": collection_id
                }
            }

            # Add other fields if they exist in the updates
            if any("name" in update for update in updates):
                payload["newData"]["name"] = first_update.get("name") or first_update.get("title")

            logger.debug(f"Bulk update payload: {payload}")

            response = self.session.put(
                f"{self.config.linkwarden_url}/api/v1/links",
                json=payload
            )

            if response.status_code in (200, 204):
                logger.info(f"Successfully bulk updated {len(updates)} links")
                return  # Success!
            else:
                logger.warning(f"Bulk update returned status {response.status_code}: {response.text}")

        except Exception as e:
            logger.warning(f"Bulk update failed: {e}")

        # If bulk update fails, fall back to individual updates
        logger.warning("Bulk update failed, falling back to individual updates")
        logger.info(f"Updating {len(updates)} links individually")
        success_count = 0

        for update in updates:
            try:
                link_id = update.get("id")
                if not link_id:
                    continue

                # Extract update fields
                title = update.get("name") or update.get("title")
                collection_id = update.get("collectionId")

                # Update individual link
                self.update_link(
                    link_id=link_id,
                    title=title,
                    collection_id=collection_id
                )

                success_count += 1

                # Small delay to avoid overwhelming the API
                time.sleep(0.1)

            except Exception as e:
                logger.warning(f"Failed to update link {update.get('id')}: {e}")
                continue

        logger.info(f"Individual updates completed: {success_count}/{len(updates)} successful")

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

