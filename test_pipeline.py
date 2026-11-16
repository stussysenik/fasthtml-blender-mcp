"""Quick test: verify Blender pipeline works without running the web app."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from mcp_pipeline import render, SCENE_OPTIONS

def test_all_scenes():
    """Render one image from each scene preset."""
    for key, label, desc in SCENE_OPTIONS:
        print(f"\n{'='*50}")
        print(f"Testing: {key} — {label}")
        print(f"{'='*50}")

        result = render(key, f"TEST {key.upper()}")

        if result["ok"]:
            print(f"  ✓ Success: {result['output_url']}")
        else:
            print(f"  ✗ Failed: {result['error']}")

    print(f"\n{'='*50}")
    print("Done. Check the outputs/ folder for rendered images.")

if __name__ == "__main__":
    test_all_scenes()
