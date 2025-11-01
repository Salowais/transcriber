"""
LLM Client - Abstraction for LM Studio and Remote APIs

Provides unified interface for:
- LM Studio (local development)
- OpenAI API
- Anthropic API
- Custom endpoints
"""

from typing import Optional, Dict, Any
import httpx
import os
from enum import Enum


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    LM_STUDIO = "lm_studio"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    CUSTOM = "custom"


class LLMClient:
    """Unified LLM client with provider abstraction"""

    def __init__(
        self,
        provider: LLMProvider = LLMProvider.LM_STUDIO,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        Initialize LLM client

        Args:
            provider: LLM provider to use
            api_key: API key (not needed for LM Studio)
            base_url: Base URL for API
            model: Model name to use
        """
        self.provider = provider
        self.api_key = api_key or os.getenv(f"{provider.upper()}_API_KEY")

        # Default base URLs
        if base_url:
            self.base_url = base_url
        elif provider == LLMProvider.LM_STUDIO:
            self.base_url = "http://localhost:1234/v1"  # LM Studio default
        elif provider == LLMProvider.OPENAI:
            self.base_url = "https://api.openai.com/v1"
        elif provider == LLMProvider.ANTHROPIC:
            self.base_url = "https://api.anthropic.com/v1"
        else:
            self.base_url = base_url

        # Default models
        if model:
            self.model = model
        elif provider == LLMProvider.LM_STUDIO:
            self.model = "local-model"  # LM Studio uses whatever model is loaded
        elif provider == LLMProvider.OPENAI:
            self.model = "gpt-4"
        elif provider == LLMProvider.ANTHROPIC:
            self.model = "claude-3-5-sonnet-20241022"
        else:
            self.model = model or "default"

        self.client = httpx.AsyncClient(timeout=30.0)

    async def adjust_tone(
        self,
        text: str,
        context: Optional[str] = None,
        tone: Optional[str] = None
    ) -> str:
        """
        Adjust text tone based on context

        Args:
            text: Original transcribed text
            context: Active window/app name (e.g., "Gmail", "Slack")
            tone: Explicit tone override (professional, casual, technical)

        Returns:
            Edited text with appropriate tone
        """
        # Determine tone from context if not explicitly provided
        if not tone:
            tone = self._infer_tone_from_context(context)

        # Build prompt
        system_prompt = self._build_tone_adjustment_prompt(tone)
        user_message = f"Original text: {text}"

        # Call LLM
        response = await self._chat_completion(
            system_prompt=system_prompt,
            user_message=user_message,
            max_tokens=1000,
            temperature=0.3  # Lower temperature for consistent editing
        )

        return response.strip()

    async def remove_filler_words(self, text: str) -> str:
        """
        Remove filler words (um, uh, like, you know, etc.)

        Args:
            text: Transcribed text

        Returns:
            Cleaned text
        """
        system_prompt = """You are a text editor that removes filler words from transcribed speech.
Remove words like: um, uh, like, you know, basically, actually, sort of, kind of, etc.
Preserve the meaning and natural flow. Return ONLY the edited text, no explanations."""

        response = await self._chat_completion(
            system_prompt=system_prompt,
            user_message=text,
            max_tokens=1000,
            temperature=0.2
        )

        return response.strip()

    async def _chat_completion(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 1000,
        temperature: float = 0.3
    ) -> str:
        """
        Generic chat completion request

        Args:
            system_prompt: System instruction
            user_message: User message
            max_tokens: Max response tokens
            temperature: Sampling temperature

        Returns:
            LLM response text
        """
        if self.provider == LLMProvider.ANTHROPIC:
            return await self._anthropic_completion(
                system_prompt, user_message, max_tokens, temperature
            )
        else:
            # OpenAI-compatible API (LM Studio, OpenAI, custom)
            return await self._openai_completion(
                system_prompt, user_message, max_tokens, temperature
            )

    async def _openai_completion(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int,
        temperature: float
    ) -> str:
        """OpenAI-compatible chat completion"""
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        response = await self.client.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload
        )

        response.raise_for_status()
        data = response.json()

        return data["choices"][0]["message"]["content"]

    async def _anthropic_completion(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int,
        temperature: float
    ) -> str:
        """Anthropic Messages API completion"""
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }

        payload = {
            "model": self.model,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": user_message}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        response = await self.client.post(
            f"{self.base_url}/messages",
            headers=headers,
            json=payload
        )

        response.raise_for_status()
        data = response.json()

        return data["content"][0]["text"]

    def _infer_tone_from_context(self, context: Optional[str]) -> str:
        """
        Infer appropriate tone from context (window name)

        Args:
            context: Active window/app name

        Returns:
            Tone identifier (professional, casual, technical)
        """
        if not context:
            return "neutral"

        context_lower = context.lower()

        # Professional contexts
        professional_keywords = ["gmail", "outlook", "email", "linkedin", "docs", "word"]
        if any(keyword in context_lower for keyword in professional_keywords):
            return "professional"

        # Casual contexts
        casual_keywords = ["slack", "discord", "whatsapp", "telegram", "messenger"]
        if any(keyword in context_lower for keyword in casual_keywords):
            return "casual"

        # Technical contexts
        technical_keywords = ["vscode", "visual studio", "pycharm", "sublime", "vim", "github"]
        if any(keyword in context_lower for keyword in technical_keywords):
            return "technical"

        return "neutral"

    def _build_tone_adjustment_prompt(self, tone: str) -> str:
        """
        Build system prompt for tone adjustment

        Args:
            tone: Target tone

        Returns:
            System prompt
        """
        base_prompt = """You are a text editor that adjusts the tone of transcribed speech.
Your task is to rewrite the text to match the target tone while preserving the original meaning.
Remove filler words, fix grammar, and ensure natural flow.
Return ONLY the edited text, no explanations or comments."""

        tone_instructions = {
            "professional": "\n\nTarget tone: Professional and formal. Use complete sentences, proper grammar, and business-appropriate language. Suitable for emails to executives, formal documents, and professional communications.",
            "casual": "\n\nTarget tone: Casual and friendly. Use conversational language, contractions, and a relaxed style. Suitable for team chats, internal messaging, and informal communications.",
            "technical": "\n\nTarget tone: Technical and precise. Use industry terminology, clear technical descriptions, and concise language. Suitable for code comments, technical documentation, and developer communications.",
            "neutral": "\n\nTarget tone: Neutral and clear. Fix grammar and remove filler words while maintaining a balanced, professional yet accessible tone."
        }

        return base_prompt + tone_instructions.get(tone, tone_instructions["neutral"])

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
