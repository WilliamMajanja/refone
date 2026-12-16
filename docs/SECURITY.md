# ReFone — Security Notes (incl. prompt-injection sweep)

© 2026 Kanwaljeet Singh. All rights reserved.

## Authentication & authorisation
- Passwords: scrypt (`hashlib.scrypt`, 16-byte random salt, 64-byte key), verified with `hmac.compare_digest`.
- Sessions: random 32-byte token stored in the `sessions` table (7-day expiry), sent as an `httpOnly` cookie (`Secure` only over https, `SameSite=Lax`). Logout deletes the DB row.
- Roles: `users.role` in (`user`, `admin`). `@login_required` protects cart/checkout/orders/returns/sell-submit; `@admin_required` protects `/admin` and every admin POST — checked server-side on each request, so typing the URL directly cannot bypass it.
- IDOR: order detail/returns use `WHERE id=%s AND user_id=%s`; another user's order returns 404. Cart removal is likewise scoped by `user_id`.

## Injection resistance
- **SQL injection:** every query is parametrised (`%s` placeholders via psycopg). No user input is ever formatted into SQL.
- **XSS:** Jinja autoescaping is forced ON for all templates (`app.jinja_env.autoescape = True`), *and* free-text inputs pass through `sanitize_text()` (strips `<>"'`, control chars, caps length), *and* numeric fields are parsed/validated server-side (grade whitelist, price > 0, battery 0–100, image URL must be http(s)://).
- **Prompt injection sweep:** this application contains **no LLM call and no prompt template anywhere**. The “AI condition explainer” is a deterministic Python function that interpolates grade/battery/inspector-note into fixed sentence templates. Inspector notes are admin-entered, length-capped, HTML-stripped on save, and Jinja-escaped on output — they cannot become instructions to any model, shell, SQL or browser context. There are no `|safe` filters, no `eval/exec`, no shell/os.system calls, and no user-controlled template strings in the codebase (all templates are literals in `app.py`).
- **Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, restrictive `Content-Security-Policy` on every response.

## Secrets
`DATABASE_URL` lives only in environment/` .env.local` (gitignored). Demo account passwords are documented demo credentials, not production secrets — change them before any real deployment.

## Known limitations (demo)
Payment is not processed on this deployment (never enter real card details); single-process Flask dev server locally; rate limiting/login throttling not implemented — add before production.
