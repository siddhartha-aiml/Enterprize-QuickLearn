import json
import logging
import time
from typing import Any, Literal, Optional, TypeVar

import psycopg
from psycopg.rows import dict_row
from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)

LLMProvider = Literal["claude", "openai", "gemini"]
EmbeddingProvider = Literal["auto", "local", "openai", "gemini"]
VALID_PROVIDERS: tuple[str, ...] = ("claude", "openai", "gemini")
VALID_EMBEDDING_PROVIDERS: tuple[str, ...] = ("auto", "local", "openai", "gemini")

TModel = TypeVar("TModel", bound=BaseModel)

PROVIDER_CATALOG: dict[str, dict[str, Any]] = {
    "claude": {
        "id": "claude",
        "label": "Claude (Anthropic)",
        "short_label": "Claude",
        "description": "Anthropic Messages API with strict tool-use structured outputs.",
        "env_var": "ANTHROPIC_API_KEY",
        "default_model": "claude-sonnet-5-5",
        "models": [
            {
                "id": "claude-sonnet-5-5",
                "label": "Claude Sonnet 5.5",
                "note": "Recommended · Best balance of speed & intelligence",
            },
            {
                "id": "claude-haiku-5-5",
                "label": "Claude Haiku 5.5",
                "note": "Fastest & most cost-effective",
            },
            {
                "id": "claude-opus-5-5",
                "label": "Claude Opus 5.5",
                "note": "Deep technical reasoning & complex knowledge work",
            },
            {
                "id": "claude-fable-5-2",
                "label": "Claude Fable 5.2",
                "note": "Frontier reasoning for demanding synthesis",
            },
            {
                "id": "claude-sonnet-4-6",
                "label": "Claude Sonnet 4.6",
                "note": "Previous-gen Sonnet",
            },
            {
                "id": "claude-sonnet-4-5",
                "label": "Claude Sonnet 4.5",
                "note": "Claude 4.5 Sonnet",
            },
            {
                "id": "claude-haiku-4-5",
                "label": "Claude Haiku 4.5",
                "note": "Claude 4.5 Haiku",
            },
        ],
    },
    "openai": {
        "id": "openai",
        "label": "OpenAI",
        "short_label": "OpenAI",
        "description": "OpenAI Chat Completions API with strict Pydantic Structured Outputs.",
        "env_var": "OPENAI_API_KEY",
        "default_model": "gpt-4.1",
        "models": [
            {
                "id": "gpt-4.1",
                "label": "GPT-4.1",
                "note": "Fast, crisp instruction-following & structured output",
            },
            {
                "id": "gpt-4.1-mini",
                "label": "GPT-4.1 mini",
                "note": "Fast & cost-efficient",
            },
            {
                "id": "gpt-5",
                "label": "GPT-5",
                "note": "Flagship reasoning model",
            },
            {
                "id": "gpt-5-mini",
                "label": "GPT-5 mini",
                "note": "Compact reasoning model",
            },
            {
                "id": "gpt-4o",
                "label": "GPT-4o",
                "note": "Multimodal workhorse",
            },
            {
                "id": "gpt-4o-mini",
                "label": "GPT-4o mini",
                "note": "Lightweight & economical",
            },
        ],
    },
    "gemini": {
        "id": "gemini",
        "label": "Gemini (Google)",
        "short_label": "Gemini",
        "description": "Google GenAI SDK with native JSON Schema response output.",
        "env_var": "GEMINI_API_KEY",
        "default_model": "gemini-2.5-flash",
        "models": [
            {
                "id": "gemini-2.5-flash",
                "label": "Gemini 2.5 Flash",
                "note": "Fast, low-cost structured generation",
            },
            {
                "id": "gemini-2.5-pro",
                "label": "Gemini 2.5 Pro",
                "note": "Higher intelligence for deep technical synthesis",
            },
        ],
    },
}

SETTINGS_DB_KEY = "llm_config"


def _mask_key(key: str) -> Optional[str]:
    clean = (key or "").strip()
    if not clean:
        return None
    if len(clean) <= 8:
        return "••••" + clean[-2:]
    prefix = clean[:6] if clean.startswith("sk-") else clean[:4]
    return f"{prefix}••••{clean[-4:]}"


def _load_db_override() -> dict[str, Any]:
    try:
        with psycopg.connect(settings.psycopg_dsn, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT value FROM app_settings WHERE key = %s",
                    (SETTINGS_DB_KEY,),
                )
                row = cur.fetchone()
                if row and isinstance(row.get("value"), dict):
                    return dict(row["value"])
    except Exception as exc:
        logger.debug("Could not load llm_config from app_settings (using .env defaults): %s", exc)
    return {}


