"""LLM client bezpośrednio przez bibliotekę."""

from __future__ import annotations

from typing import Any

import litellm

from proxym.config import get_settings
from proxym.providers import resolve_model


class LLMClient:
    """Klient LLM bezpośrednio bez serwera proxy.
    
    Przykład:
        >>> llm = LLMClient(model="cheap")
        >>> response = llm.chat("Napisz funkcję hello() w Pythonie")
        >>> print(response.content)
        
        >>> # Z historią konwersacji
        >>> messages = [
        ...     {"role": "system", "content": "Jesteś programistą Python"},
        ...     {"role": "user", "content": "Napisz testy"},
        ... ]
        >>> response = llm.complete(messages)
    """
    
    def __init__(self, model: str = "cheap"):
        """Inicjalizacja klienta.
        
        Args:
            model: Nazwa modelu lub alias (cheap, balanced, premium, local)
        """
        self.model = model
        self.settings = get_settings()
    
    def _resolve_model(self, model: str | None = None) -> str:
        """Rozwiąż alias modelu na pełną nazwę litellm."""
        m = model or self.model
        
        # Aliasy tierów
        tier_aliases = {
            "cheap": "openrouter/google/gemini-2.5-flash",
            "balanced": "openrouter/google/gemini-2.5-flash",
            "premium": "anthropic/claude-3-opus-20240229",
            "free": "openrouter/google/gemini-2.5-flash",
            "local": "ollama/qwen2.5-coder-7b",
        }
        
        if m in tier_aliases:
            m = tier_aliases[m]
        
        # Spróbuj rozwiązać przez proxym providers
        try:
            spec = resolve_model(m)
            if spec:
                return spec.litellm_model
        except Exception:
            pass
        
        return m
    
    def _get_api_key(self, model: str) -> str | None:
        """Pobierz klucz API dla providera."""
        if "openrouter" in model:
            return self.settings.openrouter_api_key
        elif "anthropic" in model or "claude" in model:
            return self.settings.anthropic_api_key
        elif "openai" in model:
            return self.settings.openai_api_key
        elif "google" in model or "gemini" in model:
            return self.settings.google_ai_key
        return None
    
    def chat(
        self,
        message: str,
        system: str | None = None,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> "LLMResponse":
        """Prosty chat z LLM.
        
        Args:
            message: Wiadomość użytkownika
            system: Opcjonalny system prompt
            model: Model (domyślnie z konstruktora)
            temperature: Temperatura (0-1)
            max_tokens: Maksymalna liczba tokenów
            
        Returns:
            LLMResponse z polami content, model, tokens
        """
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": message})
        
        return self.complete(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    
    def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> "LLMResponse":
        """Wyślij zapytanie completion do LLM.
        
        Args:
            messages: Lista wiadomości (role, content)
            model: Model do użycia
            temperature: Temperatura
            max_tokens: Max tokenów
            **kwargs: Dodatkowe parametry dla litellm
            
        Returns:
            LLMResponse
        """
        resolved_model = self._resolve_model(model)
        api_key = self._get_api_key(resolved_model)
        
        params = {
            "model": resolved_model,
            "messages": messages,
            "temperature": temperature,
            **kwargs,
        }
        
        if max_tokens:
            params["max_tokens"] = max_tokens
        if api_key:
            params["api_key"] = api_key
        
        response = litellm.completion(**params)
        
        return LLMResponse(
            content=response.choices[0].message.content,
            model=resolved_model,
            input_tokens=response.usage.prompt_tokens if response.usage else 0,
            output_tokens=response.usage.completion_tokens if response.usage else 0,
            raw_response=response,
        )
    
    def stream(
        self,
        message: str,
        model: str | None = None,
        temperature: float = 0.7,
        **kwargs: Any,
    ):
        """Streamuj odpowiedź z LLM.
        
        Yields:
            Fragmenty odpowiedzi jako string
        """
        resolved_model = self._resolve_model(model)
        api_key = self._get_api_key(resolved_model)
        
        params = {
            "model": resolved_model,
            "messages": [{"role": "user", "content": message}],
            "temperature": temperature,
            "stream": True,
            **kwargs,
        }
        
        if api_key:
            params["api_key"] = api_key
        
        for chunk in litellm.completion(**params):
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


class LLMResponse:
    """Odpowiedź od LLM."""
    
    def __init__(
        self,
        content: str,
        model: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
        raw_response: Any = None,
    ):
        self.content = content
        self.model = model
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.raw_response = raw_response
    
    def __str__(self) -> str:
        return self.content
    
    def __repr__(self) -> str:
        return f"LLMResponse(model={self.model}, tokens={self.input_tokens}+{self.output_tokens})"
