"""Unified LLM client — supports Anthropic (Claude) and OpenAI-compatible APIs."""

import json
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


# ── Unified data structures ───────────────────────────────────────────────

@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


# ── Factory ───────────────────────────────────────────────────────────────

def get_llm_client(provider: str, api_key: str, model: str, api_base: str = ""):
    """Create the appropriate LLM client based on provider name."""
    provider = provider.lower()
    if provider == "anthropic":
        return AnthropicClient(api_key, model)
    elif provider in ("openai", "deepseek", "qwen", "glm", "kimi", "moonshot"):
        return OpenAIClient(api_key, model, api_base)
    else:
        raise ValueError(f"不支持的 LLM 供应商: {provider}（可用: anthropic, openai）")


# ── Base class ────────────────────────────────────────────────────────────

class BaseLLMClient:
    """Base class for LLM clients. Subclasses implement provider-specific logic."""

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    async def create_message(
        self, system_prompt: str, messages: list[dict], tools: list[dict]
    ) -> LLMResponse:
        """Send messages to the LLM and return a unified response.

        Args:
            system_prompt: System prompt string
            messages: Normalized message list (see chat_service for format)
            tools: Tool definitions in canonical format (Anthropic input_schema style)

        Returns:
            LLMResponse with text content and/or tool calls
        """
        raise NotImplementedError


# ── Anthropic Client ──────────────────────────────────────────────────────

class AnthropicClient(BaseLLMClient):
    """Client for Anthropic's Claude API."""

    def __init__(self, api_key: str, model: str, api_base: str = ""):
        super().__init__(api_key, model)
        self.api_base = api_base
        self._client = None

    def _get_client(self):
        if self._client is None:
            from anthropic import AsyncAnthropic
            kwargs = {"api_key": self.api_key}
            if self.api_base:
                kwargs["base_url"] = self.api_base
            self._client = AsyncAnthropic(**kwargs)
        return self._client

    async def create_message(
        self, system_prompt: str, messages: list[dict], tools: list[dict]
    ) -> LLMResponse:
        client = self._get_client()
        anthropic_messages = self._to_provider_messages(messages)

        try:
            response = await client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=system_prompt,
                messages=anthropic_messages,
                tools=tools,  # already in Anthropic format
            )
        except Exception as e:
            logger.error(f"[Anthropic] API error: {e}")
            raise

        return self._parse_response(response)

    def _to_provider_messages(self, messages: list[dict]) -> list[dict]:
        """Convert normalized messages to Anthropic format."""
        result = []
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            tool_calls = msg.get("tool_calls")

            if role == "user":
                result.append({"role": "user", "content": content})

            elif role == "assistant":
                if tool_calls:
                    blocks = []
                    if content:
                        blocks.append({"type": "text", "text": content})
                    for tc in tool_calls:
                        blocks.append({
                            "type": "tool_use",
                            "id": tc["id"],
                            "name": tc["name"],
                            "input": tc["input"],
                        })
                    result.append({"role": "assistant", "content": blocks})
                else:
                    result.append({"role": "assistant", "content": content or ""})

            elif role == "tool":
                # Anthropic: tool results are user messages with tool_result block
                result.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": msg["tool_call_id"],
                        "content": content,
                    }],
                })

        return result

    def _parse_response(self, response) -> LLMResponse:
        text = ""
        tool_calls = []
        for block in response.content:
            if block.type == "tool_use":
                tool_calls.append(ToolCall(
                    id=block.id,
                    name=block.name,
                    input=block.input,
                ))
            elif block.type == "text":
                text += block.text
        return LLMResponse(text=text, tool_calls=tool_calls)


# ── OpenAI-compatible Client ──────────────────────────────────────────────

class OpenAIClient(BaseLLMClient):
    """Client for OpenAI-compatible APIs (OpenAI, DeepSeek, Qwen, GLM, Kimi, etc.)."""

    def __init__(self, api_key: str, model: str, api_base: str = ""):
        super().__init__(api_key, model)
        self.api_base = api_base or None  # None lets openai SDK use its default
        self._client = None

    def _get_client(self):
        if self._client is None:
            from openai import AsyncOpenAI
            kwargs = {"api_key": self.api_key}
            if self.api_base:
                kwargs["base_url"] = self.api_base
            self._client = AsyncOpenAI(**kwargs)
        return self._client

    async def create_message(
        self, system_prompt: str, messages: list[dict], tools: list[dict]
    ) -> LLMResponse:
        client = self._get_client()
        openai_messages = self._to_provider_messages(system_prompt, messages)
        openai_tools = self._to_provider_tools(tools) if tools else None

        try:
            response = await client.chat.completions.create(
                model=self.model,
                max_tokens=2000,
                messages=openai_messages,
                tools=openai_tools,
            )
        except Exception as e:
            logger.error(f"[OpenAI] API error: {e}")
            raise

        return self._parse_response(response)

    def _to_provider_messages(self, system_prompt: str, messages: list[dict]) -> list[dict]:
        """Convert normalized messages + system prompt to OpenAI format."""
        result = [{"role": "system", "content": system_prompt}]

        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            tool_calls = msg.get("tool_calls")

            if role in ("user",):
                result.append({"role": "user", "content": content})

            elif role in ("assistant",):
                entry = {"role": "assistant", "content": content or None}
                if tool_calls:
                    entry["tool_calls"] = [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": json.dumps(tc["input"], ensure_ascii=False),
                            },
                        }
                        for tc in tool_calls
                    ]
                result.append(entry)

            elif role in ("tool",):
                result.append({
                    "role": "tool",
                    "tool_call_id": msg["tool_call_id"],
                    "content": content,
                })

        return result

    def _to_provider_tools(self, tools: list[dict]) -> list[dict]:
        """Convert canonical tool format (Anthropic input_schema) to OpenAI format."""
        result = []
        for t in tools:
            result.append({
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": t["input_schema"],  # rename key
                },
            })
        return result

    def _parse_response(self, response) -> LLMResponse:
        msg = response.choices[0].message
        text = msg.content or ""
        tool_calls = []
        if msg.tool_calls:
            for tc in msg.tool_calls:
                try:
                    arguments = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    arguments = {}
                tool_calls.append(ToolCall(
                    id=tc.id,
                    name=tc.function.name,
                    input=arguments,
                ))
        return LLMResponse(text=text, tool_calls=tool_calls)
