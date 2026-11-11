"""
Shopping-list formatter and QR code generator for FridgeQuest.

The QR encodes a plain-text shopping list so the player can scan it
with their phone on the way to the supermarket.
"""

from pathlib import Path

# Path where the Streamlit app saves the QR image
QR_FILE = Path(__file__).resolve().parent.parent / "data" / "shopping_list_qr.png"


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
        import qrcode                      # type: ignore[import-untyped]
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

        FridgeQuest shopping list:
        - cream
        - pasta
    """
    lines = ["FridgeQuest shopping list:"]
    for item in sorted(missing):
        lines.append(f"- {item}")
    return "\n".join(lines)


def create_shopping_qr(missing, path=None):
    """Save a QR code PNG with the shopping list and return the file path.

    Used by the Streamlit app to show a scannable shopping list.
    """
    if path is None:
        path = QR_FILE

    import qrcode

    text = shopping_list_text(missing)

    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(text)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(str(path))
    return str(path)
