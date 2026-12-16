# CLAUDE.md — ReFone rules for Claude Code

## Project
ReFone: refurbished phones store. Every listing is ONE unique phone (stock 1).
Stack: **Python** — Flask backend (`app.py`) + Jinja frontend templates + Neon Postgres via psycopg3. Deployed on Vercel (Python runtime).

## Non-negotiable rules
- Never commit secrets. DATABASE_URL, passwords, keys live only in `.env.local` / Vercel env. `.env*` is gitignored.
- Every listing: brand, model, grade (A|B|C), battery_health %, storage_gb, colour, warranty_months, price (INR), image_url, notes, status (`available`|`sold`).
- Sold listings must disappear from store and cannot be bought twice. Checkout must be transactional: re-check `status='available'` inside the transaction and fail loudly if already sold.
- Auth: passwords hashed with scrypt (node:crypto), sessions are DB rows + httpOnly cookie.
- Authorization is server-side on EVERY page and action: cart/checkout/orders require login; /admin requires role='admin' even if URL typed directly; orders filtered by user_id in SQL (no IDOR).
- Cart is DB-backed per user. Unique phones => quantity is always 1; adding twice = friendly message, not qty 2.
- No real payments. Payment is not processed on this deployment; never collect real card details here.
- Keep SQL parameterized. No string interpolation of user input.
- UI: plain English, INR prices, grade guide on product page, mobile responsive.

## Demo accounts (seeded, documented in README — not secrets)
admin@refone.in / admin123   •   shopper@refone.in / shopper123

## Workflow
1. Plan in PLAN.md before big features. 2. Small steps, verify with build + real requests.
3. After changes: `npm run build`, seed if schema changed, test the 8 flows in README test list.
4. Save session logs under logs/ for submission (secrets stripped).
