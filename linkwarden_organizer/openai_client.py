#!/usr/bin/env python3
"""OpenAI client for the Linkwarden Organizer."""

import json
import logging
from typing import Dict, Any

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from linkwarden_organizer.config import Config

logger = logging.getLogger(__name__)

class OpenAIClient:
    """Client for interacting with OpenAI API."""

    def __init__(self, config: Config):
        """Initialize the client with configuration."""
        self.config = config

        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=config.openai_api_key)
        except ImportError as e:
            raise ImportError("Install openai>=1.0.0: pip install openai") from e

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1.5, min=1, max=12),
        retry=retry_if_exception_type(Exception)
    )
    def generate_organization_plan(self, system_message: str, user_message: str) -> Dict[str, Any]:
        """
        Generate an organization plan using OpenAI.

        Args:
            system_message: The system prompt defining the AI's role
            user_message: The user prompt with the links to organize

        Returns:
            Parsed JSON response with collections and assignments
        """
        try:
            response = self.client.responses.create(
                model=self.config.openai_model,
                input=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.2,
            )

            # Extract and clean the response content
            content = self._extract_response_content(response.output_text)

            # Parse the JSON response
            return json.loads(content)

        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            raise

    def _extract_response_content(self, output_text: str) -> str:
        """Extract and clean the response content from OpenAI."""
        # Extract text from response
        content = ""
        for line in output_text.split("\n"):
            content += line + "\n"

        # Trim code fences if present
        content = content.strip()
        if content.startswith("```"):
            content = content.strip("`")
            # Handle ```json\n...\n``` format
            if "\n" in content:
                content = content.split("\n", 1)[1]

        return content

