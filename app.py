"""Hero3D — Generate 3D hero images for your landing pages.

Ship fast. Charge from day one. Levelsio style.
"""
import os
import json
from datetime import datetime
from pathlib import Path

from fasthtml.common import *
from starlette.responses import FileResponse, Response
from dotenv import load_dotenv

from mcp_pipeline import render, SCENE_OPTIONS
from payments import (
    create_checkout_session, verify_webhook, STRIPE_PUBLISHABLE_KEY
)

load_dotenv()

APP_SECRET = os.getenv("APP_SECRET", "dev-secret")
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
OUTPUT_DIR = Path(__file__).parent / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

# ─── Session / auth (dead simple, cookie-based) ──────────────────────────────

def get_session(request):
    """Parse user session from cookie."""
    cookie = request.cookies.get("hero3d_session", "")
    if not cookie:
        return None
    try:
        return json.loads(cookie)
    except (json.JSONDecodeError, ValueError):
        return None


def set_session(response, data: dict):
    """Write session to cookie."""
    response.set_cookie(
        "hero3d_session",
        json.dumps(data),
        httponly=True,
        max_age=60 * 60 * 24 * 30,  # 30 days
        samesite="lax",
    )


def clear_session(response):
    response.delete_cookie("hero3d_session")


# ─── Render history (file-based, no DB for MVP) ──────────────────────────────

HISTORY_DIR = Path(__file__).parent / "history"
HISTORY_DIR.mkdir(exist_ok=True)


def save_render(user_id: str, render_data: dict):
    user_file = HISTORY_DIR / f"{user_id}.jsonl"
    with open(user_file, "a") as f:
        f.write(json.dumps({"ts": datetime.now().isoformat(), **render_data}) + "\n")


def get_history(user_id: str, limit: int = 20) -> list:
    user_file = HISTORY_DIR / f"{user_id}.jsonl"
    if not user_file.exists():
        return []
    with open(user_file) as f:
        lines = f.readlines()
    entries = [json.loads(l) for l in lines[-limit:]]
    return list(reversed(entries))


# ─── App setup ────────────────────────────────────────────────────────────────

app, rt = fast_app(
    pico=False,
    hdrs=[
        Link(rel="stylesheet", href="/static/style.css"),
        Script(src="https://js.stripe.com/v3/"),
    ],
    static_path="static",
)


# ─── Routes ───────────────────────────────────────────────────────────────────