def _save_db_override(data: dict[str, Any]) -> None:
    with psycopg.connect(settings.psycopg_dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS app_settings (
                    key VARCHAR(64) PRIMARY KEY,
                    value JSONB NOT NULL DEFAULT '{}'::jsonb,
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                )
                """
            )
            cur.execute(
                """
                INSERT INTO app_settings (key, value, updated_at)
                VALUES (%s, %s::jsonb, NOW())
                ON CONFLICT (key) DO UPDATE SET
                    value = EXCLUDED.value,
                    updated_at = NOW()
                """,
                (SETTINGS_DB_KEY, json.dumps(data)),
            )
        conn.commit()


def _env_api_keys() -> dict[str, str]:
    return {
        "claude": settings.effective_anthropic_key,
        "openai": (settings.openai_api_key or "").strip(),
        "gemini": (settings.gemini_api_key or "").strip(),
    }


def _env_models() -> dict[str, str]:
    return {
        "claude": (settings.claude_model or "claude-sonnet-5-5").strip(),
        "openai": (settings.openai_model or "gpt-4.1").strip(),
        "gemini": (settings.gemini_model or "gemini-2.5-flash").strip(),
    }


def get_effective_llm_config() -> dict[str, Any]:
    """Merges .env defaults with any persisted runtime overrides in Postgres app_settings."""
    db_cfg = _load_db_override()
    env_keys = _env_api_keys()
    env_models = _env_models()

    raw_provider = str(db_cfg.get("active_provider") or settings.llm_provider or "claude").strip().lower()
    active_provider = raw_provider if raw_provider in VALID_PROVIDERS else "claude"

    raw_embed = str(db_cfg.get("embedding_provider") or settings.embedding_provider or "auto").strip().lower()
    embedding_provider = raw_embed if raw_embed in VALID_EMBEDDING_PROVIDERS else "auto"

    db_models = db_cfg.get("models") if isinstance(db_cfg.get("models"), dict) else {}
    db_keys = db_cfg.get("api_keys") if isinstance(db_cfg.get("api_keys"), dict) else {}

    models: dict[str, str] = {}
    api_keys: dict[str, str] = {}
    key_sources: dict[str, str] = {}

    for p in VALID_PROVIDERS:
        models[p] = str(db_models.get(p) or env_models[p] or PROVIDER_CATALOG[p]["default_model"]).strip()
        ui_key = str(db_keys.get(p) or "").strip()
        if ui_key:
            api_keys[p] = ui_key
            key_sources[p] = "ui"
        elif env_keys[p]:
            api_keys[p] = env_keys[p]
            key_sources[p] = "env"
        else:
            api_keys[p] = ""
            key_sources[p] = "none"

    return {
        "active_provider": active_provider,
        "active_model": models[active_provider],
        "embedding_provider": embedding_provider,
        "models": models,
        "api_keys": api_keys,
        "key_sources": key_sources,
    }


def resolve_embedding_backend(cfg: Optional[dict[str, Any]] = None) -> Literal["openai", "gemini", "local"]:
    eff = cfg or get_effective_llm_config()
    pref = eff["embedding_provider"]
    keys = eff["api_keys"]

    if pref == "local":
        return "local"
    if pref == "openai":
        return "openai" if keys.get("openai") else "local"
    if pref == "gemini":
        return "gemini" if keys.get("gemini") else "local"

    # auto mode: prefer the active provider if it supports native embeddings, else any configured embedder, else local
    active = eff["active_provider"]
    if active == "openai" and keys.get("openai"):
        return "openai"
    if active == "gemini" and keys.get("gemini"):
        return "gemini"
    if keys.get("openai"):
        return "openai"
    if keys.get("gemini"):
        return "gemini"
    return "local"


def is_provider_configured(provider: Optional[str] = None) -> bool:
    eff = get_effective_llm_config()
    target = (provider or eff["active_provider"]).strip().lower()
    return bool(eff["api_keys"].get(target))


def get_public_llm_config() -> dict[str, Any]:
    """Returns safe, API-key-masked LLM configuration for UI display and health checks."""
    eff = get_effective_llm_config()
    active_p = eff["active_provider"]
    providers_out: dict[str, dict[str, Any]] = {}

    for p in VALID_PROVIDERS:
        cat = PROVIDER_CATALOG[p]
        key = eff["api_keys"][p]
        providers_out[p] = {
            "id": p,
            "label": cat["label"],
            "short_label": cat["short_label"],
            "description": cat["description"],
            "env_var": cat["env_var"],
            "default_model": cat["default_model"],
            "selected_model": eff["models"][p],
            "models": cat["models"],
            "configured": bool(key),
            "key_hint": _mask_key(key),
            "key_source": eff["key_sources"][p],
        }

    return {
        "active_provider": active_p,
        "active_model": eff["active_model"],
        "active_configured": bool(eff["api_keys"][active_p]),
        "embedding_provider": eff["embedding_provider"],
        "effective_embedding_backend": resolve_embedding_backend(eff),
        "providers": providers_out,
    }


def update_llm_config(
    active_provider: Optional[str] = None,
    models: Optional[dict[str, str]] = None,
    api_keys: Optional[dict[str, str]] = None,
    clear_api_keys: Optional[list[str]] = None,
    embedding_provider: Optional[str] = None,
) -> dict[str, Any]:
    """Persists runtime LLM provider/model/key overrides in Postgres and returns public config."""
    current = _load_db_override()
    cur_models = dict(current.get("models") or {})
    cur_keys = dict(current.get("api_keys") or {})

    if active_provider is not None:
        p = active_provider.strip().lower()
        if p not in VALID_PROVIDERS:
            raise ValueError(f"Unsupported LLM provider '{active_provider}'. Allowed: {VALID_PROVIDERS}")
        current["active_provider"] = p

    if embedding_provider is not None:
        ep = embedding_provider.strip().lower()
        if ep not in VALID_EMBEDDING_PROVIDERS:
            raise ValueError(
                f"Unsupported embedding provider '{embedding_provider}'. Allowed: {VALID_EMBEDDING_PROVIDERS}"
            )
        current["embedding_provider"] = ep

    if models:
        for p, m in models.items():
            p_clean = p.strip().lower()
            m_clean = (m or "").strip()
            if p_clean in VALID_PROVIDERS and m_clean:
                cur_models[p_clean] = m_clean
        current["models"] = cur_models

    if clear_api_keys:
        for p in clear_api_keys:
            cur_keys.pop(p.strip().lower(), None)

    if api_keys:
        for p, key in api_keys.items():
            p_clean = p.strip().lower()
            k_clean = (key or "").strip()
            if p_clean in VALID_PROVIDERS and k_clean:
                cur_keys[p_clean] = k_clean
    current["api_keys"] = cur_keys

    _save_db_override(current)
    return get_public_llm_config()


def _resolve_call_params(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
) -> tuple[str, str, str]:
    eff = get_effective_llm_config()
    p = (provider or eff["active_provider"]).strip().lower()
    if p not in VALID_PROVIDERS:
        raise ValueError(f"Unsupported LLM provider '{p}'. Allowed: {VALID_PROVIDERS}")
    m = (model or eff["models"][p]).strip()
    k = (api_key if api_key is not None else eff["api_keys"][p]).strip()
    return p, m, k


def _extract_json_block(text: str) -> str:
    stripped = (text or "").strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()
    return stripped


def _call_claude_structured(
    prompt: str,
    schema_model: type[TModel],
    model: str,
    api_key: str,
    system_prompt: str,
) -> TModel:
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    tool_name = "publish_structured_output"
    schema = schema_model.model_json_schema()

    def _invoke(include_temperature: bool):
        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": 4096,
            "system": system_prompt,
            "tools": [
                {
                    "name": tool_name,
                    "description": "Return the structured dual-track carousel posts matching the required JSON schema.",
                    "input_schema": schema,
                }
            ],
            "tool_choice": {"type": "tool", "name": tool_name},
            "messages": [{"role": "user", "content": prompt}],
        }
        if include_temperature:
            kwargs["temperature"] = 0.3
        return client.messages.create(**kwargs)

    try:
        response = _invoke(include_temperature=True)
    except Exception as exc:
        # Some Claude reasoning/thinking configurations reject explicit temperature
        if "temperature" in str(exc).lower():
            response = _invoke(include_temperature=False)
        else:
            raise

    for block in response.content:
        if getattr(block, "type", None) == "tool_use" and getattr(block, "name", None) == tool_name:
            return schema_model.model_validate(block.input)

    # Fallback if text JSON was returned instead of tool_use
    text_parts = [getattr(b, "text", "") for b in response.content if getattr(b, "type", None) == "text"]
    raw_json = _extract_json_block("\n".join(text_parts))
    if not raw_json:
        raise RuntimeError(f"Claude ({model}) returned no structured tool output.")
    return schema_model.model_validate_json(raw_json)


def _call_openai_structured(
    prompt: str,
    schema_model: type[TModel],
    model: str,
    api_key: str,
    system_prompt: str,
) -> TModel:
    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    is_reasoning = model.startswith(("o1", "o3", "o4", "gpt-5")) and "chat" not in model
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "response_format": schema_model,
    }
    if not is_reasoning:
        kwargs["temperature"] = 0.3

    completion = client.beta.chat.completions.parse(**kwargs)
    message = completion.choices[0].message
    if message.parsed is not None:
        return message.parsed
    if getattr(message, "refusal", None):
        raise RuntimeError(f"OpenAI ({model}) refused structured output: {message.refusal}")
    if message.content:
        return schema_model.model_validate_json(_extract_json_block(message.content))
    raise RuntimeError(f"OpenAI ({model}) returned an empty structured response.")


def _call_gemini_structured(
    prompt: str,
    schema_model: type[TModel],
    model: str,
    api_key: str,
    system_prompt: str,
) -> TModel:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            response_schema=schema_model,
            temperature=0.3,
        ),
    )
    return schema_model.model_validate_json(response.text)


def generate_structured_output(
    prompt: str,
    schema_model: type[TModel],
    system_prompt: str = "You are the chief technical editor for Quarks Pulse.",
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> tuple[TModel, str]:
    """
    Invokes the active (or overridden) LLM provider (claude, openai, or gemini)
    and returns (validated_pydantic_instance, engine_label).
    """
    p, m, api_key = _resolve_call_params(provider=provider, model=model)
    if not api_key:
        env_var = PROVIDER_CATALOG[p]["env_var"]
        raise RuntimeError(
            f"{PROVIDER_CATALOG[p]['label']} API key is not configured. "
            f"Set {env_var} in .env or add it in AI Model Settings in the web app."
        )

    logger.info("Generating structured output via provider=%s model=%s", p, m)
    if p == "claude":
        parsed = _call_claude_structured(prompt, schema_model, m, api_key, system_prompt)
    elif p == "openai":
        parsed = _call_openai_structured(prompt, schema_model, m, api_key, system_prompt)
    else:
        parsed = _call_gemini_structured(prompt, schema_model, m, api_key, system_prompt)

    return parsed, f"{p}:{m}"


def test_llm_connection(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
) -> dict[str, Any]:
    """Verifies live connectivity to Claude, OpenAI, or Gemini with a minimal ping request."""
    p, m, resolved_key = _resolve_call_params(provider=provider, model=model, api_key=api_key)
    if not resolved_key:
        env_var = PROVIDER_CATALOG[p]["env_var"]
        return {
            "ok": False,
            "provider": p,
            "model": m,
            "latency_ms": 0,
            "message": f"No API key configured for {PROVIDER_CATALOG[p]['label']} ({env_var}).",
        }

    t0 = time.perf_counter()
    try:
        if p == "claude":
            import anthropic

            client = anthropic.Anthropic(api_key=resolved_key)
            resp = client.messages.create(
                model=m,
                max_tokens=16,
                messages=[{"role": "user", "content": "Reply with OK."}],
            )
            reply = "".join(
                getattr(b, "text", "") for b in resp.content if getattr(b, "type", None) == "text"
            ).strip()
        elif p == "openai":
            from openai import OpenAI

            client = OpenAI(api_key=resolved_key)
            resp = client.chat.completions.create(
                model=m,
                max_completion_tokens=16,
                messages=[{"role": "user", "content": "Reply with OK."}],
            )
            reply = (resp.choices[0].message.content or "").strip()
        else:
            from google import genai

            client = genai.Client(api_key=resolved_key)
            resp = client.models.generate_content(
                model=m,
                contents="Reply with OK.",
            )
            reply = (resp.text or "").strip()

        latency_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": True,
            "provider": p,
            "model": m,
            "latency_ms": latency_ms,
            "message": f"Connected to {PROVIDER_CATALOG[p]['short_label']} ({m}) in {latency_ms}ms — reply: {reply[:40] or 'OK'}",
        }
    except Exception as exc:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": False,
            "provider": p,
            "model": m,
            "latency_ms": latency_ms,
            "message": str(exc)[:300],
        }
