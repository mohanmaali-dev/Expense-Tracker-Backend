# Backend Architecture

## Request flow

```text
HTTP request → router → service → SQLAlchemy session → PostgreSQL
```

Routers validate HTTP input and return response schemas. They do not hash passwords, generate
tokens, calculate splits, or query tables directly. Services contain those business rules and own
the transaction boundary.

## Module boundaries

- **Auth:** registration, OTP verification, login, refresh sessions, and logout.
- **Users:** profile data and profile updates.
- **Groups:** membership and role authorization.
- **Personal:** private categories, individual expenses, filters, and spending summaries.
- **Categories:** group-specific expense classification.
- **Expenses:** expense lifecycle and deterministic split calculations.
- **Settlements:** net balances, simplified debts, and recorded payments.
- **Email:** delivery only; it does not own user or group business rules.

Cross-module calls are kept explicit. For example, registration asks the personal service to add
default categories, group creation asks the group category service to add defaults, and adding a
member asks the email service to send a notification.

## Database transactions

Services commit only after a complete business operation. Email notifications happen after the
database commit so an SMTP outage does not lose expense or membership data. OTP delivery is treated
as required: delivery failure is returned as a service-unavailable response, and the user can request
a new OTP.

## Authentication

- Passwords use Argon2.
- Access tokens are short-lived JWTs.
- Refresh JWTs map to database sessions and rotate on use.
- OTP values are never stored directly; only an HMAC hash is persisted.
- OTPs expire and have a maximum verification-attempt count.

## Deliberately excluded abstractions

There is no repository layer, event bus, generic CRUD base class, or background-worker framework.
Those tools should be added only when actual product requirements justify their operational cost.
