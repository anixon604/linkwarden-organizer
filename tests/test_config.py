"""Tests for the configuration module."""

import os
import pytest
from unittest.mock import patch, Mock
from linkwarden_organizer.config import Config


class TestConfig:
    """Test the Config class."""

    def test_config_creation(self):
        """Test creating a Config instance directly."""
        config = Config(
            openai_api_key="test-key",
            openai_model="gpt-4",
            linkwarden_url="https://example.com",
            linkwarden_token="test-token",
            dry_run=True,
            batch_size=50
        )

        assert config.openai_api_key == "test-key"
        assert config.openai_model == "gpt-4"
        assert config.linkwarden_url == "https://example.com"
        assert config.linkwarden_token == "test-token"
        assert config.dry_run is True
        assert config.batch_size == 50
        assert config.verify_ssl is True

    def test_config_default_values(self):
        """Test Config creation with minimal required values."""
        config = Config(
            openai_api_key="test-key",
            openai_model="gpt-4",
            linkwarden_url="https://example.com",
            linkwarden_token="test-token",
            dry_run=False,
            batch_size=100
        )

        assert config.openai_api_key == "test-key"
        assert config.openai_model == "gpt-4"
        assert config.linkwarden_url == "https://example.com"
        assert config.linkwarden_token == "test-token"
        assert config.dry_run is False
        assert config.batch_size == 100
        assert config.verify_ssl is True


class TestConfigFromEnvironment:
    """Test the from_environment class method."""

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_success(self, mock_load_dotenv):
        """Test successful configuration from environment variables."""
        env_vars = {
            "OPENAI_API_KEY": "env-api-key",
            "OPENAI_MODEL": "gpt-4o",
            "LINKWARDEN_URL": "https://linkwarden.example.com",
            "LINKWARDEN_TOKEN": "env-token",
            "DRY_RUN": "false",
            "BATCH_SIZE": "200"
        }

        with patch.dict('os.environ', env_vars, clear=True):
            config = Config.from_environment()

            assert config.openai_api_key == "env-api-key"
            assert config.openai_model == "gpt-4o"
            assert config.linkwarden_url == "https://linkwarden.example.com"
            assert config.linkwarden_token == "env-token"
            assert config.dry_run is False
            assert config.batch_size == 200
            mock_load_dotenv.assert_called_once()
            assert config.verify_ssl is True

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_defaults(self, mock_load_dotenv):
        """Test configuration with default values when not specified."""
        env_vars = {
            "OPENAI_API_KEY": "env-api-key",
            "LINKWARDEN_URL": "https://linkwarden.example.com",
            "LINKWARDEN_TOKEN": "env-token"
        }

        with patch.dict('os.environ', env_vars, clear=True):
            config = Config.from_environment()

            assert config.openai_api_key == "env-api-key"
            assert config.openai_model == "gpt-4o-mini"  # default
            assert config.linkwarden_url == "https://linkwarden.example.com"
            assert config.linkwarden_token == "env-token"
            assert config.dry_run is True  # default
            assert config.batch_size == 120  # default
            assert config.verify_ssl is True  # default

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_url_stripping(self, mock_load_dotenv):
        """Test that trailing slashes are stripped from URL."""
        env_vars = {
            "OPENAI_API_KEY": "env-api-key",
            "LINKWARDEN_URL": "https://linkwarden.example.com/",
            "LINKWARDEN_TOKEN": "env-token"
        }

        with patch.dict('os.environ', env_vars, clear=True):
            config = Config.from_environment()
            assert config.linkwarden_url == "https://linkwarden.example.com"

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_dry_run_variations(self, mock_load_dotenv):
        """Test different dry_run values from environment."""
        test_cases = [
            ("1", True),
            ("true", True),
            ("yes", True),
            ("y", True),
            ("0", False),
            ("false", False),
            ("no", False),
            ("n", False),
            ("", False),  # empty string is not in truthy values, so False
        ]

        for env_value, expected in test_cases:
            env_vars = {
                "OPENAI_API_KEY": "env-api-key",
                "LINKWARDEN_URL": "https://linkwarden.example.com",
                "LINKWARDEN_TOKEN": "env-token",
                "DRY_RUN": env_value
            }

            with patch.dict('os.environ', env_vars, clear=True):
                config = Config.from_environment()
                assert config.dry_run == expected, f"Failed for DRY_RUN={env_value}"

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_dry_run_empty_string(self, mock_load_dotenv):
        """Test that empty string DRY_RUN defaults to False."""
        env_vars = {
            "OPENAI_API_KEY": "env-api-key",
            "LINKWARDEN_URL": "https://linkwarden.example.com",
            "LINKWARDEN_TOKEN": "env-token",
            "DRY_RUN": ""
        }

        with patch.dict('os.environ', env_vars, clear=True):
            config = Config.from_environment()
            assert config.dry_run is False

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_missing_openai_key(self, mock_load_dotenv):
        """Test error when OPENAI_API_KEY is missing."""
        env_vars = {
            "LINKWARDEN_URL": "https://linkwarden.example.com",
            "LINKWARDEN_TOKEN": "env-token"
        }

        with patch.dict('os.environ', env_vars, clear=True):
            with pytest.raises(ValueError, match="OPENAI_API_KEY environment variable is required"):
                Config.from_environment()

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_missing_linkwarden_url(self, mock_load_dotenv):
        """Test error when LINKWARDEN_URL is missing."""
        env_vars = {
            "OPENAI_API_KEY": "env-api-key",
            "LINKWARDEN_TOKEN": "env-token"
        }

        with patch.dict('os.environ', env_vars, clear=True):
            with pytest.raises(ValueError, match="LINKWARDEN_URL environment variable is required"):
                Config.from_environment()

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_missing_linkwarden_token(self, mock_load_dotenv):
        """Test error when LINKWARDEN_TOKEN is missing."""
        env_vars = {
            "OPENAI_API_KEY": "env-api-key",
            "LINKWARDEN_URL": "https://linkwarden.example.com"
        }

        with patch.dict('os.environ', env_vars, clear=True):
            with pytest.raises(ValueError, match="LINKWARDEN_TOKEN environment variable is required"):
                Config.from_environment()

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_batch_size_conversion(self, mock_load_dotenv):
        """Test that BATCH_SIZE is properly converted to integer."""
        env_vars = {
            "OPENAI_API_KEY": "env-api-key",
            "LINKWARDEN_URL": "https://linkwarden.example.com",
            "LINKWARDEN_TOKEN": "env-token",
            "BATCH_SIZE": "150"
        }

        with patch.dict('os.environ', env_vars, clear=True):
            config = Config.from_environment()
            assert config.batch_size == 150
            assert isinstance(config.batch_size, int)

    @patch('linkwarden_organizer.config.load_dotenv')
    def test_from_environment_batch_size_invalid(self, mock_load_dotenv):
        """Test error when BATCH_SIZE is not a valid integer."""
        env_vars = {
            "OPENAI_API_KEY": "env-api-key",
            "LINKWARDEN_URL": "https://linkwarden.example.com",
            "LINKWARDEN_TOKEN": "env-token",
            "BATCH_SIZE": "invalid"
        }

        with patch.dict('os.environ', env_vars, clear=True):
            with pytest.raises(ValueError):
                Config.from_environment()
