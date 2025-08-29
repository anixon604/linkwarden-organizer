#!/usr/bin/env python3
"""
Main entry point for Linkwarden Organizer.

This module can be run directly to organize Linkwarden links.
"""

import argparse
import logging
import sys
from pathlib import Path

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from linkwarden_organizer.config import Config
from linkwarden_organizer.organizer import LinkwardenOrganizer

def main(argv: list[str] | None = None) -> None:
    """Main entry point for the organizer."""
    parser = argparse.ArgumentParser(description="Organize Linkwarden links using OpenAI")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    parser.add_argument("--dry-run", action="store_true", help="Run without making changes")
    parser.add_argument("--no-dry-run", action="store_true", help="Actually apply changes (be careful!)")
    parser.add_argument("--batch-size", type=int, help="Number of links to process per batch")
    parser.add_argument("--force", action="store_true", help="Force execution without additional safety prompts")

    args = parser.parse_args(argv or [])

    # Set logging level based on verbose flag
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s: %(message)s")
    else:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        config = Config.from_environment()

        # Override config with command line arguments
        if args.no_dry_run:
            config.dry_run = False
            logging.warning("DRY_RUN DISABLED - Changes will be applied to your Linkwarden instance!")

            # SAFETY CHECK: Require explicit confirmation unless --force is used
            if not args.force:
                print("\n" + "="*80)
                print("⚠️  WARNING: DRY_RUN is DISABLED! ⚠️")
                print("="*80)
                print("This will make actual changes to your Linkwarden instance.")
                print("Make sure you have:")
                print("1. Backed up your data")
                print("2. Tested with --dry-run first")
                print("3. Verified your configuration")
                print("\nType 'YES' to continue or anything else to abort:")

                confirmation = input("> ").strip().upper()
                if confirmation != "YES":
                    print("Aborted. No changes were made.")
                    sys.exit(0)

                print("Proceeding with changes...")
                print("="*80 + "\n")
        elif args.dry_run:
            config.dry_run = True
            logging.info("DRY_RUN enabled - No changes will be applied")

        if args.batch_size is not None:
            config.batch_size = args.batch_size

        organizer = LinkwardenOrganizer(config)
        organizer.organize_links()
    except Exception as e:
        logging.error(f"Organization failed: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main(sys.argv[1:])