@rt("/")
def get(request):
    session = get_session(request)
    user = session.get("user_id") if session else None
    plan = session.get("plan", "free") if session else "free"
    history = get_history(user) if user else []
    renders_used = session.get("renders_used", 0) if session else 0
    renders_limit = 1 if plan == "free" else (10 if plan == "single" else 999)

    return Titled(
        "Hero3D",
        Div(
            # Nav
            Nav(
                A("Hero3D", href="/", cls="brand"),
                Div(
                    A("Generate", href="#generate", cls="nav-link"),
                    A("Pricing", href="#pricing", cls="nav-link"),
                    A("History", href="#history", cls="nav-link") if user else "",
                    A("Logout", href="/logout", cls="nav-link") if user else A("Start Free", href="/start", cls="btn btn-sm"),
                    cls="nav-links",
                ),
                cls="nav",
            ),

            # Hero
            Section(
                H1("3D Hero Images", cls="hero-title"),
                P("Generate stunning 3D hero images for your landing pages in seconds.", cls="hero-sub"),
                A("Start Generating →", href="#generate", cls="btn btn-primary btn-lg"),
                cls="hero",
            ),

            # Generator
            Section(
                Div(
                    H2("Create Your Hero", cls="section-title"),
                    Form(
                        Div(
                            Label("Your Text", cls="field-label"),
                            Input(
                                name="text", placeholder="e.g. SHIP FAST, BUILD THE FUTURE",
                                cls="input", id="text-input", value="BUILD THE FUTURE",
                            ),
                            cls="field",
                        ),
                        Fieldset(
                            Legend("Style", cls="field-label"),
                            Div(
                                *[
                                    Label(
                                        Input(
                                            type="radio", name="scene", value=key,
                                            checked=key == "tech_hero",
                                        ),
                                        Div(
                                            Strong(label, cls="scene-label"),
                                            Small(desc, cls="scene-desc"),
                                            cls="scene-info",
                                        ),
                                        cls="scene-option",
                                    )
                                    for key, label, desc in SCENE_OPTIONS
                                ],
                                cls="scene-grid",
                            ),
                            cls="field",
                        ),
                        Button("Generate ($9 or 1 credit)", type="submit", cls="btn btn-primary btn-lg", id="generate-btn"),
                        P(
                            f"Uses {renders_used}/{renders_limit} renders" if user else "Sign in to generate",
                            cls="render-count", id="render-count",
                        ),
                        hx_post="/generate",
                        hx_target="#result",
                        hx_swap="innerHTML",
                        hx_indicator="#generate-btn",
                    ),
                    cls="generator-card",
                ),
                cls="section",
                id="generate",
            ),

            # Result area
            Div(id="result", cls="result-area"),

            # Pricing
            Section(
                H2("Simple Pricing", cls="section-title"),
                Div(
                    pricing_card("Free", "0", ["1 render", "3 styles", "PNG download"], "start", highlight=False),
                    pricing_card("Single", "9", ["10 renders", "All styles", "Transparent PNG", "Commercial license"], "single", highlight=True),
                    pricing_card("Pro", "29", ["Unlimited renders", "All styles", "Transparent PNG", "Commercial license", "Priority queue"], "unlimited", highlight=False),
                    cls="pricing-grid",
                ),
                cls="section",
                id="pricing",
            ),

            # History
            Section(
                H2("Your Renders", cls="section-title"),
                Div(
                    *(
                        Div(
                            Img(src=h["output_url"], cls="history-img"),
                            Div(
                                P(h.get("text", ""), cls="history-text"),
                                Small(h.get("ts", "")[:16], cls="history-date"),
                                cls="history-meta",
                            ),
                            cls="history-item",
                        )
                        for h in history
                    ) if history else [P("No renders yet. Generate your first one!", cls="empty-state")],
                    cls="history-grid",
                ),
                cls="section",
                id="history",
            ) if user else "",

            # Footer
            Footer(
                P("Hero3D — Built to ship © 2025"),
                cls="footer",
            ),

            cls="container",
        ),
    )


@rt("/generate")
def post(request, text: str = Form(...), scene: str = Form(...)):
    """Handle render generation request."""
    session = get_session(request)
    if not session:
        return Div(
            P("You need an account to generate.", cls="error-text"),
            A("Start Free →", href="/start", cls="btn btn-primary"),
            cls="result-card error",
        )

    user_id = session.get("user_id")
    plan = session.get("plan", "free")
    renders_used = session.get("renders_used", 0)

    # Credit check
    limit = 1 if plan == "free" else (10 if plan == "single" else 999)
    if renders_used >= limit:
        return Div(
            P("You've used all your renders this period.", cls="error-text"),
            A("Upgrade →", href="#pricing", cls="btn btn-primary"),
            cls="result-card error",
        )

    # Do the render
    result = render(scene, text)

    if not result["ok"]:
        return Div(
            P(f"Render failed: {result['error']}", cls="error-text"),
            P("Make sure Blender is installed and BLENDER_PATH is set correctly.", cls="muted"),
            cls="result-card error",
        )

    # Update session
    renders_used += 1
    session["renders_used"] = renders_used
    new_session = session  # modified in-place (dict)

    # Save to history
    save_render(user_id, {
        "output_url": result["output_url"],
        "scene": result["scene"],
        "text": result["text"],
    })

    # Build response
    result_html = Div(
        P("✓ Render complete!", cls="success-text"),
        Img(src=result["output_url"], cls="result-img"),
        Div(
            A("Download PNG", href=result["output_url"], download=True, cls="btn btn-primary"),
            P(f"{renders_used}/{limit} renders used", cls="render-count"),
            cls="result-actions",
        ),
        cls="result-card",
    )

    # Return with updated session cookie
    resp = Response(to_xml(result_html))
    resp.set_cookie(
        "hero3d_session",
        json.dumps(session),
        httponly=True,
        max_age=60 * 60 * 24 * 30,
        samesite="lax",
    )
    return resp


