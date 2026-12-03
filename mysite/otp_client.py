# -*- coding: utf-8 -*-
"""Email Sender Universal Signed Hosted OTP client for A.A.News.

Works on PythonAnywhere Free Plan (ZERO outbound HTTP calls required!) as well
as any other host, using HMAC-SHA256 signed redirects verified locally with the
shared EMAIL_SENDER_OTP_KEY.
"""

import hashlib
import hmac
import os
import time
from urllib.parse import urlencode, urlparse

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


def _app_domain(redirect_url):
    env_dom = os.environ.get("EMAIL_SENDER_APP_DOMAIN", "").strip().lower()
    if env_dom:
        return env_dom.replace("https://", "").replace("http://", "").split("/")[0].lstrip("www.")
    host = (urlparse(redirect_url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def build_signed_verify_url(email, purpose, redirect_url):
    """Build a tamper-proof signed redirect URL to Email Sender's Hosted Verify Page."""
    clean_email = email.strip().lower()
    clean_purpose = purpose.strip().lower()
    clean_redirect = redirect_url.strip()
    exp = int(time.time()) + 300  # 5 minutes to start session
    key = _otp_key()

    msg = f"start:{clean_email}:{clean_purpose}:{clean_redirect}:{exp}".encode("utf-8")
    sig = hmac.new(key.encode("utf-8"), msg, hashlib.sha256).hexdigest()

    qs = urlencode(
        {
            "domain": _app_domain(clean_redirect),
            "email": clean_email,
            "purpose": clean_purpose,
            "redirectUrl": clean_redirect,
            "exp": str(exp),
            "sig": sig,
        }
    )
    return {
        "sessionId": f"signed_{sig[:24]}",
        "verifyUrl": f"{_otp_base()}/session/start?{qs}",
    }


def verify_signed_callback(token, email, purpose, exp, sig):
    """Locally verify the HMAC-SHA256 signature returned by Email Sender (0ms, no proxy needed)."""
    if not token or not email or not purpose or not exp or not sig:
        raise RuntimeError("Incomplete verification callback parameters.")

    try:
        exp_int = int(exp)
    except ValueError:
        raise RuntimeError("Invalid verification expiry.")

    if exp_int < int(time.time()):
        raise RuntimeError("Verification link expired. Please try again.")

    clean_email = email.strip().lower()
    clean_purpose = purpose.strip().lower()
    key = _otp_key()

    msg = f"verified:{token.strip()}:{clean_email}:{clean_purpose}:{exp_int}".encode("utf-8")
    expected = hmac.new(key.encode("utf-8"), msg, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected, sig.strip()):
        raise RuntimeError("Invalid verification signature. Please try again.")

    return {"verified": True, "email": clean_email, "purpose": clean_purpose, "token": token.strip()}
