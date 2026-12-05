"""Allow cleartext only for exact loopback hosts. Author: Sandeep Belgavi."""
from urllib.parse import urlsplit

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def allow_cleartext(url: str) -> bool:
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
    except ValueError:
        return False
    if parts.scheme == "https":
        return True
    return parts.scheme == "http" and host in LOOPBACK_HOSTS


def prefix_check(url: str) -> bool:
    """The flawed pattern, for comparison only."""
    lowered = url.lower()
    return lowered.startswith("https://") or lowered.startswith(("http://localhost", "http://127.0.0.1", "http://[::1]"))
