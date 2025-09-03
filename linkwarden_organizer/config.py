#!/usr/bin/env python3
"""Configuration management for Linkwarden Organizer."""

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

@dataclass
class Config:
    """Configuration settings for the Linkwarden Organizer."""

    # OpenAI Configuration
    openai_api_key: str
    openai_model: str

    # Linkwarden Configuration
    linkwarden_url: str
    linkwarden_token: str

    # Execution Options
    dry_run: bool
    batch_size: int

    # SSL Configuration
    verify_ssl: bool = True

    @classmethod
    def from_environment(cls) -> 'Config':
        """Create configuration from environment variables."""
        load_dotenv()

        openai_api_key = os.environ.get("OPENAI_API_KEY", "")
        openai_model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        linkwarden_url = os.environ.get("LINKWARDEN_URL", "").rstrip("/")
        linkwarden_token = os.environ.get("LINKWARDEN_TOKEN", "")
        dry_run = os.environ.get("DRY_RUN", "true").lower() in ("1", "true", "yes", "y")
        batch_size = int(os.environ.get("BATCH_SIZE", "120"))
        verify_ssl = os.environ.get("VERIFY_SSL", "true").lower() in ("1", "true", "yes", "y")

        # Validate required configuration
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        if not linkwarden_url:
            raise ValueError("LINKWARDEN_URL environment variable is required")
        if not linkwarden_token:
            raise ValueError("LINKWARDEN_TOKEN environment variable is required")

        return cls(
            openai_api_key=openai_api_key,
            openai_model=openai_model,
            linkwarden_url=linkwarden_url,
            linkwarden_token=linkwarden_token,
            dry_run=dry_run,
            batch_size=batch_size,
            verify_ssl=verify_ssl
        )
