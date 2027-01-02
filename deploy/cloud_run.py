"""Puts the app online on Google Cloud Run. Without --go, only shows what would be done.

    .venv/bin/python deploy/cloud_run.py --project <project id>          # shows the plan
    .venv/bin/python deploy/cloud_run.py --project <project id> --go     # does it

Reads .env and .streamlit/secrets.toml. The secrets go to Secret Manager through standard input: they never
appear on screen, in the command line or in the image. OpenAI, Claude and Modal keys are not sent: tutorials are made
on this computer.
"""

import argparse
import json
import re
import secrets
import subprocess
import tomllib
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
SERVICE, REGION = "painting-tutor", "europe-west1"  # Belgium
APIS = ["run", "cloudbuild", "artifactregistry", "secretmanager"]
DATABASE, STORAGE, LOGIN, MAIL = "painting-database", "painting-storage", "painting-login", "painting-mail"


def site_url(project_number: str, env: dict) -> str:
    """SITE_URL: the domain name of the site, once it is linked to Cloud Run. Signing in only works on this address."""
    if own := (env.get("SITE_URL") or "").strip().rstrip("/"):
        return own
    return f"https://{SERVICE}-{project_number}.{REGION}.run.app"


def problems(env: dict, auth: dict) -> list[str]:
    found = [f"{k} is missing in .env" for k in ("DATABASE_URL", "SUPABASE_URL", "SUPABASE_SECRET_KEY") if not env.get(k)]
    if re.search(r"@db\.[a-z]+\.supabase\.co", env.get("DATABASE_URL") or ""):
        found.append("DATABASE_URL is the direct address: Cloud Run needs the Session pooler one (Supabase > Connect)")
    if (env.get("SITE_URL") or "").strip() and not re.fullmatch(r"https://[a-z0-9.-]+/?", env["SITE_URL"].strip()):
        found.append("SITE_URL must look like https://www.example.org")
    if not guests(env):
        found.append("ALLOWED_EMAILS is empty in .env")
    return found + [f"{k} is missing in .streamlit/secrets.toml" for k in ("client_id", "client_secret", "server_metadata_url") if not auth.get(k)]


def guests(env: dict) -> list[str]:
    """The administrator comes in as an ordinary learner: nobody can create or publish from the site."""
    if (env.get("ALLOWED_EMAILS") or "").strip() == "*":
        return ["*"]  # alone: in a list, it would be read as an address and open nothing
    both = f"{env.get('ALLOWED_EMAILS') or ''},{env.get('ADMIN_EMAILS') or ''}"
    listed = list(dict.fromkeys(e.strip().lower() for e in both.split(",") if e.strip()))
    return listed if (env.get("ALLOWED_EMAILS") or "").strip() else []


def login_file(auth: dict, url: str, cookie_secret: str) -> str:
    values = {"redirect_uri": f"{url}/oauth2callback", "cookie_secret": cookie_secret,
              **{k: auth[k] for k in ("client_id", "client_secret", "server_metadata_url")}}
    return "[auth]\n" + "".join(f"{k} = {json.dumps(v)}\n" for k, v in values.items())


def deploy_command(env: dict, runner: str) -> list[str]:
    settings = {"APP_MODE": "public", "ALLOWED_EMAILS": ",".join(guests(env)), "ADMIN_EMAILS": "", "GLOBAL_DAILY_COURSE_LIMIT": "0",
                "SITE_URL": (env.get("SITE_URL") or "").strip().rstrip("/"),
                "MONTHLY_HOURS_LIMIT": "48",  # about 50 are free; the site closes until the 1st past it
               
                "SUPABASE_URL": env["SUPABASE_URL"], "LLM_PROVIDER": "mock", "INVERSE_PAINTING_PROVIDER": "mock",
                **{k: env.get(k) or "" for k in ("CONTACT_EMAIL", "PUBLISHER_NAME", "HOST_NAME", "SMTP_USER", "FEEDBACK_EMAIL")}}
    mail = f",SMTP_PASSWORD={MAIL}:latest" if env.get("SMTP_PASSWORD") else ""  # emails for new remarks and reviews
    return ["gcloud", "run", "deploy", SERVICE, "--source", ".", "--region", REGION, "--service-account", runner,
            "--allow-unauthenticated",  # the landing page is public; the app itself checks who signs in
            "--min-instances", "0", "--max-instances", "1", "--cpu", "1", "--memory", "2Gi", "--cpu-boost",
            "--concurrency", "80", "--timeout", "3600", "--session-affinity",
            "--set-env-vars", "^|^" + "|".join(f"{k}={v}" for k, v in settings.items()),
            "--set-secrets", f"DATABASE_URL={DATABASE}:latest,SUPABASE_SECRET_KEY={STORAGE}:latest,/secrets/login.toml={LOGIN}:latest{mail}"]


