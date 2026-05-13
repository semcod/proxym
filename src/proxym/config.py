"""Configuration loaded from environment / .env file."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings

from proxym.utils.get_settings import get_singleton


class Settings(BaseSettings):
    """All settings with sensible defaults. Override via env vars or .env file."""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    # --- Server ---
    host: str = Field("0.0.0.0", alias="AI_PROXY_HOST")
    port: int = Field(4000, alias="AI_PROXY_PORT")
    default_proxy_url: str = Field("http://localhost:4000", alias="DEFAULT_PROXY_URL")
    default_api_key: str = Field("sk-proxy-local-dev", alias="DEFAULT_API_KEY")
    master_key: str = Field("sk-proxy-local-dev", alias="AI_PROXY_MASTER_KEY")
    log_level: str = Field("info", alias="AI_PROXY_LOG_LEVEL")

    # --- Redis ---
    redis_url: str = Field("redis://localhost:6379/0", alias="REDIS_URL")

    # --- Provider keys ---
    anthropic_api_key: str = Field("", alias="ANTHROPIC_API_KEY")
    openai_api_key: str = Field("", alias="OPENAI_API_KEY")
    openrouter_api_key: str = Field("", alias="OPENROUTER_API_KEY")
    google_ai_key: str = Field("", alias="GOOGLE_AI_KEY")
    deepseek_api_key: str = Field("", alias="DEEPSEEK_API_KEY")
    groq_api_key: str = Field("", alias="GROQ_API_KEY")
    together_api_key: str = Field("", alias="TOGETHER_API_KEY")
    mistral_api_key: str = Field("", alias="MISTRAL_API_KEY")
    fireworks_api_key: str = Field("", alias="FIREWORKS_API_KEY")
    cerebras_api_key: str = Field("", alias="CEREBRAS_API_KEY")

    # --- Local Ollama ---
    ollama_base_url: str = Field("http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_secondary_url: str = Field("", alias="OLLAMA_SECONDARY_URL")

    # --- Configurable LLM Models per Provider ---
    anthropic_cheap_model: str = Field(
        "anthropic/claude-3-5-haiku-20241022", alias="PROXYM_ANTHROPIC_CHEAP_MODEL"
    )
    anthropic_balanced_model: str = Field(
        "anthropic/claude-3-5-sonnet-20241022", alias="PROXYM_ANTHROPIC_BALANCED_MODEL"
    )
    anthropic_premium_model: str = Field(
        "anthropic/claude-3-opus-20240229", alias="PROXYM_ANTHROPIC_PREMIUM_MODEL"
    )

    openrouter_cheap_model: str = Field(
        "openrouter/nvidia/nemotron-3-nano-30b-a3b:free", alias="PROXYM_OPENROUTER_CHEAP_MODEL"
    )
    openrouter_balanced_model: str = Field(
        "openrouter/mistralai/mistral-7b-instruct-v0.1", alias="PROXYM_OPENROUTER_BALANCED_MODEL"
    )
    openrouter_premium_model: str = Field(
        "openrouter/anthropic/claude-3.5-sonnet", alias="PROXYM_OPENROUTER_PREMIUM_MODEL"
    )

    openai_cheap_model: str = Field("openai/gpt-5.4-mini", alias="PROXYM_OPENAI_CHEAP_MODEL")
    openai_balanced_model: str = Field("openai/gpt-4o", alias="PROXYM_OPENAI_BALANCED_MODEL")
    openai_premium_model: str = Field("openai/gpt-4-turbo", alias="PROXYM_OPENAI_PREMIUM_MODEL")

    google_cheap_model: str = Field("google/gemini-2.5-flash", alias="PROXYM_GOOGLE_CHEAP_MODEL")
    google_balanced_model: str = Field(
        "google/gemini-1.5-pro", alias="PROXYM_GOOGLE_BALANCED_MODEL"
    )
    google_premium_model: str = Field("google/gemini-2.5-pro", alias="PROXYM_GOOGLE_PREMIUM_MODEL")

    deepseek_cheap_model: str = Field("deepseek/deepseek-chat", alias="PROXYM_DEEPSEEK_CHEAP_MODEL")
    deepseek_balanced_model: str = Field(
        "deepseek/deepseek-reasoning", alias="PROXYM_DEEPSEEK_BALANCED_MODEL"
    )

    groq_cheap_model: str = Field("groq/llama-3.1-8b-instant", alias="PROXYM_GROQ_CHEAP_MODEL")
    groq_balanced_model: str = Field(
        "groq/llama-3.1-70b-versatile", alias="PROXYM_GROQ_BALANCED_MODEL"
    )

    mistral_cheap_model: str = Field(
        "mistral/mistral-7b-instruct-v0.1", alias="PROXYM_MISTRAL_CHEAP_MODEL"
    )
    mistral_balanced_model: str = Field(
        "mistral/mistral-large-2402", alias="PROXYM_MISTRAL_BALANCED_MODEL"
    )

    # --- Delta context buffer ---
    watch_dir: str = Field("./project", alias="WATCH_DIR")
    max_context_tokens: int = Field(120_000, alias="MAX_CONTEXT_TOKENS")
    delta_threshold: float = Field(0.15, alias="DELTA_THRESHOLD")

    # --- Budget ---
    monthly_budget_usd: float = Field(60.0, alias="MONTHLY_BUDGET_USD")
    daily_budget_usd: float = Field(5.0, alias="DAILY_BUDGET_USD")
    max_request_cost_usd: float = Field(2.0, alias="MAX_REQUEST_COST_USD")

    # --- VM / CloneBox ---
    projects_root: str = Field("~/github", alias="PROJECTS_ROOT")
    profiles_dir: str = Field("~/.config/proxym/profiles", alias="PROFILES_DIR")

    # --- Default Models (direct registry IDs, no aliases) ---
    default_model: str = Field(
        "google/gemini-3-flash-preview",
        alias="PROXYM_DEFAULT_MODEL",
    )
    fallback_model: str = Field(
        "google/gemini-2.5-flash",
        alias="PROXYM_FALLBACK_MODEL",
    )
    local_model: str = Field(
        "ollama/qwen2.5-coder-7b",
        alias="PROXYM_LOCAL_MODEL",
    )

    # --- Model Aliases (from .env) ---
    alias_cheap: str = Field("", alias="PROXYM_ALIAS_CHEAP")
    alias_balanced: str = Field("", alias="PROXYM_ALIAS_BALANCED")
    alias_premium: str = Field("", alias="PROXYM_ALIAS_PREMIUM")
    alias_free: str = Field("", alias="PROXYM_ALIAS_FREE")
    alias_smart: str = Field("", alias="PROXYM_ALIAS_SMART")
    alias_local: str = Field("", alias="PROXYM_ALIAS_LOCAL")

    # --- Dashboard & Client Configuration ---
    dashboard_api_url: str = Field("http://localhost:4000", alias="DASHBOARD_API_URL")

    # --- VS Code Web ---
    vscode_enabled: bool = Field(False, alias="VSCODE_ENABLED")
    vscode_port: int = Field(8080, alias="VSCODE_PORT")
    vscode_password: str = Field("proxym-vscode", alias="VSCODE_PASSWORD")
    vscode_project_path: str = Field("./", alias="VSCODE_PROJECT_PATH")
    vscode_workspace_name: str = Field("proxym", alias="VSCODE_WORKSPACE_NAME")

    # --- Observability ---
    log_buffer_size: int = Field(1000, alias="PROXYM_LOG_BUFFER_SIZE")
    watchdog_enabled: bool = Field(True, alias="PROXYM_WATCHDOG_ENABLED")
    watchdog_interval: int = Field(60, alias="PROXYM_WATCHDOG_INTERVAL")

    # --- Self-healing ---
    repair_enabled: bool = Field(False, alias="PROXYM_REPAIR_ENABLED")
    repair_mode: str = Field("suggest", alias="PROXYM_REPAIR_MODE")
    repair_api_key: str = Field("", alias="PROXYM_REPAIR_API_KEY")
    repair_model: str = Field("google/gemini-2.5-flash", alias="PROXYM_REPAIR_MODEL")
    repair_budget_daily: float = Field(2.0, alias="PROXYM_REPAIR_BUDGET_DAILY")

    # --- Tools ---
    tools_available: str = Field("", alias="PROXYM_TOOLS_AVAILABLE")
    tool_providers: dict[str, str] = Field(
        default_factory=lambda: {
            "aider": "openrouter",
            "claude-code": "anthropic",
            "windsurf": "openrouter",
            "cursor": "openrouter",
            "vscode": "openrouter",
            "roo-code": "openrouter",
            "cline": "openrouter",
            "browser": "openrouter",
        },
        alias="PROXYM_TOOL_PROVIDERS",
    )

    # --- Development ---
    dev_port: int = Field(4001, alias="DEV_PORT")
    debug: bool = Field(False, alias="DEBUG")
    hot_reload: bool = Field(False, alias="HOT_RELOAD")

    def available_providers(self) -> dict[str, str]:
        """Return mapping of provider name → api key for configured providers."""
        providers = {}
        key_map = {
            "anthropic": self.anthropic_api_key,
            "openai": self.openai_api_key,
            "openrouter": self.openrouter_api_key,
            "google": self.google_ai_key,
            "deepseek": self.deepseek_api_key,
            "groq": self.groq_api_key,
            "together": self.together_api_key,
            "mistral": self.mistral_api_key,
            "fireworks": self.fireworks_api_key,
            "cerebras": self.cerebras_api_key,
        }
        for name, key in key_map.items():
            if key:
                providers[name] = key
        # Ollama is always available (local)
        providers["ollama"] = "ollama"
        return providers

    def validate_api_key(self, provider: str, api_key: str) -> bool:
        """Validate if API key format is correct for provider."""
        if not api_key or not api_key.strip():
            return False

        if provider == "anthropic":
            return api_key.startswith("sk-ant-api03-")
        elif provider == "openrouter":
            return api_key.startswith("sk-or-v1-")
        elif provider == "openai":
            return api_key.startswith("sk-")
        elif provider == "google":
            return api_key.startswith("AIzaSy") or api_key.startswith("AIza")
        elif provider == "deepseek":
            return api_key.startswith("sk-")
        elif provider == "groq":
            return api_key.startswith("gsk_")
        elif provider == "mistral":
            return api_key.startswith("MI")
        else:
            return bool(api_key.strip())

    def get_best_available_model(self, preferred_alias: str = "cheap") -> str:
        """Get the best available model with intelligent fallback.

        Priority:
        1. User-defined alias from .env (if exists)
        2. llx model selection
        3. Default fallback model
        """
        # Get user preference
        user_alias = getattr(self, f"alias_{preferred_alias}", "")
        if user_alias:
            return user_alias

        # Use llx for model selection
        try:
            from proxym.providers._bridge import get_best_available_model as llx_get_best

            return llx_get_best(preferred_alias)
        except Exception:
            # Fallback to default
            return "claude-sonnet-4-20250514"

        # Fallback to configured providers based on availability and key validation
        # (This code is kept for backward compatibility but llx should handle model selection)
        if self.anthropic_api_key and self.validate_api_key("anthropic", self.anthropic_api_key):
            if preferred_alias == "cheap":
                return self.anthropic_cheap_model
            elif preferred_alias == "premium":
                return self.anthropic_premium_model
            else:
                return self.anthropic_balanced_model
        elif self.openrouter_api_key and self.validate_api_key(
            "openrouter", self.openrouter_api_key
        ):
            # Use cheaper OpenRouter models instead of expensive Anthropic
            if preferred_alias == "cheap":
                return self.openrouter_cheap_model
            elif preferred_alias == "premium":
                return self.openrouter_premium_model
            else:
                return self.openrouter_balanced_model
        elif self.openai_api_key and self.validate_api_key("openai", self.openai_api_key):
            if preferred_alias == "cheap":
                return self.openai_cheap_model
            elif preferred_alias == "premium":
                return self.openai_premium_model
            else:
                return self.openai_balanced_model
        elif self.google_ai_key and self.validate_api_key("google", self.google_ai_key):
            if preferred_alias == "cheap":
                return self.google_cheap_model
            elif preferred_alias == "premium":
                return self.google_premium_model
            else:
                return self.google_balanced_model
        elif self.deepseek_api_key and self.validate_api_key("deepseek", self.deepseek_api_key):
            if preferred_alias == "cheap":
                return self.deepseek_cheap_model
            else:
                return self.deepseek_balanced_model
        elif self.groq_api_key and self.validate_api_key("groq", self.groq_api_key):
            if preferred_alias == "cheap":
                return self.groq_cheap_model
            else:
                return self.groq_balanced_model
        else:
            # Final fallback to local or default
            return self.local_model or self.fallback_model

    def resolve_model_alias(self, model_str: str) -> str:
        """Resolve a model string to a litellm model name.

        Tries in order:
        1. Direct registry lookup (by ID / litellm_model / partial match)
        2. Backward-compatible alias mapping (cheap/balanced/smart/…)
        3. Return original string as-is

        Args:
            model_str: Model registry ID (e.g. "google/gemini-3-flash-preview"),
                       litellm name, or legacy alias

        Returns:
            The litellm_model string, or the original string if not found
        """
        from proxym.providers import resolve_model as _resolve

        # 1. Direct registry lookup
        spec = _resolve(model_str)
        if spec:
            return spec.litellm_model
        # 2. Backward-compatible alias → registry ID → litellm_model
        alias_target = self.model_aliases.get(model_str)
        if alias_target:
            spec = _resolve(alias_target)
            if spec:
                return spec.litellm_model
        return model_str

    @property
    def model_aliases(self) -> dict[str, str]:
        """Backward-compatible alias dict with intelligent fallback.

        Maps old alias names to actual models, prioritizing:
        1. User-defined aliases from .env
        2. Best available provider based on API keys
        3. Local models as final fallback
        """
        return {
            "cheap": self.alias_cheap or self.get_best_available_model("cheap"),
            "balanced": self.alias_balanced or self.get_best_available_model("balanced"),
            "smart": self.alias_smart or self.get_best_available_model("balanced"),
            "premium": self.alias_premium or self.get_best_available_model("premium"),
            "free": self.alias_free or self.get_best_available_model("cheap"),
            "local": self.alias_local or self.local_model,
        }


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    _settings = get_singleton(_settings, Settings)
    return _settings
