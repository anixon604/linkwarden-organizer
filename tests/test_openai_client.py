"""Tests for the OpenAI client module."""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock
from openai import OpenAIError

from linkwarden_organizer.openai_client import OpenAIClient


class TestOpenAIClient:
    """Test the OpenAIClient class."""

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_client_initialization_success(self, mock_openai_class, sample_config):
        """Test successful client initialization."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        client = OpenAIClient(sample_config)

        assert client.config == sample_config
        assert client.client == mock_client
        mock_openai_class.assert_called_once_with(api_key=sample_config.openai_api_key)

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_client_initialization_import_error(self, mock_openai_class, sample_config):
        """Test client initialization with import error."""
        mock_openai_class.side_effect = ImportError("openai not installed")

        with pytest.raises(ImportError, match="Install openai>=1.0.0: pip install openai"):
            OpenAIClient(sample_config)

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_generate_organization_plan_success(self, mock_openai_class, sample_config, mock_openai_response):
        """Test successful organization plan generation."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        # Mock the OpenAI response
        mock_response = Mock()
        mock_response.output_text = json.dumps(mock_openai_response)
        mock_client.responses.create.return_value = mock_response

        client = OpenAIClient(sample_config)

        system_msg = "You are an expert information architect."
        user_msg = "Here are some links to organize..."

        result = client.generate_organization_plan(system_msg, user_msg)

        assert result == mock_openai_response

        # Verify OpenAI API call
        mock_client.responses.create.assert_called_once_with(
            model=sample_config.openai_model,
            input=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg}
            ],
            temperature=0.2
        )

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_generate_organization_plan_with_code_fences(self, mock_openai_class, sample_config):
        """Test response parsing with code fences."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        # Mock response with code fences
        mock_response = Mock()
        mock_response.output_text = "```json\n{\"collections\": [], \"assignments\": []}\n```"
        mock_client.responses.create.return_value = mock_response

        client = OpenAIClient(sample_config)

        result = client.generate_organization_plan("system", "user")

        expected = {"collections": [], "assignments": []}
        assert result == expected

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_generate_organization_plan_with_code_fences_no_newlines(self, mock_openai_class, sample_config):
        """Test response parsing with code fences without newlines."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        # Mock response with code fences but no newlines
        mock_response = Mock()
        mock_response.output_text = "```json{\"collections\": [], \"assignments\": []}```"
        mock_client.responses.create.return_value = mock_response

        client = OpenAIClient(sample_config)

        result = client.generate_organization_plan("system", "user")

        expected = {"collections": [], "assignments": []}
        assert result == expected

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_generate_organization_plan_without_code_fences(self, mock_openai_class, sample_config):
        """Test response parsing without code fences."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        # Mock response without code fences
        mock_response = Mock()
        mock_response.output_text = '{"collections": [], "assignments": []}'
        mock_client.responses.create.return_value = mock_response

        client = OpenAIClient(sample_config)

        result = client.generate_organization_plan("system", "user")

        expected = {"collections": [], "assignments": []}
        assert result == expected

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_generate_organization_plan_openai_error(self, mock_openai_class, sample_config):
        """Test handling of OpenAI API errors."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        mock_client.responses.create.side_effect = OpenAIError("API error")

        client = OpenAIClient(sample_config)

        with pytest.raises(OpenAIError, match="API error"):
            client.generate_organization_plan("system", "user")

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_generate_organization_plan_json_parse_error(self, mock_openai_class, sample_config):
        """Test handling of JSON parse errors."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        # Mock response with invalid JSON
        mock_response = Mock()
        mock_response.output_text = "invalid json content"
        mock_client.responses.create.return_value = mock_response

        client = OpenAIClient(sample_config)

        with pytest.raises(json.JSONDecodeError):
            client.generate_organization_plan("system", "user")

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_generate_organization_plan_retry_on_failure(self, mock_openai_class, sample_config):
        """Test that the client retries on failure."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        # First call fails, second succeeds
        mock_response = Mock()
        mock_response.output_text = '{"collections": [], "assignments": []}'

        mock_client.responses.create.side_effect = [
            Exception("First failure"),
            Exception("Second failure"),
            Exception("Third failure"),
            mock_response  # Success on fourth attempt
        ]

        client = OpenAIClient(sample_config)

        result = client.generate_organization_plan("system", "user")

        assert result == {"collections": [], "assignments": []}
        assert mock_client.responses.create.call_count == 4

    @patch('linkwarden_organizer.openai_client.openai.OpenAI')
    def test_generate_organization_plan_max_retries_exceeded(self, mock_openai_class, sample_config):
        """Test that the client gives up after max retries."""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client

        # All attempts fail
        mock_client.responses.create.side_effect = Exception("API failure")

        client = OpenAIClient(sample_config)

        with pytest.raises(Exception, match="API failure"):
            client.generate_organization_plan("system", "user")

        # Should have tried 4 times (initial + 3 retries)
        assert mock_client.responses.create.call_count == 4

    def test_extract_response_content_simple(self, sample_config):
        """Test simple response content extraction."""
        client = OpenAIClient(sample_config)

        content = '{"test": "value"}'
        result = client._extract_response_content(content)

        assert result == '{"test": "value"}'

    def test_extract_response_content_with_code_fences(self, sample_config):
        """Test response content extraction with code fences."""
        client = OpenAIClient(sample_config)

        content = "```json\n{\"test\": \"value\"}\n```"
        result = client._extract_response_content(content)

        # The method should extract the content between code fences
        assert result == '{"test": "value"}'

    def test_extract_response_content_with_code_fences_no_newlines(self, sample_config):
        """Test response content extraction with code fences but no newlines."""
        client = OpenAIClient(sample_config)

        content = "```json{\"test\": \"value\"}```"
        result = client._extract_response_content(content)

        # Should extract content between code fences
        assert result == '{"test": "value"}'

    def test_extract_response_content_with_multiline_content(self, sample_config):
        """Test response content extraction with multiline content."""
        client = OpenAIClient(sample_config)

        content = "```json\n{\n  \"test\": \"value\",\n  \"nested\": {\n    \"key\": \"value\"\n  }\n}\n```"
        result = client._extract_response_content(content)

        # Should extract the JSON content between code fences
        expected = '{\n  "test": "value",\n  "nested": {\n    "key": "value"\n  }\n}'
        assert result == expected

    def test_extract_response_content_preserves_whitespace(self, sample_config):
        """Test that whitespace is preserved in extracted content."""
        client = OpenAIClient(sample_config)

        content = "```json\n  {\n    \"indented\": true\n  }\n```"
        result = client._extract_response_content(content)

        # Should preserve the indentation
        expected = '  {\n    "indented": true\n  }'
        assert result == expected

    def test_extract_response_content_no_code_fences(self, sample_config):
        """Test response content extraction without code fences."""
        client = OpenAIClient(sample_config)

        content = '{"test": "value"}'
        result = client._extract_response_content(content)

        assert result == '{"test": "value"}'

    def test_extract_response_content_empty_string(self, sample_config):
        """Test response content extraction with empty string."""
        client = OpenAIClient(sample_config)

        content = ""
        result = client._extract_response_content(content)

        assert result == ""

    def test_extract_response_content_only_code_fences(self, sample_config):
        """Test response content extraction with only code fences."""
        client = OpenAIClient(sample_config)

        content = "```\n```"
        result = client._extract_response_content(content)

        assert result == ""

    def test_extract_response_content_mixed_format(self, sample_config):
        """Test response content extraction with mixed format."""
        client = OpenAIClient(sample_config)

        content = "Here's the JSON:\n```json\n{\"test\": \"value\"}\n```\nEnd of response"
        result = client._extract_response_content(content)

        # Should extract everything, not just the JSON part
        expected = "Here's the JSON:\n```json\n{\"test\": \"value\"}\n```\nEnd of response"
        assert result == expected
