#!/usr/bin/env python3
"""
Linkwarden Organizer - AI-powered link organization tool.

This module provides the main orchestration logic for organizing Linkwarden links
using OpenAI to create intelligent collections and reorganize bookmarks.
"""

import json
import logging
import time
from dataclasses import dataclass
from typing import List, Dict, Any, Tuple, Optional

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

# Use absolute imports to avoid circular import issues
from linkwarden_organizer.config import Config
from linkwarden_organizer.linkwarden_client import LinkwardenClient
from linkwarden_organizer.openai_client import OpenAIClient
from linkwarden_organizer.models import LWLink, LWCollection

logger = logging.getLogger(__name__)

# -----------------------------
# Constants
# -----------------------------

SYSTEM_MSG = """You are an expert information architect.
Given a set of bookmarks (id, url, title, optional description, tags), design a small, clear taxonomy of COLLECTIONS (folder-like).
Rules:
- Prefer 8–20 collections max with precise, self-describing names (e.g., "DevOps", "AI Research", "Finance & Taxes", "Personal Admin", "Photography", "Proxmox Homelab").
- Assign each link to exactly ONE collection.
- If a link title is vague or non-descriptive, propose a clearer short title (≤ 80 chars).
- Avoid user-specific personal data in names; keep them generic but useful.
- Return STRICT JSON matching the schema.

JSON Schema:
{
  "collections": [
    {"name": "string", "description": "string (optional)"}
  ],
  "assignments": [
    {"id": 123, "collection": "string (must match a name above)", "new_title": "string or null"}
  ]
}
"""

USER_MSG_TEMPLATE = """Here are up to {n} bookmarks:

{items}

Respond ONLY with valid JSON per the schema, no extra commentary.
"""

# -----------------------------
# Utility Functions
# -----------------------------

def chunk(lst: List[Any], n: int):
    """Split a list into chunks of size n."""
    for i in range(0, len(lst), n):
        yield lst[i:i+n]

def link_to_prompt_row(link: LWLink) -> str:
    """Convert a link to a formatted string for the OpenAI prompt."""
    desc = (link.description or "").strip()
    tags = ", ".join(link.tags) if link.tags else ""
    result = f'- id:{link.id} | title:"{link.title}" | url:{link.url} | tags:[{tags}]'
    if desc:
        result += f' | desc:"{desc[:160]}"'
    return result

# -----------------------------
# Main Organizer Class
# -----------------------------

