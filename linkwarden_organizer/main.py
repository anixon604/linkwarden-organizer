#!/usr/bin/env python3
"""
Main entry point for Linkwarden Organizer.

This module can be run directly to organize Linkwarden links.
"""

import logging
import sys
from pathlib import Path

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from linkwarden_organizer.config import Config
from linkwarden_organizer.organizer import LinkwardenOrganizer

def main() -> None:
    """Main entry point for the organizer."""
    try:
        config = Config.from_environment()
        organizer = LinkwardenOrganizer(config)
        organizer.organize_links()
    except Exception as e:
        logging.error(f"Organization failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    main()
