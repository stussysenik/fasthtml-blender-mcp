"""Stripe payment helpers."""
import os
import stripe
from dotenv import load_dotenv

load_dotenv()

stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

# Price IDs — create these in your Stripe dashboard
PRICE_SINGLE = "price_xxx_single"   # $9 one-time
PRICE_UNLIMITED = "price_xxx_unlimited"  # $29/mo subscription


def create_checkout_session(mode: str = "single", success_url: str = "", cancel_url: str = ""):
    """Create a Stripe Checkout session."""
    if mode == "single":
        session = stripe.checkout.Session.create(
            mode="payment",
            line_items=[{"price": PRICE_SINGLE, "quantity": 1}],
            success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=cancel_url,
            metadata={"plan": "single"},
        )
    else:
        session = stripe.checkout.Session.create(
            mode="subscription",
            line_items=[{"price": PRICE_UNLIMITED, "quantity": 1}],
            success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=cancel_url,
            metadata={"plan": "unlimited"},
        )
    return session


def verify_webhook(payload: bytes, sig_header: str) -> dict | None:
    """Verify a Stripe webhook event."""
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
        return event
    except (ValueError, stripe.error.SignatureVerificationError):
        return None
