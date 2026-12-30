import hashlib
from pathlib import Path

import zstandard

HTML_DIR = Path(__file__).parent.parent / "data" / "html"


def save_html(html: str) -> str:
    content = html.encode()
    html_hash = hashlib.sha256(content).hexdigest()
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    (HTML_DIR / f"{html_hash}.html.zst").write_bytes(zstandard.compress(content))
    return html_hash
