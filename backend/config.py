"""Application settings, read from environment variables (and an optional .env file)."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    # Storage
    data_dir: Path = PROJECT_ROOT / "data"
    # Records in PostgreSQL (Supabase) instead of JSON files. Holds a password: only in .env.
    database_url: str | None = None
    # Pictures copied to a private Supabase Storage bucket. The secret key opens everything: only in .env.
    supabase_url: str | None = None  # https://<project>.supabase.co
    supabase_secret_key: str | None = None
    knowledge_dir: Path = PROJECT_ROOT / "knowledge"
    prompts_dir: Path = PROJECT_ROOT / "prompts"
    bank_dir: Path = PROJECT_ROOT / "data" / "bank"  # public-domain landscapes (python -m scripts.met_bank)

    # Required shared secret for the backend API. Generate with `python -c
    # "import secrets; print(secrets.token_urlsafe(32))"` and keep it out of source control.
    api_access_token: str | None = None

    # local: your own computer, no account, no limit. public: visitors sign in and choose a tutorial in the
    # gallery; only administrators create and publish them.
    app_mode: Literal["local", "public"] = "local"
    admin_emails: str = ""  # Google addresses of the administrators, separated by commas
    # Who may sign in: Google addresses separated by commas (administrators always can). Empty or "*": everyone.
    allowed_emails: str = ""
    # An email for each new remark or review, sent from the administrator's own mailbox. With Gmail the password is an
    # "app password" (16 letters), never the one of the account. Empty: nothing is sent.
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 465
    smtp_user: str | None = None
    smtp_password: str | None = None
    feedback_email: str | None = None  # who receives it (default: SMTP_USER)

    global_daily_course_limit: int = Field(default=20, ge=0)  # tutorials the administrators can start per day
    monthly_hours_limit: float = Field(default=0, ge=0)  # the site closes until the 1st past it; 0: never
    quota_timezone: str = "Europe/Paris"  # days change at midnight there

    # Multimodal LLM (artwork analysis + course writing)
    llm_provider: Literal["mock", "claude", "openai"] = "mock"
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    claude_model: str = "claude-sonnet-5-5"
    openai_model: str = "gpt-4o"
    llm_timeout_s: float = 180.0
    llm_max_tokens: int = 24000

    # Inverse Painting (remote RunPod service or local mock)
    inverse_painting_provider: Literal["mock", "runpod"] = "mock"
    # URL of OUR inference service on the Pod (e.g. https://<pod-id>-8000.proxy.runpod.net) and the
    # bearer token we chose for it. This is deliberately NOT the RunPod account API key.
    inverse_painting_url: str | None = None
    inverse_painting_api_key: str | None = None
    inverse_painting_request_timeout_s: float = 30.0
    inverse_painting_poll_interval_s: float = 5.0
    inverse_painting_job_timeout_s: float = 900.0
    inverse_painting_max_retries: int = 3


def refuse_unsafe_hosting(s: Settings) -> None:
    """Online, a forgotten setting must stop the app rather than open it to everyone (local mode has no sign-in
    and makes every visitor an administrator) or lose the learners' records with the container's disk."""
    problems = [text for wrong, text in (
        (s.app_mode != "public", "APP_MODE must be public"),
        (not s.allowed_emails.strip(), "ALLOWED_EMAILS must list the invited addresses, or be * to open the site to everyone"),
        (not s.database_url, "DATABASE_URL is missing"),
        (not (s.supabase_url and s.supabase_secret_key), "SUPABASE_URL or SUPABASE_SECRET_KEY is missing"),
    ) if wrong]
    if problems:
        raise RuntimeError("Unsafe online configuration: " + "; ".join(problems))


@lru_cache
def get_settings() -> Settings:
    return Settings()
