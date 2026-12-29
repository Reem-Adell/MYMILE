"""
Hackathon demo: activate Premium for a user without a payment.

Uses the same rule, columns and duration as a paid pass (users.plan +
users.premium_until, PREMIUM_DURATION_DAYS), so every existing Premium check
applies unchanged. Nothing is written to the payments table.
"""
from datetime import timedelta
from typing import Optional, Tuple

from app.core import premium
from app.services.paypal_service import _iso, _write_txn, premium_terms


def activate(user_id: str) -> Tuple[Optional[str], bool]:
    """Returns (premium_until, activated_now).

    If Premium is already active nothing changes, so repeated or simultaneous
    requests can neither extend nor shorten an existing pass.
    """
    days = premium_terms()["duration_days"]
    with _write_txn() as conn:
        now = premium.utc_now()
        user = conn.execute("SELECT plan, premium_until FROM users WHERE id = ?", (user_id,)).fetchone()
        if premium.is_premium_active(user_id, user["plan"], user["premium_until"], now):
            return user["premium_until"], False
        until = _iso(now + timedelta(days=days))
        conn.execute("UPDATE users SET plan = 'premium', premium_until = ? WHERE id = ?", (until, user_id))
        return until, True
