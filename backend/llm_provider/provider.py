import logging
import re
import time
import json
from typing import Any, Dict, Optional

from backend.config import (
    LLM_PROVIDER,
    LLM_RETRIES,
    LLM_TEMPERATURE,
    LLM_TIMEOUT_SECONDS,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_FALLBACK_MODELS,
    OPENAI_MODEL,
)

logger = logging.getLogger(__name__)

class BaseAdapter:
    """Base class for all LLM providers."""
    def __init__(self):
        self.api_key = OPENAI_API_KEY
        self.base_url = OPENAI_BASE_URL
        self.model = OPENAI_MODEL
        self.fallback_models = OPENAI_FALLBACK_MODELS
        self.model_sequence = [self.model, *[m for m in self.fallback_models if m != self.model]]
        
        if not self.api_key and LLM_PROVIDER != "ollama":
            logger.warning("API key not set — LLMProvider running in fallback mode.")
            self.client = None
        else:
            try:
                from openai import OpenAI
                client_kwargs = {
                    "api_key": self.api_key or "ollama", # Ollama just needs a dummy key
                    "max_retries": 0,
                    "timeout": LLM_TIMEOUT_SECONDS,
                }
                if self.base_url:
                    client_kwargs["base_url"] = self.base_url
                self.client = OpenAI(**client_kwargs)
            except ImportError:
                logger.error("OpenAI SDK not installed.")
                self.client = None

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 8192,
        temperature: Optional[float] = None,
        retries: Optional[int] = None,
        schema: Optional[Dict[str, type]] = None,
        smaller_user_prompt: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        
        if not self.client:
            return None

        retry_count = LLM_RETRIES if retries is None else retries
        temp = LLM_TEMPERATURE if temperature is None else temperature

        for model in self.model_sequence:
            prompts = [user_prompt]
            if smaller_user_prompt:
                prompts.append(smaller_user_prompt)

            for prompt_index, active_prompt in enumerate(prompts):
                for attempt in range(retry_count + 1):
                    try:
                        response = self.client.chat.completions.create(
                            model=model,
                            messages=[
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": active_prompt},
                            ],
                            response_format={"type": "json_object"},
                            temperature=temp,
                            max_tokens=max_tokens,
                        )

                        raw = response.choices[0].message.content or ""
                        parsed = self._parse_json_robust(raw, schema)

                        if parsed is not None:
                            if model != self.model:
                                logger.info(f"LLM request recovered with fallback model: {model}")
                            return parsed

                        logger.warning(
                            "Invalid JSON response from model %s on attempt %s. Raw length: %s",
                            model, attempt + 1, len(raw)
                        )
                        logger.debug(f"Failed output: {raw[:500]}")
                    except Exception as e:
                        logger.warning(f"LLM API call failed for model {model} on attempt {attempt + 1}: {e}")
                        if self._is_rate_limit_error(e):
                            break

                    if attempt < retry_count:
                        time.sleep(2 ** attempt)

                if prompt_index == 0 and smaller_user_prompt:
                    logger.info(f"Retrying model {model} with smaller prompt.")
                
        return None

    def generate_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 2048, temperature: Optional[float] = None, retries: Optional[int] = None) -> Optional[str]:
        if not self.client:
            return None

        retry_count = LLM_RETRIES if retries is None else retries
        temp = LLM_TEMPERATURE if temperature is None else temperature

        for model in self.model_sequence:
            for attempt in range(retry_count + 1):
                try:
                    response = self.client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=temp,
                        max_tokens=max_tokens,
                    )
                    return response.choices[0].message.content or ""
                except Exception as e:
                    logger.warning(f"LLM text call failed for model {model} on attempt {attempt + 1}: {e}")
                    if self._is_rate_limit_error(e):
                        break
                    if attempt < retry_count:
                        time.sleep(2 ** attempt)
        return None

    def _parse_json_robust(self, raw: str, schema: Optional[Dict[str, type]] = None) -> Optional[Dict[str, Any]]:
        if not raw or not raw.strip():
            return None

        def normalize_keys(obj):
            if isinstance(obj, dict):
                return {k.lower(): normalize_keys(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [normalize_keys(v) for v in obj]
            return obj

        parsed = None

        # Strategy 1: direct parse
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            pass

        if parsed is None:
            # Strategy 2: strip markdown fences
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.MULTILINE)
            try:
                parsed = json.loads(cleaned)
            except json.JSONDecodeError:
                pass

            if parsed is None:
                # Strategy 3: extract balanced json object
                candidate = self._extract_balanced_json_object(cleaned)
                if candidate:
                    try:
                        parsed = json.loads(candidate)
                    except json.JSONDecodeError:
                        repaired = self._repair_common_json_issues(candidate)
                        try:
                            parsed = json.loads(repaired)
                        except json.JSONDecodeError:
                            pass
                            
        if parsed is not None:
            if isinstance(parsed, list):
                parsed = {"insights": parsed, "chunk_summary": "Auto-recovered list output.", "highlights": parsed, "session_summary": "Auto-recovered list output."}
            
            normalized = normalize_keys(parsed)
            return self._validate_and_fill_schema(normalized, schema)
            
        return None

    def _extract_balanced_json_object(self, text: str) -> Optional[str]:
        start = text.find("{")
        if start == -1:
            return None
        depth = 0
        in_string = False
        escaped = False
        for index, char in enumerate(text[start:], start=start):
            if escaped:
                escaped = False
                continue
            if char == "\\" and in_string:
                escaped = True
                continue
            if char == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return text[start:index + 1]
        return None

    def _repair_common_json_issues(self, text: str) -> str:
        repaired = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
        repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
        return repaired

    def _validate_and_fill_schema(self, parsed: Dict[str, Any], schema: Optional[Dict[str, type]]) -> Dict[str, Any]:
        """Validates schema but intercepts missing keys and injects defaults to prevent total failure."""
        if not schema:
            return parsed
            
        for key, expected_type in schema.items():
            key_lower = key.lower()
            if key_lower not in parsed:
                logger.warning(f"Schema key '{key_lower}' missing. Injecting default.")
                parsed[key_lower] = [] if expected_type is list else ""
            elif not isinstance(parsed[key_lower], expected_type):
                logger.warning(f"Schema key '{key_lower}' wrong type. Expected {expected_type}.")
                # Don't fail completely, try to cast or just replace
                parsed[key_lower] = [] if expected_type is list else str(parsed[key_lower])
                
        return parsed

    def _is_rate_limit_error(self, error: Exception) -> bool:
        text = str(error).lower()
        return any(phrase in text for phrase in [
            "429", "rate limit", "rate-limited", "quota exceeded", "resource exhausted"
        ])

class OllamaAdapter(BaseAdapter):
    """Specific overrides for local Ollama models (e.g. qwen3:4b) to enforce strict JSON."""
    def generate_json(self, system_prompt: str, user_prompt: str, **kwargs) -> Optional[Dict[str, Any]]:
        # Inject strict JSON enforcement for local models
        strict_instructions = (
            "\n\nCRITICAL SYSTEM DIRECTIVE: You MUST output ONLY raw, valid JSON. "
            "Do NOT wrap the output in markdown code blocks (e.g. ```json). "
            "Do NOT provide any conversational text, introductions, or explanations. "
            "Output exactly the JSON object requested."
        )
        enforced_system_prompt = system_prompt + strict_instructions
        return super().generate_json(enforced_system_prompt, user_prompt, **kwargs)

class OpenAIAdapter(BaseAdapter):
    """Default adapter for OpenAI/OpenRouter/Gemini."""
    pass

# ── Factory ───────────────────────────────────────────────────────────────────

def get_provider() -> BaseAdapter:
    if LLM_PROVIDER == "ollama":
        logger.info("Initializing Ollama Provider Adapter")
        return OllamaAdapter()
    else:
        logger.info(f"Initializing {LLM_PROVIDER} Provider Adapter")
        return OpenAIAdapter()

provider = get_provider()
