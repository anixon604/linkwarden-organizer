# Linkwarden Organizer API Documentation

## Overview

The Linkwarden Organizer is a Python package that provides intelligent organization of Linkwarden bookmarks using OpenAI's language models. This document describes the API and usage patterns.

## Core Components

### Config

Configuration management for the application.

```python
from linkwarden_organizer.config import Config

config = Config(
    openai_api_key="sk-...",
    openai_model="gpt-4o-mini",
    linkwarden_url="https://your.linkwarden.host",
    linkwarden_token="lw_...",
    dry_run=True,
    batch_size=120
)
```

**Parameters:**
- `openai_api_key` (str): Your OpenAI API key
- `openai_model` (str): OpenAI model to use (default: "gpt-4o-mini")
- `linkwarden_url` (str): Your Linkwarden instance URL
- `linkwarden_token` (str): Linkwarden access token
- `dry_run` (bool): Whether to run in dry-run mode (default: True)
- `batch_size` (int): Number of links to process per batch (default: 120)

### LinkwardenClient

Client for interacting with the Linkwarden API.

```python
from linkwarden_organizer.linkwarden_client import LinkwardenClient

client = LinkwardenClient(config)

# Get all collections
collections = client.get_collections()

# Get all links
links = client.get_links()

# Create a new collection
new_collection = client.create_collection({
    "name": "New Collection",
    "description": "AI suggested collection"
})

# Update a link
client.update_link(link_id, {
    "title": "New Title",
    "collectionId": new_collection_id
})

# Delete a collection
client.delete_collection(collection_id)
```

**Methods:**
- `get_collections()`: Retrieve all collections
- `get_links()`: Retrieve all links
- `create_collection(data)`: Create a new collection
- `update_collection(id, data)`: Update an existing collection
- `delete_collection(id)`: Delete a collection
- `update_link(id, data)`: Update a link
- `bulk_update_links(updates)`: Update multiple links at once

### OpenAIClient

Client for interacting with OpenAI's API.

```python
from linkwarden_organizer.openai_client import OpenAIClient

client = OpenAIClient(config)

# Analyze links and get organization suggestions
suggestions = client.analyze_links(links, collections)
```

**Methods:**
- `analyze_links(links, collections)`: Analyze links and suggest organization improvements

### LinkwardenOrganizer

Main orchestrator class that coordinates the organization process.

```python
from linkwarden_organizer.organizer import LinkwardenOrganizer

organizer = LinkwardenOrganizer(config)

# Run the complete organization process
organizer.organize()

# Or run individual steps
organizer.fetch_data()
organizer.analyze_with_ai()
organizer.apply_changes()
organizer.cleanup()
```

**Methods:**
- `organize()`: Run the complete organization process
- `fetch_data()`: Fetch links and collections from Linkwarden
- `analyze_with_ai()`: Use OpenAI to analyze and suggest improvements
- `apply_changes()`: Apply the suggested changes
- `cleanup()`: Clean up empty collections

## Usage Examples

### Basic Usage

```python
from linkwarden_organizer import Config, LinkwardenOrganizer

# Load configuration
config = Config.from_env_file(".env")

# Create organizer and run
organizer = LinkwardenOrganizer(config)
organizer.organize()
```

### Custom Configuration

```python
from linkwarden_organizer import Config

config = Config(
    openai_api_key="sk-...",
    openai_model="gpt-4",
    linkwarden_url="https://my.linkwarden.host",
    linkwarden_token="lw_...",
    dry_run=False,  # Actually apply changes
    batch_size=50   # Smaller batches for token limits
)
```

### Step-by-Step Processing

```python
from linkwarden_organizer import LinkwardenOrganizer

organizer = LinkwardenOrganizer(config)

# Fetch current state
organizer.fetch_data()

# Analyze with AI
suggestions = organizer.analyze_with_ai()

# Review suggestions before applying
print("AI Suggestions:", suggestions)

# Apply changes
organizer.apply_changes()

# Clean up
organizer.cleanup()
```

### Error Handling

```python
from linkwarden_organizer import LinkwardenOrganizer
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)

try:
    organizer = LinkwardenOrganizer(config)
    organizer.organize()
except Exception as e:
    logging.error(f"Organization failed: {e}")
    # Handle error appropriately
```

## Data Structures

### Link Object

```python
{
    "id": 123,
    "title": "Link Title",
    "url": "https://example.com",
    "description": "Link description",
    "collectionId": 456,
    "tags": ["tag1", "tag2"],
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z"
}
```

### Collection Object

```python
{
    "id": 456,
    "name": "Collection Name",
    "description": "Collection description",
    "parentId": None,  # or parent collection ID
    "color": "#007acc",
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z"
}
```

### AI Analysis Result

```python
{
    "collections": [
        {
            "name": "New Collection Name",
            "description": "AI suggested description",
            "parentId": None
        }
    ],
    "link_updates": [
        {
            "id": 123,
            "title": "Improved Title",
            "collection": "New Collection Name"
        }
    ]
}
```

## Error Handling

The package includes comprehensive error handling for common scenarios:

- **Authentication Errors**: Invalid API keys or tokens
- **Rate Limiting**: API rate limit exceeded
- **Network Errors**: Connection issues
- **Validation Errors**: Invalid data formats
- **OpenAI Errors**: Model or API issues

All errors are logged with appropriate context and can be caught and handled by the calling code.

## Logging

The package uses Python's built-in logging module. Configure logging to see detailed information about the organization process:

```python
import logging

# Set log level
logging.basicConfig(level=logging.INFO)

# Or configure more detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('linkwarden_organizer.log'),
        logging.StreamHandler()
    ]
)
```

## Best Practices

1. **Always test with dry_run=True first**
2. **Backup your Linkwarden data before running**
3. **Monitor API usage and costs**
4. **Use appropriate batch sizes for your token limits**
5. **Handle errors gracefully in production code**
6. **Log operations for audit purposes**

## Troubleshooting

### Common Issues

1. **Authentication Failed**: Check your API keys and tokens
2. **Rate Limited**: Reduce batch sizes or add delays
3. **Token Limits**: Use smaller batches or different models
4. **Network Issues**: Check your internet connection and firewall settings

### Debug Mode

Enable debug logging to see detailed information:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

This will show all API calls, responses, and internal processing details.

