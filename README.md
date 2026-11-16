# Hero3D — 3D Hero Image Generator

Generate stunning 3D hero images for landing pages using Blender. Pay-per-render or subscription.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your Stripe keys & Blender path

# 3. Make sure Blender is installed
# macOS: brew install --cask blender
# Then verify: blender --version

# 4. Run
python app.py
```

Open http://localhost:8000 — sign up, pick a style, type your text, and get a 3D rendered hero image in seconds.

## How It Works

1. User picks a scene style and enters text
2. App spawns Blender in headless mode with the `blender_gen.py` script
3. Blender builds a 3D scene (text, shapes, lighting, materials) and renders a PNG with transparent background
4. Image is served back to the user with a download link

## Architecture

```
app.py              → FastHTML web app (UI + API)
mcp_pipeline.py     → Orchestrates Blender renders (the "MCP" layer)
blender_gen.py      → Blender Python API scene definitions & render logic
payments.py         → Stripe integration
static/style.css    → Styling
outputs/            → Rendered PNGs
history/            → Per-user render history (JSONL files)
```

## Monetization

- **Free**: 1 render (lead gen + viral sharing)
- **Single ($9)**: 10 renders, all styles, commercial license
- **Pro ($29/mo)**: Unlimited renders, priority queue

## Next Steps / Ideas

- Add more scene presets (seasonal, industry-specific)
- Batch generation (generate 3 variants at once)
- API access for developers
- Custom brand colors upload
- Animation export (MP4/GIF)
- Integrate with Framer/Webflow as a plugin

## Tech Stack

- **FastHTML** + htmx (no JS framework needed)
- **Blender** (Cycles engine, headless rendering)
- **Stripe** (payments)
- **Zero database** — cookie sessions + file-based history for MVP speed
