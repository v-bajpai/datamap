"""Business model: $15 per move. Household subscription pricing is undecided."""
MOVE_PASS_CENTS = 1500
CURRENCY = 'usd'


def demo_checkout():
    return {'mode': 'demo', 'amount_cents': MOVE_PASS_CENTS, 'currency': CURRENCY,
            'paid': False, 'message': 'Demo only. No card was collected and no payment was made.'}
