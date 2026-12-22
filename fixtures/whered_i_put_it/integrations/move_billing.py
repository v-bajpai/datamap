"""Reference checkout adapter. Never called by the offline demo."""
import stripe
from pricing import MOVE_PASS_CENTS


def create_move_pass(customer_email, success_url, cancel_url):
    return stripe.checkout.Session.create(
        mode='payment',
        customer_email=customer_email,
        line_items=[{'price_data': {'currency': 'usd', 'unit_amount': MOVE_PASS_CENTS,
                                  'product_data': {'name': "Where'd I Put It? — one move"}}, 'quantity': 1}],
        success_url=success_url,
        cancel_url=cancel_url,
    )


def create_household_subscription(customer_email, household_price_id, success_url, cancel_url):
    if not household_price_id:
        raise ValueError('Household subscription pricing has not been configured.')
    return stripe.checkout.Session.create(
        mode='subscription', customer_email=customer_email,
        line_items=[{'price': household_price_id, 'quantity': 1}],
        success_url=success_url, cancel_url=cancel_url,
    )
