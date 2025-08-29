# Linkwarden Organizer

A self-contained Python script that uses OpenAI to intelligently organize your Linkwarden links by:

- Pulling all your Linkwarden links
- Using OpenAI to propose optimal collections and clearer link titles
- Creating missing collections and moving links accordingly
- Renaming links for better clarity
- Cleaning up empty collections

## Features

- **Smart Organization**: Uses OpenAI to analyze link content and suggest optimal collections
- **Batch Processing**: Processes links in configurable batches to avoid token limits
- **Dry Run Mode**: Test changes before applying them
- **Comprehensive Logging**: Detailed logs of all operations
- **Error Handling**: Robust error handling with retry logic
- **Environment Configuration**: Easy configuration via environment variables

## Prerequisites

- Python 3.8 or higher
- Poetry (for dependency management)
- Linkwarden instance with API access
- OpenAI API key

## Installation

1. **Clone or download this repository**
   ```bash
   git clone <repository-url>
   cd linkwarden-organizer
   ```

2. **Install Poetry (if not already installed)**
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

3. **Install dependencies**
   ```bash
   poetry install
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your actual values
   ```

## Configuration

Create a `.env` file in the project root with the following variables:

```env
# OpenAI Configuration
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_MODEL=gpt-4o-mini

# Linkwarden Configuration
LINKWARDEN_URL=https://your.linkwarden.host
LINKWARDEN_TOKEN=lw_your-access-token-here

# Execution Options
DRY_RUN=true                    # Set to false to apply changes
BATCH_SIZE=120                  # Links per LLM batch

# SSL Configuration
VERIFY_SSL=false                # Set to false for self-signed certificates
```

### Getting Your Linkwarden Access Token

1. Go to your Linkwarden instance
2. Navigate to Settings → Access Tokens
3. Create a new token with appropriate permissions
4. Copy the token (starts with `lw_`)

## Usage

### Basic Usage

```bash
# Activate the Poetry environment
poetry shell

# Run the organizer
python -m linkwarden_organizer.main

# Or use the Poetry script
poetry run organize-links
```

### Command Line Options

```bash
python -m linkwarden_organizer.main --help
```

Available options:
- `--dry-run`: Run without making changes (default: true from environment)
- `--no-dry-run`: Actually apply changes (be careful!)
- `--batch-size`: Number of links to process per batch (default: 120)
- `--verbose`: Enable verbose logging

## How It Works

1. **Authentication**: Uses bearer token authentication with Linkwarden API
2. **Data Retrieval**: Fetches all links and collections using documented endpoints
3. **AI Analysis**: Sends link batches to OpenAI for intelligent organization suggestions
4. **Collection Management**: Creates new collections and moves links accordingly
5. **Link Updates**: Renames links for better clarity based on AI suggestions
6. **Cleanup**: Removes empty collections after reorganization

## API Endpoints Used

The script uses only documented Linkwarden endpoints:
- `GET /api/v1/collections` - List collections
- `POST /api/v1/collections` - Create collections
- `PUT /api/v1/collections/{id}` - Update collections
- `DELETE /api/v1/collections/{id}` - Delete collections
- `GET /api/v1/links` - List links
- `PUT /api/v1/links/{id}` - Update individual links
- `POST /api/v1/links/bulk-update` - Bulk update links
- `GET /api/v1/search` - Search links (with fallback to links list)

## Development

### Setting up Development Environment

```bash
# Install development dependencies
poetry install --with dev

# Install pre-commit hooks
poetry run pre-commit install
```

### Code Quality Tools

- **Black**: Code formatting
- **isort**: Import sorting
- **flake8**: Linting
- **mypy**: Type checking
- **pytest**: Testing

### Running Tests

```bash
poetry run pytest
```

### Code Formatting

```bash
# Format code
poetry run black .
poetry run isort .

# Check formatting
poetry run black --check .
poetry run isort --check-only .
```

## Safety Features

- **Dry Run Mode**: Default mode that shows what would happen without making changes
- **Batch Processing**: Processes links in manageable chunks to avoid overwhelming the API
- **Error Handling**: Comprehensive error handling with retry logic
- **Logging**: Detailed logging of all operations for audit purposes

## Troubleshooting

### Common Issues

1. **Authentication Errors**: Verify your Linkwarden token is correct and has proper permissions
2. **OpenAI API Errors**: Check your API key and ensure you have sufficient credits
3. **Rate Limiting**: The script includes retry logic, but you may need to adjust batch sizes
4. **Token Limits**: Reduce `BATCH_SIZE` if you encounter OpenAI token limit errors
5. **SSL Certificate Errors**: If you get SSL certificate verification errors, set `VERIFY_SSL=false` in your `.env` file

### Debug Mode

Enable verbose logging to see detailed information:

```bash
python -m linkwarden_organizer.main --verbose
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This tool modifies your Linkwarden data. Always:
- Test with `DRY_RUN=true` first
- Backup your data before running
- Review the proposed changes carefully
- Run during low-traffic periods

## Support

For issues and questions:
- Check the troubleshooting section
- Review the logs for error details
- Open an issue on the repository
