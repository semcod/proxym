"""Diagnostic checks: LLM provider configuration and model aliases."""

from __future__ import annotations

from typing import Any

from proxym.config import get_settings


async def check_providers_config() -> dict[str, Any]:
    """Check which LLM providers are configured with API keys."""
    settings = get_settings()
    providers = settings.available_providers()

    provider_details = []
    for name, key in providers.items():
        provider_details.append(
            {
                "name": name,
                "has_key": bool(key) and key != "ollama",
                "is_local": name == "ollama",
                "key_prefix": key[:8] + "..." if key and key != "ollama" and len(key) > 8 else None,
            }
        )

    # Check all registry models against available providers.
    # OpenRouter acts as a universal gateway — if configured, it can serve
    # models from anthropic, google, openai, deepseek, mistral, etc.
    from proxym.providers import filter_models

    has_openrouter = "openrouter" in providers
    model_status = []

    # Get models from llx
    try:
        from proxym.providers._bridge import LLX_AVAILABLE

        if LLX_AVAILABLE:
            all_models = filter_models()
            for model in all_models:
                model_id = model["model_id"]
                provider = model["provider"]
                # Model is available if its direct provider is configured OR if openrouter
                # is configured (openrouter can proxy anthropic, google, openai, etc.)
                available = provider in providers or (has_openrouter and provider != "ollama")
                model_status.append(
                    {
                        "model_id": model_id,
                        "model": model_id,
                        "provider": provider,
                        "display_name": model_id,
                        "params_b": 0,  # llx handles this internally
                        "is_local": provider == "ollama",
                        "is_free": False,  # llx handles this internally
                        "input_cost": 0,  # llx handles this internally
                        "output_cost": 0,  # llx handles this internally
                        "available": available,
                        "via_openrouter": available
                        and provider not in providers
                        and has_openrouter,
                    }
                )
    except Exception:
        # Fallback - no models available
        pass

    return {
        "service": "providers",
        "total_providers": len(providers),
        "providers": provider_details,
        "models": model_status,
        "default_model": settings.default_model,
        "fallback_model": settings.fallback_model,
        "local_model": settings.local_model,
        "all_models_available": all(m["available"] for m in model_status),
        "details": {},
    }
