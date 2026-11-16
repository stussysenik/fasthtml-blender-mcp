"""MCP-style pipeline: orchestrates Blender renders via subprocess."""
import os
import subprocess
import uuid
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()

BLENDER_PATH = os.getenv("BLENDER_PATH", "blender")
OUTPUT_DIR = Path(__file__).parent / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

SCENE_OPTIONS = [
    ("tech_hero", "Tech Hero", "Dark, glowing, futuristic — perfect for SaaS & devtools"),
    ("product_showcase", "Product Showcase", "Warm, geometric, product-focused"),
    ("bold_statement", "Bold Statement", "Minimal, dramatic, high contrast"),
]


def validate_scene(scene_key: str) -> str:
    valid = {s[0] for s in SCENE_OPTIONS}
    if scene_key not in valid:
        return "tech_hero"
    return scene_key


def validate_text(text: str) -> str:
    text = text.strip()
    if not text:
        return "HELLO WORLD"
    return text[:60]  # cap length


def render(scene_key: str, text: str) -> dict:
    """Run Blender in the background to render a scene."""
    scene_key = validate_scene(scene_key)
    text = validate_text(text)

    job_id = uuid.uuid4().hex[:12]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_name = f"{scene_key}_{timestamp}_{job_id}"

    script_path = Path(__file__).parent / "blender_gen.py"

    cmd = [
        BLENDER_PATH,
        "--background",
        "--python", str(script_path),
        "--",
        scene_key,
        text,
        output_name,
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,  # 2 min max
        )
    except FileNotFoundError:
        return {
            "ok": False,
            "error": "Blender not found. Set BLENDER_PATH in .env",
            "output_url": None,
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "error": "Render timed out (120s).",
            "output_url": None,
        }

    output_file = OUTPUT_DIR / f"{output_name}.png"

    if result.returncode != 0:
        stderr_tail = result.stderr[-500:] if result.stderr else "no stderr"
        return {
            "ok": False,
            "error": f"Blender error (rc={result.returncode}): {stderr_tail}",
            "output_url": None,
        }

    if not output_file.exists():
        return {
            "ok": False,
            "error": "Render completed but output file not found.",
            "output_url": None,
        }

    return {
        "ok": True,
        "error": None,
        "output_url": f"/outputs/{output_name}.png",
        "job_id": job_id,
        "scene": scene_key,
        "text": text,
    }
