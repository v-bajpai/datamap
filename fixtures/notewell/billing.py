import stripe


def charge(customer_email, payment_token):
    return stripe.PaymentIntent.create(
        amount=1200,
        currency="usd",
        receipt_email=customer_email,
        payment_method=payment_token,
    )
