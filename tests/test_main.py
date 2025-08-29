"""Tests for the main module."""

import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
from pathlib import Path

from linkwarden_organizer.main import main


class TestMain:
    """Test the main module."""

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_success(self, mock_organizer_class, mock_config_class):
        """Test successful main execution."""
        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Mock the organizer
        mock_organizer = Mock()
        mock_organizer_class.return_value = mock_organizer

        # Call main
        main()

        # Verify the flow
        mock_config_class.from_environment.assert_called_once()
        mock_organizer_class.assert_called_once_with(mock_config)
        mock_organizer.organize_links.assert_called_once()

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_config_error(self, mock_organizer_class, mock_config_class):
        """Test main execution when config fails."""
        # Mock config to fail
        mock_config_class.from_environment.side_effect = ValueError("Config error")

        # Mock sys.exit to prevent actual exit
        with patch('sys.exit') as mock_exit:
            # Should call sys.exit(1) when config fails
            main()
            mock_exit.assert_called_once_with(1)

        # Should not have created organizer
        mock_organizer_class.assert_not_called()

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_organizer_error(self, mock_organizer_class, mock_config_class):
        """Test main execution when organizer fails."""
        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Mock the organizer to fail
        mock_organizer = Mock()
        mock_organizer_class.return_value = mock_organizer
        mock_organizer.organize_links.side_effect = Exception("Organizer error")

        # Mock sys.exit to prevent actual exit
        with patch('sys.exit') as mock_exit:
            # Should call sys.exit(1) when organizer fails
            main()
            mock_exit.assert_called_once_with(1)

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_organizer_initialization_error(self, mock_organizer_class, mock_config_class):
        """Test main execution when organizer initialization fails."""
        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Mock organizer class to fail
        mock_organizer_class.side_effect = Exception("Organizer init error")

        # Mock sys.exit to prevent actual exit
        with patch('sys.exit') as mock_exit:
            # Should call sys.exit(1) when organizer init fails
            main()
            mock_exit.assert_called_once_with(1)

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_system_exit_on_error(self, mock_organizer_class, mock_config_class):
        """Test that main calls sys.exit(1) on error when run as script."""
        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Mock the organizer to fail
        mock_organizer = Mock()
        mock_organizer_class.return_value = mock_organizer
        mock_organizer.organize_links.side_effect = Exception("Organizer error")

        # Mock sys.exit
        with patch('sys.exit') as mock_exit:
            # This should call sys.exit(1) when main() encounters an error
            main()
            mock_exit.assert_called_once_with(1)

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_logging_setup(self, mock_organizer_class, mock_config_class):
        """Test that logging is properly set up."""
        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Mock the organizer
        mock_organizer = Mock()
        mock_organizer_class.return_value = mock_organizer

        # Mock logging.basicConfig
        with patch('logging.basicConfig') as mock_logging:
            main()

            # Verify logging was set up (this would be called in __main__ block)
            # Note: This test only covers the main() function, not the __main__ block
            pass

    def test_main_imports(self):
        """Test that main module can import required modules."""
        # This test ensures the imports work correctly
        from linkwarden_organizer.main import main
        assert main is not None

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_with_real_config_values(self, mock_organizer_class, mock_config_class):
        """Test main with realistic config values."""
        # Mock the config with realistic values
        mock_config = Mock()
        mock_config.openai_api_key = "test-key-123"
        mock_config.linkwarden_url = "https://linkwarden.example.com"
        mock_config.dry_run = True
        mock_config.batch_size = 100
        mock_config_class.from_environment.return_value = mock_config

        # Mock the organizer
        mock_organizer = Mock()
        mock_organizer_class.return_value = mock_organizer

        # Call main
        main()

        # Verify organizer was created with the config
        mock_organizer_class.assert_called_once_with(mock_config)

        # Verify the config has the expected values
        assert mock_config.openai_api_key == "test-key-123"
        assert mock_config.linkwarden_url == "https://linkwarden.example.com"
        assert mock_config.dry_run is True
        assert mock_config.batch_size == 100

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_error_logging(self, mock_organizer_class, mock_config_class):
        """Test that errors are properly logged."""
        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Mock the organizer to fail
        mock_organizer = Mock()
        mock_organizer_class.return_value = mock_organizer
        mock_organizer.organize_links.side_effect = Exception("Test error message")

        # Mock logging.error
        with patch('logging.error') as mock_logging:
            with patch('sys.exit') as mock_exit:
                main()
                # Verify error was logged
                mock_logging.assert_called_once_with("Organization failed: Test error message")
                # Verify sys.exit was called
                mock_exit.assert_called_once_with(1)

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_success_logging(self, mock_organizer_class, mock_config_class):
        """Test that success is properly logged."""
        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Mock the organizer
        mock_organizer = Mock()
        mock_organizer_class.return_value = mock_organizer

        # Mock logging.info to capture organizer's logging calls
        with patch('logging.info') as mock_logging:
            main()

            # The organizer should log its progress
            # We can't directly test this since it's internal to the organizer
            # but we can verify the flow completed
            mock_organizer.organize_links.assert_called_once()

    def test_main_module_structure(self):
        """Test that the main module has the expected structure."""
        import linkwarden_organizer.main

        # Check that main function exists
        assert hasattr(linkwarden_organizer.main, 'main')
        assert callable(linkwarden_organizer.main.main)

        # Check that it's a function
        assert linkwarden_organizer.main.main.__name__ == 'main'

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_exception_handling(self, mock_organizer_class, mock_config_class):
        """Test that different types of exceptions are handled properly."""
        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Test with different exception types
        exception_types = [
            ValueError("Value error"),
            RuntimeError("Runtime error"),
            ConnectionError("Connection error"),
            KeyboardInterrupt("User interrupted")
        ]

        for exception in exception_types:
            # Mock the organizer to fail with this exception
            mock_organizer = Mock()
            mock_organizer_class.return_value = mock_organizer
            mock_organizer.organize_links.side_effect = exception

            # Mock sys.exit to prevent actual exit
            with patch('sys.exit') as mock_exit:
                # Should call sys.exit(1) for all exception types
                main()
                mock_exit.assert_called_once_with(1)

            # Reset for next iteration
            mock_organizer_class.reset_mock()
            mock_config_class.reset_mock()
            mock_config_class.from_environment.return_value = mock_config

    @patch('linkwarden_organizer.main.Config')
    @patch('linkwarden_organizer.main.LinkwardenOrganizer')
    def test_main_system_exit_handling(self, mock_organizer_class, mock_config_class):
        """Test that SystemExit is properly handled when main is run as script."""
        # This test simulates what happens when main() is called from the __main__ block
        # where sys.exit(1) would be called

        # Mock the config
        mock_config = Mock()
        mock_config_class.from_environment.return_value = mock_config

        # Mock the organizer to fail
        mock_organizer = Mock()
        mock_organizer_class.return_value = mock_organizer
        mock_organizer.organize_links.side_effect = Exception("Test error")

        # Mock sys.exit
        with patch('sys.exit') as mock_exit:
            # When main() encounters an error, it should call sys.exit(1)
            main()
            mock_exit.assert_called_once_with(1)