def run(args: list[str], stdin: str | None = None, check: bool = True) -> str | None:
    """None if the command failed and check is off."""
    r = subprocess.run(args, input=stdin, text=True, capture_output=True, cwd=ROOT)
    if r.returncode and check:
        raise SystemExit(f"Failed: {' '.join(args[:5])}…\n{r.stderr[-1500:]}")
    return None if r.returncode else r.stdout.strip()


def keep_secret(name: str, value: str, runner: str, project: list[str]) -> None:
    if run(["gcloud", "secrets", "describe", name, *project], check=False) is None:
        run(["gcloud", "secrets", "create", name, "--replication-policy", "user-managed", "--locations", REGION, *project])
    if run(["gcloud", "secrets", "versions", "access", "latest", "--secret", name, *project], check=False) != value.strip():
        run(["gcloud", "secrets", "versions", "add", name, "--data-file=-", *project], stdin=value.strip())
    run(["gcloud", "secrets", "add-iam-policy-binding", name, "--member", f"serviceAccount:{runner}",
         "--role", "roles/secretmanager.secretAccessor", *project])


def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy to Google Cloud Run")
    parser.add_argument("--project", required=True)
    parser.add_argument("--go", action="store_true")
    options = parser.parse_args()
    env = dotenv_values(ROOT / ".env")
    login = ROOT / ".streamlit" / "secrets.toml"
    auth = tomllib.loads(login.read_text(encoding="utf-8")).get("auth", {}) if login.exists() else {}
    if found := problems(env, auth):
        raise SystemExit("Not ready:\n- " + "\n- ".join(found))
    project = ["--project", options.project]
    number = run(["gcloud", "projects", "describe", options.project, "--format", "value(projectNumber)"])
    url, runner = site_url(number, env), f"{SERVICE}@{options.project}.iam.gserviceaccount.com"
    print(f"Site: {url}\nTo add in the Google sign-in client, as an authorised redirect URI: {url}/oauth2callback\n"
          f"{'Open to EVERYONE' if guests(env) == ['*'] else f'Invited: {len(guests(env))} addresses'}. Region: {REGION}. Off when nobody visits, one instance at most.")
    if not options.go:
        print("Nothing was done. Add --go to put the site online.")
        return
    print("1/4 Google services…")
    run(["gcloud", "services", "enable", *[f"{a}.googleapis.com" for a in APIS], *project])
    print("2/4 Rights: an identity that can only read these secrets…")
    if run(["gcloud", "iam", "service-accounts", "describe", runner, *project], check=False) is None:
        run(["gcloud", "iam", "service-accounts", "create", SERVICE, "--display-name", "Painting tutor site", *project])
    run(["gcloud", "projects", "add-iam-policy-binding", options.project, "--condition", "None", "--role", "roles/run.builder",
         "--member", f"serviceAccount:{number}-compute@developer.gserviceaccount.com"])
    print("3/4 Secrets…")
    old = run(["gcloud", "secrets", "versions", "access", "latest", "--secret", LOGIN, *project], check=False)
    cookie = tomllib.loads(old)["auth"]["cookie_secret"] if old else secrets.token_urlsafe(48)  # kept: visitors stay signed in
    keep_secret(DATABASE, env["DATABASE_URL"], runner, project)
    keep_secret(STORAGE, env["SUPABASE_SECRET_KEY"], runner, project)
    keep_secret(LOGIN, login_file(auth, url, cookie), runner, project)
    if env.get("SMTP_PASSWORD"):
        keep_secret(MAIL, env["SMTP_PASSWORD"], runner, project)
    print("4/4 Building and starting the site (a few minutes)…")
    subprocess.run([*deploy_command(env, runner), *project, "--quiet"], cwd=ROOT, check=True)
    print(f"Online: {url}")


if __name__ == "__main__":
    main()
