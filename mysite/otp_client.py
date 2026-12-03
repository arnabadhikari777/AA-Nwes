# -*- coding: utf-8 -*-
"""Email Sender Hosted OTP client for A.A.News.

All OTP generation, Sync/Gmail delivery, and verification happen on
Email Sender (email-sender-vercel-otp.vercel.app). A.A.News only creates
a verification session and confirms the signed one-time token on callback.
"""

import os
import requests

DEFAULT_OTP_URL = "https://email-sender-vercel-otp.vercel.app/api/v1/otp"


def _otp_base():
    return os.environ.get("EMAIL_SENDER_OTP_URL", DEFAULT_OTP_URL).strip().rstrip("/")


def _otp_key():
    key = os.environ.get("EMAIL_SENDER_OTP_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "EMAIL_SENDER_OTP_KEY is missing in mysite/.env. "
            "Copy your es_otp_... key from Email Sender OTP Studio."
        )
    return key


def create_hosted_session(email, purpose, redirect_url):
    """Create a 10-minute Hosted Verify Page session on Email Sender."""
    res = requests.post(
        f"{_otp_base()}/session/create",
        headers={
            "Content-Type": "application/json",
            "x-api-key": _otp_key(),
        },
        json={
            "email": email.strip().lower(),
            "purpose": purpose,
            "redirectUrl": redirect_url,
        },
        timeout=15,
    )
    try:
        payload = res.json()
    except Exception:
        payload = {}

    if not res.ok or not payload.get("success"):
        raise RuntimeError(
            payload.get("message") or f"Email Sender OTP error ({res.status_code})"
        )
    return payload["data"]  # { sessionId, verifyUrl, email, purpose, syncAvailable }


def confirm_hosted_token(token):
    """Confirm and consume the one-time verification token returned to /auth/callback."""
    res = requests.post(
        f"{_otp_base()}/session/confirm",
        headers={
            "Content-Type": "application/json",
            "x-api-key": _otp_key(),
        },
        json={"token": token.strip()},
        timeout=15,
    )
    try:
        payload = res.json()
    except Exception:
        payload = {}

    if not res.ok or not payload.get("success") or not payload.get("data", {}).get("verified"):
        raise RuntimeError(
            payload.get("message") or "Verification token is invalid or already used."
        )
    return payload["data"]  # { verified: True, email, purpose, appName, verifiedAt }
