"""
playfab.py - PlayFab session ticket validation helper.

PlayFab session tickets are opaque tokens. The correct way to validate them
server-side is to call the PlayFab Server API:
  POST https://{TitleId}.playfabapi.com/Server/AuthenticateSessionTicket

This module wraps that call and caches results briefly to avoid hammering
the PlayFab API on every request.

Set PLAYFAB_SECRET_KEY in your environment to enable real validation.
If the key is absent, validation is SKIPPED and a warning is logged —
useful for local dev but must be enabled in production.
"""

import os
import logging
import time
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

# Simple in-process TTL cache: {ticket: (playfab_id, expiry_timestamp)}
_ticket_cache: dict[str, tuple[str, float]] = {}
_CACHE_TTL_SECONDS = 60  # Cache valid auth for 1 minute

PLAYFAB_SECRET_KEY = os.getenv("PLAYFAB_SECRET_KEY", "")


def _cache_get(ticket: str) -> Optional[str]:
    entry = _ticket_cache.get(ticket)
    if entry and time.time() < entry[1]:
        return entry[0]
    _ticket_cache.pop(ticket, None)
    return None


def _cache_set(ticket: str, playfab_id: str):
    _ticket_cache[ticket] = (playfab_id, time.time() + _CACHE_TTL_SECONDS)


async def validate_ticket(
    title_id: str,
    playfab_id: str,
    ticket: str,
) -> tuple[bool, str]:
    """
    Validate a PlayFab session ticket against the PlayFab Server API.

    Returns:
        (is_valid: bool, reason: str)
    """
    # --- Dev mode: skip validation if no secret key configured ---
    if not PLAYFAB_SECRET_KEY:
        logger.warning(
            "PLAYFAB_SECRET_KEY not set — skipping ticket validation (dev mode). "
            "Set this env var in production!"
        )
        return True, "dev_mode_skip"

    # --- Cache hit ---
    cached_id = _cache_get(ticket)
    if cached_id:
        if cached_id == playfab_id:
            return True, "cached"
        return False, "ticket_belongs_to_different_player"

    # --- Live validation ---
    url = f"https://{title_id}.playfabapi.com/Server/AuthenticateSessionTicket"
    headers = {
        "X-SecretKey": PLAYFAB_SECRET_KEY,
        "Content-Type": "application/json",
    }
    payload = {"SessionTicket": ticket}

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            data = resp.json()
    except Exception as exc:
        logger.error("PlayFab validation request failed: %s", exc)
        # Fail open in dev, fail closed in prod — here we fail closed
        return False, f"network_error: {exc}"

    if resp.status_code != 200 or data.get("status") != "OK":
        error_msg = data.get("errorMessage", "unknown")
        logger.warning("PlayFab ticket rejected: %s", error_msg)
        return False, f"playfab_rejected: {error_msg}"

    # The API returns the canonical PlayFabId for this ticket
    returned_id: str = data.get("data", {}).get("UserInfo", {}).get("PlayFabId", "")
    if returned_id.lower() != playfab_id.lower():
        return False, "ticket_id_mismatch"

    _cache_set(ticket, returned_id)
    return True, "ok"
