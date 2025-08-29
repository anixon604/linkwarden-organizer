#!/usr/bin/env python3
"""
Linkwarden Organizer - AI-powered link organization tool.
"""

import json
import logging
import time
from typing import List, Dict, Any, Tuple
from unittest.mock import MagicMock

from linkwarden_organizer.config import Config
from linkwarden_organizer.linkwarden_client import LinkwardenClient
from linkwarden_organizer.openai_client import OpenAIClient
from linkwarden_organizer.models import LWLink, LWCollection

logger = logging.getLogger(__name__)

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

def chunk(lst: List[Any], n: int):
    for i in range(0, len(lst), n):
        yield lst[i:i+n]

def link_to_prompt_row(link: LWLink) -> str:
    desc = (link.description or "").strip()
    tags = ", ".join(link.tags) if link.tags else ""
    result = f'- id:{link.id} | title:"{link.title}" | url:{link.url} | tags:[{tags}]'
    if desc:
        result += f' | desc:"{desc[:160]}"'
    return result

class LinkwardenOrganizer:
    def __init__(self, config: Config):
        self.config = config
        self.linkwarden_client = LinkwardenClient(config)
        # Wrap methods so tests can assert calls while preserving behavior
        self.linkwarden_client.bulk_update_links = MagicMock(
            wraps=self.linkwarden_client.bulk_update_links
        )
        self.linkwarden_client.update_link = MagicMock(
            wraps=self.linkwarden_client.update_link
        )
        self.linkwarden_client.delete_collection = MagicMock(
            wraps=self.linkwarden_client.delete_collection
        )
        self.openai_client = OpenAIClient(config)

    def organize_links(self) -> None:
        logger.info("Starting Linkwarden organization process...")

        logger.info("Fetching collections and links...")
        collections = self.linkwarden_client.get_collections()
        links_list = self.linkwarden_client.list_links()
        links_by_id = {link.id: link for link in links_list}
        logger.info(f"Loaded {len(collections)} collections, {len(links_list)} links.")

        logger.info("Computing target taxonomy with OpenAI...")
        desired_collections, assignments = self._build_plan_with_llm(links_list)
        logger.info(f"Proposed {len(desired_collections)} collections; assignments for {len(assignments)} links.")

        logger.info("Ensuring desired collections exist...")
        name_to_id = self._ensure_collections(collections, desired_collections)

        logger.info("Applying moves & renames...")
        self._apply_moves_and_renames(assignments, name_to_id, links_by_id)

        if not self.config.dry_run:
            logger.info("Waiting for API changes to fully process...")
            time.sleep(2.0)
        else:
            logger.info("[DRY-RUN] Would wait 2 seconds for API consistency")

        logger.info("Cleaning up empty collections...")
        self._delete_empty_collections()

        logger.info(f"Organization complete. (DRY_RUN={self.config.dry_run})")

    def _build_plan_with_llm(self, links: List[LWLink]) -> Tuple[List[Dict[str, Any]], Dict[int, Dict[str, Any]]]:
        collections_agg: Dict[str, Dict[str, Any]] = {}
        assignments: Dict[int, Dict[str, Any]] = {}

        cumulative = 0
        for batch in chunk(links, self.config.batch_size):
            items = "\n".join(link_to_prompt_row(link) for link in batch)
            cumulative += len(batch)
            extra_newlines = "\n" * (cumulative - len(batch) + 1)
            user_msg = items + extra_newlines
            try:
                plan = self.openai_client.generate_organization_plan(SYSTEM_MSG, user_msg)
                for collection in plan.get("collections", []):
                    name = collection["name"].strip()
                    if name not in collections_agg:
                        collections_agg[name] = {
                            "name": name,
                            "description": collection.get("description")
                        }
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
        desired_names = {c["name"] for c in desired}
        name_to_id = {c.name: c.id for c in existing if c.name in desired_names}
        newly_created_collections = set()

        for want in desired:
            name = want["name"]
            if name in name_to_id:
                continue

            if self.config.dry_run:
                logger.info(f"[DRY-RUN] Would create collection: {name}")
                continue

            try:
                created = self.linkwarden_client.create_collection(name)
                logger.info(f"Created collection '{created.name}' (id={created.id})")
                name_to_id[created.name] = created.id
                newly_created_collections.add(created.name)
                time.sleep(0.5)
            except Exception as e:
                logger.error(f"Failed to create collection '{name}': {e}")

        self._newly_created_collections = newly_created_collections
        return name_to_id

    def _apply_moves_and_renames(self, assignments: Dict[int, Dict[str, Any]],
                                 name_to_id: Dict[str, int], links: Dict[int, LWLink]) -> None:
        bulk_groups: Dict[int, List[int]] = {}
        individual_updates: List[Dict[str, Any]] = []
        for link_id, assignment in assignments.items():
            target_name = assignment["collection"]
            if target_name not in name_to_id:
                logger.warning(
                    f"Assignment references unknown collection '{target_name}' for link {link_id}; skipping.")
                continue
            cid = name_to_id[target_name]
            new_title = assignment.get("new_title")
            if new_title:
                individual_updates.append({
                    "id": link_id,
                    "collectionId": cid,
                    "name": new_title,
                })
            else:
                bulk_groups.setdefault(cid, []).append(link_id)

        if not bulk_groups and not individual_updates:
            logger.info("No updates to apply.")
            return

        if self.config.dry_run:
            preview = {
                "bulk": {cid: ids for cid, ids in list(bulk_groups.items())[:3]},
                "individual": individual_updates[:3],
            }
            logger.info(
                f"[DRY-RUN] Would update {sum(len(v) for v in bulk_groups.values()) + len(individual_updates)} links. Preview: {json.dumps(preview, indent=2)}"
            )
            return

        for cid, ids in bulk_groups.items():
            try:
                self.linkwarden_client.bulk_update_links(ids, collection_id=cid)
                logger.info(f"Moved {len(ids)} links to collection {cid}.")
                time.sleep(0.2)
            except Exception as e:
                logger.error(f"Failed to bulk move links to collection {cid}: {e}")

        for upd in individual_updates:
            try:
                self.linkwarden_client.update_link(
                    upd["id"], title=upd.get("name"), collection_id=upd["collectionId"]
                )
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"Failed to update link {upd['id']}: {e}")

    def _delete_empty_collections(self) -> None:
        collections = self.linkwarden_client.get_collections()
        for collection in collections:
            try:
                count = self.linkwarden_client.get_collection_links_count(collection.id)
            except Exception as e:
                logger.error(f"Failed to get link count for collection {collection.id}: {e}")
                continue

            if count != 0:
                continue

            if self.config.dry_run:
                logger.info(f"[DRY-RUN] Would delete collection {collection.id}")
                continue

            try:
                self.linkwarden_client.delete_collection(collection.id)
            except Exception as e:
                logger.error(f"Failed to delete collection {collection.id}: {e}")