@rt("/start")
def get(request):
    """Create a free account (just sets a cookie)."""
    import uuid
    user_id = uuid.uuid4().hex[:16]
    return Redirect("/", cookies={"hero3d_session": json.dumps({
        "user_id": user_id,
        "plan": "free",
        "renders_used": 0,
        "created": datetime.now().isoformat(),
    })})


@rt("/logout")
def get(request):
    """Clear session."""
    resp = Redirect("/")
    resp.delete_cookie("hero3d_session")
    return resp


@rt("/checkout")
def post(request, plan: str = Form("single")):
    """Create Stripe checkout session."""
    session = get_session(request)
    if not session:
        return Redirect("/start")

    success_url = BASE_URL + "/success"
    cancel_url = BASE_URL + "#pricing"

    try:
        checkout = create_checkout_session(
            mode="single" if plan == "single" else "subscription",
            success_url=success_url,
            cancel_url=cancel_url,
        )
        return Redirect(checkout.url)
    except Exception as e:
        return Div(P(f"Payment error: {e}", cls="error-text"), cls="result-card error")


@rt("/success")
def get(request):
    """Post-checkout landing page."""
    session = get_session(request)
    if session:
        session["plan"] = "single"  # simplified; webhook would set real plan
        session["renders_used"] = 0

    return Titled(
        "Hero3D — Payment Successful",
        Div(
            H1("You're in! 🎉"),
            P("Your payment went through. Start generating hero images now."),
            A("Go to Generator →", href="/#generate", cls="btn btn-primary btn-lg"),
            cls="container",
            style="text-align:center;padding:4rem 1rem;",
        ),
    )


@rt("/webhook/stripe")
async def post(request):
    """Handle Stripe webhooks for subscription events."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    event = verify_webhook(payload, sig_header)
    if not event:
        return Response("Invalid signature", status_code=400)

    if event["type"] == "checkout.session.completed":
        session_data = event["data"]["object"]
        plan = session_data.get("metadata", {}).get("plan", "single")
        # In production: look up user by customer ID and update plan
        # For MVP, we handle this via the success page

    return Response("OK", status_code=200)


# ─── Static file serving for outputs ─────────────────────────────────────────

@rt("/outputs/{filename:path}")
def get(filename: str):
    """Serve rendered images."""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        return Response("Not found", status_code=404)
    return FileResponse(str(file_path), media_type="image/png")


# ─── Helper components ───────────────────────────────────────────────────────

def pricing_card(name: str, price: str, features: list, plan_id: str, highlight: bool = False):
    cls = "pricing-card" + (" highlight" if highlight else "")
    return Div(
        H3(name, cls="pricing-name"),
        Div(
            Span(f"${price}", cls="pricing-price"),
            Span("/mo" if price != "0" and price != "9" else "" if price == "0" else " one-time", cls="pricing-period"),
            cls="pricing-amount",
        ),
        Ul(*[Li(f) for f in features], cls="pricing-features"),
        Button(
            "Start Free" if price == "0" else "Get Started",
            cls="btn btn-primary" + (" btn-full" if highlight else " btn-full"),
            hx_post="/checkout",
            hx_vals=json.dumps({"plan": plan_id}),
            hx_target="body",
        ),
        cls=cls,
    )


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
