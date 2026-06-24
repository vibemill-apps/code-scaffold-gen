import base64
import io
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, Optional

from PIL import Image


def encode_image(pil_image: Image.Image) -> str:
    """Convert PIL Image to base64 string (PNG format)."""
    buffer = io.BytesIO()
    pil_image.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def parse_llm_response(raw: str) -> Optional[Dict[str, str]]:
    """Try to parse LLM output as a JSON dict of {filepath: content}.
    Returns None if parsing fails."""
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            # ensure all values are strings
            for k, v in data.items():
                if not isinstance(k, str) or not isinstance(v, str):
                    return None
            return data
        return None
    except (json.JSONDecodeError, ValueError):
        return None


def create_zip(file_dict: Dict[str, str]) -> str:
    """Create a zip file from a dict of filepath -> content.
    Returns the path to the zip file."""
    tmpdir = tempfile.mkdtemp()
    zip_path = Path(tmpdir) / "scaffold.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for filepath, content in file_dict.items():
            # Normalize path separators
            norm_path = filepath.replace("\\", "/")
            zf.writestr(norm_path, content)
    return str(zip_path)
