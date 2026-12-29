"""lenlin: put LineageOS on a Lenovo Smart Display 8 or 10, step by step."""

__version__ = "0.3.5"

REPO = "TRusselo/lineageos-lenovo-smart-display-kiosk-satellite"
DOCS_URL = f"https://github.com/{REPO}/blob/main/docs/installer"
ISSUES_URL = f"https://github.com/{REPO}/issues/new"


def doc(name: str, section: str = "") -> str:
    """A page of the guide, named in a message."""
    return f"{DOCS_URL}/{name}" + (f" ({section})" if section else "")
