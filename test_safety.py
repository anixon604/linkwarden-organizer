#!/usr/bin/env python3
"""
Test script to verify Linkwarden Organizer safety fixes.

This script tests the key safety mechanisms without making any changes.
"""

import os
import sys
import logging
from pathlib import Path

# Add the project root to the path
sys.path.insert(0, str(Path(__file__).parent))

from linkwarden_organizer.config import Config
from linkwarden_organizer.linkwarden_client import LinkwardenClient

def test_safety_checks():
    """Test the safety mechanisms in the Linkwarden client."""
    print("🔒 Testing Linkwarden Organizer Safety Mechanisms")
    print("=" * 60)

    try:
        # Load configuration
        config = Config.from_environment()
        print(f"✅ Configuration loaded successfully")
        print(f"   - Linkwarden URL: {config.linkwarden_url}")
        print(f"   - DRY_RUN: {config.dry_run}")
        print(f"   - Batch Size: {config.batch_size}")

        # Test client connection
        client = LinkwardenClient(config)
        print(f"✅ Linkwarden client initialized")

        # Test collections retrieval
        print("\n📁 Testing collections retrieval...")
        collections = client.get_collections()
        print(f"   - Found {len(collections)} collections")

        if collections:
            # Test link count for first collection
            first_collection = collections[0]
            print(f"\n🔍 Testing link count for collection: '{first_collection.name}' (ID: {first_collection.id})")

            count = client.get_collection_links_count(first_collection.id)
            print(f"   - Link count: {count}")

            if count == 999:
                print("   ⚠️  Safety mechanism triggered - assuming collection has links")
            elif count == 0:
                print("   ℹ️  Collection appears to be empty")
            else:
                print(f"   ✅ Collection has {count} links")

        # Test links retrieval
        print("\n🔗 Testing links retrieval...")
        links = client.list_links()
        print(f"   - Found {len(links)} links")

        if links:
            # Show first few links
            print(f"\n📋 Sample links:")
            for i, link in enumerate(links[:3]):
                collection_name = "None"
                if link.collection_id:
                    for coll in collections:
                        if coll.id == link.collection_id:
                            collection_name = coll.name
                            break

                print(f"   {i+1}. {link.title[:50]}...")
                print(f"      Collection: {collection_name}")
                print(f"      URL: {link.url[:60]}...")

        print(f"\n✅ All safety tests completed successfully!")
        print(f"\n💡 Next steps:")
        print(f"   1. Run with --dry-run to see what would happen:")
        print(f"      python -m linkwarden_organizer.main --dry-run --verbose")
        print(f"   2. If dry-run looks good, run with --no-dry-run:")
        print(f"      python -m linkwarden_organizer.main --no-dry-run --verbose")

    except Exception as e:
        print(f"\n❌ Safety test failed: {e}")
        if "--verbose" in sys.argv:
            import traceback
            traceback.print_exc()
        return False

    return True

if __name__ == "__main__":
    # Enable verbose logging for the test
    logging.basicConfig(level=logging.DEBUG, format="%(levelname)s: %(message)s")

    success = test_safety_checks()
    sys.exit(0 if success else 1)
