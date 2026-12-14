"""
Shopping list and QR code.

The QR code contains a link to the app with the missing ingredients,
e.g. http://192.168.1.20:8501/?list=butter,milk
Scanning it with a phone opens the shopping list page of the app.
"""

import os
import socket
from urllib.parse import quote

import qrcode

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QR_FILE = os.path.join(PROJECT_FOLDER, "data", "shopping_list_qr.png")

# Streamlit runs the app on port 8501
APP_PORT = 8501


def shopping_list_text(missing):
    """Turns the missing ingredients into a text, one item per line."""
    lines = ["Shopping list"]
    for item in sorted(missing):
        lines.append(f"- {item}")
    return "\n".join(lines)


def get_app_url():
    """Finds the address of this computer in the Wi-Fi, e.g. http://192.168.1.20:8501

    The phone can't open "localhost", it needs the real address. We open a
    connection towards the internet (nothing is sent) and read which
    address the computer uses for it.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except OSError:
        ip = "localhost"
    s.close()
    return f"http://{ip}:{APP_PORT}"


def shopping_list_link(missing, base_url=None):
    """Builds the link for the QR code. quote() makes the text safe for a link."""
    if base_url is None:
        base_url = get_app_url()
    items = ",".join(sorted(missing))
    return f"{base_url}/?list={quote(items)}"


def create_shopping_qr(missing, path=QR_FILE, base_url=None):
    """Saves the QR code as a PNG picture and returns the file path."""
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(shopping_list_link(missing, base_url))
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(path)
    return path


def print_shopping_qr(missing):
    """Prints the shopping list as a QR code in the terminal (for main.py)."""
    qr = qrcode.QRCode(border=1)
    qr.add_data(shopping_list_text(missing))
    qr.print_ascii(invert=True)
