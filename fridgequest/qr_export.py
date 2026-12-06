"""
Shopping-list formatter and QR code generator for FridgeQuest.

The QR encodes a plain-text shopping list so the player can scan it
with their phone on the way to the supermarket.
"""

import socket
from pathlib import Path
from urllib.parse import quote

# Path where the Streamlit app saves the QR image
QR_FILE = Path(__file__).resolve().parent.parent / "data" / "shopping_list_qr.png"

# Port where Streamlit runs the app (8501 is the default)
APP_PORT = 8501


def format_shopping_list(missing_items: list[str]) -> str:
    """Turn a list of ingredient names into a numbered shopping list string.

    Example output::

        🛒 FridgeQuest Shopping List
        ----------------------------
        1. cream
        2. pasta
    """
    header = "🛒 FridgeQuest Shopping List"
    lines = [header, "-" * 28]
    for idx, item in enumerate(sorted(missing_items), start=1):
        lines.append(f"{idx}. {item}")
    return "\n".join(lines)


def generate_shopping_qr(
    missing_items: list[str],
    filepath: str | Path | None = None,
) -> str | None:
    """Generate a QR code from the shopping list.

    The QR is always printed to the terminal as ASCII art.  If *filepath*
    is given, an image file (PNG) is saved as well.

    Args:
        missing_items: ingredient names to encode.
        filepath: optional path for a PNG image.

    Returns:
        The shopping-list text that was encoded, or None if the
        ``qrcode`` library is not installed.
    """
    # The qrcode library is an optional dependency — gracefully degrade.
    try:
        import qrcode  # type: ignore[import-untyped]
    except ImportError:
        print("  ⚠️  Install 'qrcode' for QR support:  pip install \"qrcode[pil]\"")
        return None

    text = format_shopping_list(missing_items)

    qr = qrcode.QRCode(box_size=2, border=1)
    qr.add_data(text)
    qr.make(fit=True)

    # Print an ASCII version directly in the terminal.
    qr.print_ascii(invert=True)

    # Optionally save a PNG image.
    if filepath:
        try:
            img = qr.make_image(fill_color="black", back_color="white")
            img.save(str(filepath))
            print(f"  📁 QR image saved to {filepath}")
        except Exception as exc:
            print(f"  ⚠️  Could not save QR image: {exc}")

    return text


# ── Functions used by the Streamlit app ──────────────────────────────────


def shopping_list_text(missing):
    """Turn a list of missing ingredients into a simple text for the QR code.

    Example::

        Shopping list
        - cream
        - pasta
    """
    lines = ["Shopping list"]
    for item in sorted(missing):
        lines.append(f"- {item}")
    return "\n".join(lines)


def get_app_url():
    """Return the address of this computer in the Wi-Fi, e.g. http://192.168.1.20:8501

    "localhost" only works on the computer itself, so the phone needs the
    real network address.  The trick: we open a small UDP socket towards
    the internet (nothing is actually sent) and ask which IP address the
    computer used for it.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except OSError:
        ip = "localhost"          # no network: fall back to this computer
    finally:
        s.close()
    return f"http://{ip}:{APP_PORT}"


def shopping_list_link(missing, base_url=None):
    """Build a link to the app that contains the shopping list.

    Example: http://192.168.1.20:8501/?list=butter%2Cmilk

    The items are joined with commas and put after "?list=".  When the
    phone opens this link, app.py reads the list and shows the
    shopping list page.  quote() makes the text safe for a link.
    """
    if base_url is None:
        base_url = get_app_url()
    items = ",".join(sorted(missing))
    return f"{base_url}/?list={quote(items)}"


def create_shopping_qr(missing, path=None, base_url=None):
    """Save a QR code PNG with the shopping list link and return the file path.

    Used by the Streamlit app. Scanning it with a phone opens
    the shopping list page in the phone's browser.
    """
    if path is None:
        path = QR_FILE

    import qrcode

    link = shopping_list_link(missing, base_url)

    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(link)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(str(path))
    return str(path)

