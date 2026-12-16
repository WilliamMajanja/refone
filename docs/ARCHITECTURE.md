# ReFone — Architecture Wiki

Owner/Licence: © 2026 Kanwaljeet Singh. All rights reserved. Proprietary — see `LICENSE`.

## Stack
Python only: Flask backend (`app.py`) + Jinja frontend templates (rendered inside `app.py`) + `static/style.css`; Neon Postgres via psycopg3; deployed on Vercel's Python runtime (`app.py` at repo root is the entrypoint).

## Request flow
Browser → Flask route → `current_user()` (session cookie → `sessions` JOIN `users`) → parameterised SQL → Jinja-rendered HTML. There is no separate API/frontend split and no LLM call anywhere.

## Database tables
| Table | Holds |
|---|---|
| `users` | name, email, scrypt `pw_hash`, `role` (`user`/`admin`) |
| `sessions` | token → user, 7-day expiry (deleted on logout) |
| `listings` | ONE unique phone: brand/model/grade A-C/battery %/storage/colour/warranty/price/image/notes, `status` available/sold |
| `cart_items` | (user_id, listing_id) — the user's DB cart; quantity is always 1 |
| `orders` | buyer, total, delivery name/address/city/pincode, payment status, `delivered_at` |
| `order_items` | order → listing + price snapshot |
| `returns` | order, reason, status requested/approved/rejected |
| `sell_requests` | user, model, condition, fixed quote, notes |
| `quote_table` | admin-set fixed quotes per model+condition |

## Key invariants (also in CLAUDE.md)
- Stock = 1. Checkout claims each listing with `UPDATE ... WHERE status='available'` inside one transaction; if any phone is already sold the whole order rolls back.
- Authorization is server-side on every route: `@login_required` / `@admin_required`, and order queries filter `WHERE user_id = me` (IDOR-safe).
- SQL is always parametrised. Jinja autoescaping is forced on; user text is additionally stripped by `sanitize_text()`.

## Run locally
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="postgresql://..."   # or .env.local (gitignored)
python seed.py && python app.py          # http://localhost:3000 (PORT env overrides)
```
