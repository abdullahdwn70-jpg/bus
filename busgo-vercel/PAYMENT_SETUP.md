# Payment integration — Safepay (Pakistan)

## Important distinction
The included app starts in `PAYMENT_MODE=demo`. The demo button only changes local database
records; it does not move money. Do not describe demo mode as a real payment.

Safepay publishes sandbox and production environments and requires merchant onboarding.
The payment journey may involve tracker creation, a supported payment method flow and
3-D Secure authentication. Do not collect raw card numbers/CVV in this Flask application.
Use Safepay-hosted or provider-approved client-side components.

Official documentation:
- https://apidocs.getsafepay.com/
- https://safepay.alihamas.pk/docs/developers/payment-journeys/customer
- https://safepay.alihamas.pk/docs/developers/payment-journeys/guest
- https://safepay.alihamas.pk/docs/developers/webhooks/verify-hmac-signatures

## Setup
1. Register for a Safepay sandbox merchant account.
2. Complete the provider's sandbox onboarding and obtain the API secret/client key.
3. Configure a public HTTPS callback URL (localhost alone is not sufficient for provider webhooks;
   use a secure tunnel for development).
4. Copy `.env.example` to `.env` and add your credentials.
5. Keep secrets server-side. Never commit `.env` or expose secret keys in HTML/JavaScript.
6. Follow the exact payment product enabled for your merchant account and implement its complete
   3DS/checkout flow, then verify signed webhooks before marking a booking paid.
7. Test success, decline, timeout, duplicate webhook, forged callback and refund scenarios.
8. Only then set `PAYMENT_MODE=safepay`.

## Why live payment is not switched on in this starter
Safepay's documented card flow requires tracker setup and 3-D Secure steps. Merchant
configuration and enabled payment methods affect the exact request sequence. This project
deliberately refuses to mark a booking as paid based only on a browser redirect or an
unverified callback. The webhook endpoint is a guarded placeholder, not a complete live
payment certification. Complete and test it against your own merchant account before launch.
