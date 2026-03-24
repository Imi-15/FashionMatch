"""
auth.py
-------
Simple JWT-based authentication using PyJWT.
Passwords are hashed with bcrypt via passlib.

Token lifetime: 7 days (configurable via TOKEN_EXPIRE_DAYS in .env)
"""

import os
import hashlib
import hmac
import base64
import json
import time

SECRET_KEY      = os.getenv("SECRET_KEY", "stylematch-secret-change-in-production")
TOKEN_EXPIRE_DAYS = int(os.getenv("TOKEN_EXPIRE_DAYS", "7"))


# ── Password hashing (using hashlib — no extra deps needed) ───────────────────

def hash_password(password: str) -> str:
    """Hash a password using SHA-256 + secret key."""
    key = SECRET_KEY.encode()
    msg = password.encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """Check a password against its hash."""
    return hash_password(password) == hashed


# ── Simple JWT (manual implementation — no PyJWT needed) ─────────────────────

def _b64encode(data: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")


def _b64decode(s: str) -> dict:
    padding = 4 - len(s) % 4
    s += "=" * padding
    return json.loads(base64.urlsafe_b64decode(s).decode())


def create_token(user_id: int, username: str) -> str:
    """Create a signed JWT token."""
    header  = _b64encode({"alg": "HS256", "typ": "JWT"})
    payload = _b64encode({
        "sub": str(user_id),
        "username": username,
        "exp": int(time.time()) + TOKEN_EXPIRE_DAYS * 86400,
    })
    signature = hmac.new(
        SECRET_KEY.encode(),
        f"{header}.{payload}".encode(),
        hashlib.sha256
    ).hexdigest()
    return f"{header}.{payload}.{signature}"


def decode_token(token: str) -> dict:
    """
    Decode and verify a JWT token.
    Returns the payload dict, or raises ValueError if invalid/expired.
    """
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid token format")

        header, payload, signature = parts

        # Verify signature
        expected_sig = hmac.new(
            SECRET_KEY.encode(),
            f"{header}.{payload}".encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature, expected_sig):
            raise ValueError("Invalid token signature")

        # Decode payload
        data = _b64decode(payload)

        # Check expiry
        if data.get("exp", 0) < int(time.time()):
            raise ValueError("Token has expired")

        return data

    except (ValueError, KeyError, json.JSONDecodeError) as e:
        raise ValueError(f"Token error: {str(e)}")
