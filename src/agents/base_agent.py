"""Base class for AI agents."""

import os
from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types


class BaseAgent(ABC):
    """
    Base class for all AI agents.

    Implements the Template Method pattern:
    - execute() defines the shared workflow.
    - Subclasses implement the specific steps.
    """

    def __init__(
        self,
        model_name: str = "gemini-3.5-flash",
        tools: list[Callable] | None = None,
    ):
        """
        Initialize the agent.

        Args:
            model_name: Gemini model to use.
            tools: Optional Python functions available to the model.
        """
        self.model_name = model_name
        self.tools = tools or []
        self.client: genai.Client | None = None
        self._configure_model()

    def _configure_model(self) -> None:
        """Configure the Gemini client using the environment API key."""
        load_dotenv()

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment")

        self.client = genai.Client(api_key=api_key)

    async def execute(
        self,
        input_path: str,
        output_path: str,
    ) -> dict[str, Any]:
        """
        Execute the agent workflow.

        Steps:
        1. Load input context.
        2. Process the context with the LLM.
        3. Save the results.
        """
        print(f"\n🤖 {self.__class__.__name__} starting...")

        context = await self._load_context(input_path)
        result = await self._process(context)
        await self._save_result(result, output_path)

        print(f"✅ {self.__class__.__name__} complete")

        return {
            "input_path": input_path,
            "output_path": output_path,
            "success": True,
        }

    @abstractmethod
    async def _load_context(self, input_path: str) -> dict[str, Any]:
        """Load the input context."""
        pass

    @abstractmethod
    async def _process(self, context: dict[str, Any]) -> dict[str, Any]:
        """Process the context with the LLM."""
        pass

    @abstractmethod
    async def _save_result(
        self,
        result: dict[str, Any],
        output_path: str,
    ) -> None:
        """Save the processing result."""
        pass

    def _call_llm(self, prompt: str) -> str:
        """
        Send a prompt to Gemini without tool access.

        Raises:
            RuntimeError: If the Gemini request fails.
        """
        if self.client is None:
            raise RuntimeError("Gemini client is not configured")

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
            )
            return response.text or ""

        except Exception as error:
            print(f"❌ LLM call failed: {error}")
            raise RuntimeError("Gemini request failed") from error

    def _call_llm_with_tools(self, prompt: str) -> str:
        """
        Send a prompt to Gemini with registered tools.

        The current Gemini SDK automatically executes a declared
        Python function when the model chooses to call it.
        """
        if self.client is None:
            raise RuntimeError("Gemini client is not configured")

        if not self.tools:
            return self._call_llm(prompt)

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=self.tools,
                ),
            )
            return response.text or ""

        except Exception as error:
            print(f"❌ LLM tool call failed: {error}")
            raise RuntimeError("Gemini request with tools failed") from error
