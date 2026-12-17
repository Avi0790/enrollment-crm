"""Save the Salesforce sign-in to .env and test it. Run with: python -m portal.connect

The secret is typed at a hidden prompt, so it never shows on screen or in the shell history.
"""
import os
import secrets
from getpass import getpass
from pathlib import Path

from portal.backends import BackendUnavailable, SalesforceBackend

ENV = Path(__file__).resolve().parent.parent / ".env"


def save(path, url, client_id, client_secret):
    """Write .env so that only the current user can read it."""
    lines = {"PORTAL_SECRET_KEY": secrets.token_hex(32), "PORTAL_BACKEND": "salesforce",
             "SF_INSTANCE_URL": url, "SF_CLIENT_ID": client_id, "SF_CLIENT_SECRET": client_secret}
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.writelines(f"{k}={v}\n" for k, v in lines.items())
    os.chmod(path, 0o600)


def main():
    url = input("Org address (https://...my.salesforce.com): ").strip().rstrip("/")
    client_id = getpass("Consumer key (hidden): ").strip()
    client_secret = getpass("Consumer secret (hidden): ").strip()
    if not (url.startswith("https://") and url.endswith(".my.salesforce.com") and client_id and client_secret):
        raise SystemExit("Nothing saved. The address must look like https://your-domain.my.salesforce.com, and both values are needed.")
    try:
        SalesforceBackend(url, client_id, client_secret)._log_in()
    except BackendUnavailable as exc:
        raise SystemExit(f"Nothing saved. {exc} Check both values. A new app can take up to 10 minutes to work.")
    save(ENV, url, client_id, client_secret)
    print("Signed in. Settings saved to .env.")


if __name__ == "__main__":
    main()