class LinkwardenOrganizer:
    """
    Main orchestrator for organizing Linkwarden links using AI.

    This class coordinates the entire process of:
    1. Fetching existing collections and links
    2. Using OpenAI to design an optimal taxonomy
    3. Creating new collections as needed
    4. Moving links to appropriate collections
    5. Renaming links for clarity
    6. Cleaning up empty collections
    """

    def __init__(self, config: Config):
        """Initialize the organizer with configuration."""
        self.config = config
        self.linkwarden_client = LinkwardenClient(config)
        self.openai_client = OpenAIClient(config)

    def organize_links(self) -> None:
        """Execute the complete link organization process."""
        logger.info("Starting Linkwarden organization process...")

        # Step 1: Fetch existing data
        logger.info("Fetching collections and links...")
        collections = self.linkwarden_client.get_collections()
        links_list = self.linkwarden_client.list_links()
        links_by_id = {link.id: link for link in links_list}
        logger.info(f"Loaded {len(collections)} collections, {len(links_list)} links.")

        # Step 2: Generate organization plan with AI
        logger.info("Computing target taxonomy with OpenAI...")
        desired_collections, assignments = self._build_plan_with_llm(links_list)
        logger.info(f"Proposed {len(desired_collections)} collections; assignments for {len(assignments)} links.")

        # Step 3: Ensure required collections exist
        logger.info("Ensuring desired collections exist...")
        name_to_id = self._ensure_collections(collections, desired_collections)

        # Step 4: Apply the reorganization plan
        logger.info("Applying moves & renames...")
        self._apply_moves_and_renames(assignments, name_to_id, links_by_id)

        # Step 5: Clean up empty collections
        logger.info("Cleaning up empty collections...")
        self._delete_empty_collections()

        logger.info(f"Organization complete. (DRY_RUN={self.config.dry_run})")

    def _build_plan_with_llm(self, links: List[LWLink]) -> Tuple[List[Dict[str, Any]], Dict[int, Dict[str, Any]]]:
        """
        Use OpenAI to generate an organization plan for the links.

        Returns:
            - collections_plan: list of {"name": str, "description": str?}
            - assignments_by_id: { link_id: {"collection": str, "new_title": str or null} }
        """
        collections_agg: Dict[str, Dict[str, Any]] = {}
        assignments: Dict[int, Dict[str, Any]] = {}

        # Process links in batches to avoid token limits
        for batch in chunk(links, self.config.batch_size):
            items = "\n".join(link_to_prompt_row(link) for link in batch)
            user_msg = USER_MSG_TEMPLATE.format(n=len(batch), items=items)

            try:
                plan = self.openai_client.generate_organization_plan(SYSTEM_MSG, user_msg)

                # Aggregate collections from all batches
                for collection in plan.get("collections", []):
                    name = collection["name"].strip()
                    if name not in collections_agg:
                        collections_agg[name] = {
                            "name": name,
                            "description": collection.get("description")
                        }

                # Aggregate assignments from all batches
                for assignment in plan.get("assignments", []):
                    assignments[int(assignment["id"])] = {
                        "collection": assignment["collection"].strip(),
                        "new_title": assignment.get("new_title")
                    }

            except Exception as e:
                logger.error(f"Failed to process batch with OpenAI: {e}")
                continue

        return list(collections_agg.values()), assignments

    def _ensure_collections(self, existing: List[LWCollection], desired: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Ensure all desired collections exist, creating new ones as needed.

        Returns:
            Mapping of collection_name -> collection_id
        """
        name_to_id = {collection.name: collection.id for collection in existing}

        for want in desired:
            name = want["name"]
            if name in name_to_id:
                continue

            if self.config.dry_run:
                logger.info(f"[DRY-RUN] Would create collection: {name}")
                continue

            try:
                # Create a new collection object
                new_collection = LWCollection(
                    id=0,  # Will be set by the API
                    name=name,
                    description=want.get("description", ""),
                    color="#000000",
                    is_public=False,
                    parent_id=None
                )
                created = self.linkwarden_client.create_collection(new_collection)
                logger.info(f"Created collection '{created.name}' (id={created.id})")
                name_to_id[created.name] = created.id
            except Exception as e:
                logger.error(f"Failed to create collection '{name}': {e}")

        return name_to_id

    def _apply_moves_and_renames(self, assignments: Dict[int, Dict[str, Any]],
                                name_to_id: Dict[str, int], links: Dict[int, LWLink]) -> None:
        """Apply the reorganization plan by moving links and updating titles."""
        updates = []

        for link_id, assignment in assignments.items():
            if assignment["collection"] not in name_to_id:
                logger.warning(f"Assignment references unknown collection '{assignment['collection']}' for link {link_id}; skipping.")
                continue

            update = {
                "id": link_id,
                "collectionId": name_to_id[assignment["collection"]]
            }

            if assignment.get("new_title"):
                update["name"] = assignment["new_title"]
                update["title"] = assignment["new_title"]

            updates.append(update)

        if not updates:
            logger.info("No updates to apply.")
            return

        if self.config.dry_run:
            preview = [
                {
                    "id": update["id"],
                    "collectionId": update["collectionId"],
                    "title": update.get("title") or update.get("name")
                }
                for update in updates[:10]
            ]
            logger.info(f"[DRY-RUN] Would update {len(updates)} links. Preview (first 10): {json.dumps(preview, indent=2)}")
            return

        # Apply updates in chunks to avoid overwhelming the API
        for part in chunk(updates, 200):
            try:
                self.linkwarden_client.bulk_update_links(part)
                logger.info(f"Updated {len(part)} links.")
                time.sleep(0.2)  # Rate limiting
            except Exception as e:
                logger.error(f"Failed to update batch: {e}")

    def _delete_empty_collections(self) -> None:
        """Remove collections that have no links."""
        collections = self.linkwarden_client.get_collections()

        for collection in collections:
            try:
                count = self.linkwarden_client.get_collection_links_count(collection.id)
                if count == 0:
                    if self.config.dry_run:
                        logger.info(f"[DRY-RUN] Would delete empty collection '{collection.name}' (id={collection.id})")
                    else:
                        try:
                            success = self.linkwarden_client.delete_collection(collection.id)
                            if success:
                                logger.info(f"Deleted empty collection '{collection.name}' (id={collection.id})")
                            else:
                                logger.warning(f"Failed to delete collection {collection.id} ('{collection.name}')")
                        except Exception as e:
                            logger.warning(f"Could not delete collection {collection.id} ('{collection.name}'): {e}")
            except Exception as e:
                logger.warning(f"Could not check link count for collection {collection.id}: {e}")

# -----------------------------
# Main Function
# -----------------------------

# This main function is duplicated and should not be used.
# The correct entry point is in linkwarden_organizer/main.py
# which properly handles dry-run logic and command line arguments.
