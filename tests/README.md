# Testing Guide

This directory contains comprehensive tests for the Linkwarden Organizer project.

## Test Structure

- `conftest.py` - Shared fixtures and test configuration
- `test_models.py` - Tests for data models (LWLink, LWCollection)
- `test_config.py` - Tests for configuration management
- `test_linkwarden_client.py` - Tests for Linkwarden API client
- `test_openai_client.py` - Tests for OpenAI API client
- `test_organizer.py` - Tests for main organizer logic
- `test_main.py` - Tests for main entry point

## Running Tests

### Option 1: Using Poetry (Recommended)

```bash
# Run all tests
poetry run pytest

# Run tests with verbose output
poetry run pytest -v

# Run tests with coverage
poetry run pytest --cov=linkwarden_organizer --cov-report=html

# Run a specific test file
poetry run pytest tests/test_models.py

# Run a specific test class
poetry run pytest tests/test_models.py::TestLWLink

# Run a specific test method
poetry run pytest tests/test_models.py::TestLWLink::test_lwlink_creation
```

### Option 2: Using Make

```bash
# Run all tests
make test

# Run tests with verbose output
make test-verbose

# Run tests with coverage
make test-coverage
```

### Option 3: Using the test runner script

```bash
# Run all tests
python run_tests.py

# Run a specific test file
python run_tests.py tests/test_models.py
```

### Option 4: Direct pytest

```bash
# If pytest is installed globally
pytest tests/ -v

# With coverage
pytest tests/ --cov=linkwarden_organizer --cov-report=term
```

## Test Coverage

The test suite covers:

- ✅ **Data Models** - LWLink and LWCollection classes
- ✅ **Configuration** - Environment variable parsing and validation
- ✅ **API Clients** - Linkwarden and OpenAI client functionality
- ✅ **Main Logic** - Organizer orchestration and business logic
- ✅ **Error Handling** - Various failure scenarios and edge cases
- ✅ **Mocking** - Proper isolation of external dependencies

## Test Patterns

### Fixtures
- `sample_config` - Sample configuration for testing
- `sample_links` - Sample link data
- `sample_collections` - Sample collection data
- `mock_openai_response` - Mock OpenAI API response
- `mock_linkwarden_api_response` - Mock Linkwarden API response

### Mocking Strategy
- External API calls are mocked using `unittest.mock`
- Database operations are mocked
- File system operations are mocked
- Network requests are mocked

### Test Categories
- **Unit Tests** - Test individual functions and methods
- **Integration Tests** - Test component interactions
- **Error Handling Tests** - Test failure scenarios
- **Edge Case Tests** - Test boundary conditions

## Debugging Tests

### Verbose Output
```bash
poetry run pytest -v -s
```

### Stop on First Failure
```bash
poetry run pytest -x
```

### Run Only Failed Tests
```bash
poetry run pytest --lf
```

### Debug Mode
```bash
poetry run pytest --pdb
```

## Adding New Tests

1. Create a new test file following the naming convention: `test_<module_name>.py`
2. Import the module you're testing
3. Create test classes that inherit from `object`
4. Write test methods that start with `test_`
5. Use descriptive test names that explain what is being tested
6. Use the fixtures from `conftest.py` when possible
7. Mock external dependencies appropriately

### Example Test Structure
```python
"""Tests for the example module."""

import pytest
from unittest.mock import Mock, patch

from linkwarden_organizer.example import ExampleClass

class TestExampleClass:
    """Test the ExampleClass."""

    def test_example_method_success(self, sample_config):
        """Test successful execution of example method."""
        # Arrange
        instance = ExampleClass(sample_config)

        # Act
        result = instance.example_method()

        # Assert
        assert result is not None
        assert result == expected_value
```

## Continuous Integration

The test suite is designed to run in CI/CD environments:
- All tests are isolated and don't require external services
- Mocking ensures consistent test results
- No database or file system dependencies
- Fast execution for quick feedback

## Troubleshooting

### Common Issues

1. **Import Errors**: Make sure you're in the virtual environment (`poetry shell`)
2. **Mock Errors**: Check that external dependencies are properly mocked
3. **Test Failures**: Run with `-v` flag for detailed output
4. **Coverage Issues**: Ensure all code paths are tested

### Getting Help

- Check the test output for specific error messages
- Use `poetry run pytest --tb=long` for full tracebacks
- Review the test code to understand what's being tested
- Check that all required dependencies are installed
