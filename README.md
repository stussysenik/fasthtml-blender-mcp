# Hero3D

A FastHTML storefront that turns typed prompts into Blender-rendered hero images.

**Reviewed 2026-11-27** · 2026-11-16 → 2026-11-16 · 1 commit

- **What it is** — pay-per-render web app driving headless Blender scene generation with Stripe checkout
- **Focus** — selling a landing-page asset without a database or render queue
- **Learning outcome** — spawning Blender from Python, serving renders, and metering them by cookie session
- **Innovation** — cookie sessions plus JSONL history replace a datastore, holding the MVP to four Python modules
- **Build** — one-day build, 1 commit

## Screenshots / evidence

No captured visual surface — the headless renderer's output PNGs were never committed.

## Run

```sh
pip install -r requirements.txt
cp .env.example .env
brew install --cask blender
blender --version
python app.py
```

## Details

- Scene styles are Python definitions in `blender_gen.py`; `mcp_pipeline.py` owns orchestration
- A free render acts as lead capture; Stripe tiers unlock ten renders or unlimited access
