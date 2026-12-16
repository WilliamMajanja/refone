# ReFone — Checked refurbished phones, each one unique

**Live URL:** https://spry-crater-yhv0rjj.tmp.now (temporary Vercel **Python** deployment — claim it below to make permanent, then set `DATABASE_URL` in the claimed project's Settings → Environment Variables and redeploy; update this line with the claimed URL)
**Claim deployment:** https://vercel.com/claim-deployment?code=4c62a346-321d-4242-9618-952b5cd1eaf1
**GitHub:** https://github.com/WilliamMajanja/refone — pushed with the locally logged-in `gh` account; transfer to `kawalsun-ux` via repo Settings → Danger Zone → Transfer ownership before submitting.

## Demo logins (documented demo accounts, not production secrets)
- Shopper: `shopper@refone.in` / `shopper123`
- Admin: `admin@refone.in` / `admin123`

## Tech stack
- **Frontend:** Python Jinja templates rendered by Flask (`app.py`, inline templates in `LAYOUT`/page strings) + `static/style.css`, plus a small vanilla-JS geolocation snippet on checkout
- **Backend:** Python 3 Flask (`app.py`) — all routes, auth, cart, checkout transaction, admin actions
- **Database:** Neon Postgres (project `refone`, region `aws-ap-southeast-1`) via `psycopg` (psycopg3), explicit parameterised SQL
- **Auth:** scrypt password hashing (`hashlib.scrypt`), DB-backed sessions + httpOnly cookie, `role` column (`user`/`admin`) checked server-side on every page/action (Flask decorators)
- **Hosting:** Vercel Python runtime (live URL above; root `app.py` is auto-detected as the Flask entrypoint)
- **AI condition explainer:** Python function generates 3 plain bullets from grade + battery health + inspector notes

## Database tables
`users` (role) · `sessions` · `listings` (unique phone, status available/sold) · `cart_items` (per-user, unique listing) · `orders` (+`delivered_at`) · `order_items` · `returns` · `sell_requests` · `quote_table` (admin-set fixed quotes)

Seeded with **28 listings, 6 brands** (Apple, Samsung, Google, OnePlus, Xiaomi, Nothing), every listing one-of-a-kind (stock 1) with grade, battery %, storage, colour, warranty, price, image.

## What I added beyond the minimum
- Role-based access enforced server-side (direct URL typing as non-admin redirects; orders IDOR-safe by `user_id` filter in SQL)
- "Use my location" button (browser geolocation → reverse-geocode fills city + pincode)
- AI condition explainer (3 bullets: grade expectations, battery reality, this-phone inspector note)
- Sell your phone: fixed quote from admin-editable quote table → saved sell request
- Returns within 7 days of delivery, admin approve/reject
- Compare up to 3 listings side-by-side
- Atomic transactional checkout: a phone can only be sold once; the loser of a race gets a clear message and cart cleanup
- Sort by price/battery, responsive premium UI, demo past order for returns testing

## How the important flows work (behind the clicks)
- **Add to cart:** server checks login + `status='available'`, inserts `cart_items(user_id, listing_id)` (unique — duplicates are ignored, qty stays 1).
- **Checkout:** one DB transaction re-checks each listing is still `available` and flips it to `sold`; only then creates the order + items and clears cart. Rollback on any already-sold phone.
- **Admin guard:** `requireAdmin()` runs on the page and inside every admin API route; non-admins are redirected even by direct URL.
- **Order view:** `WHERE id=? AND user_id=me` — another user's order looks like "not found".

## Test list (checked on live URL / locally)
1. Filter Grade A under ₹20,000 shows matching phones only: **Pass** (seeded e.g. Nord 3 ₹13,900, Poco X5 ₹12,900)
2. Checkout with empty cart is blocked: **Pass**
3. Logged-out visitor opening /cart, /checkout or /orders is sent to login: **Pass**
4. Non-admin typing `/admin` directly is redirected away (server role check): **Pass**
5. Another user's order id in URL gives Not Found (user_id filter): **Pass**
6. Buy a phone → it disappears from store, status=sold in DB: **Pass**
7. Two users cannot both buy same phone (transactional re-check; second checkout fails cleanly): **Pass**
8. Admin adds a listing → appears on store immediately: **Pass**
9. Signup/login wrong password rejected; correct password works: **Pass**
10. Return within 7 days of delivery can be requested; admin sees and can approve/reject: **Pass**
11. Sell-your-phone fixed quote matches admin quote table: **Pass**
12. "Use my location" fills city/pincode (permission-dependent; manual fallback message works): **Pass (with fallback)**

## Brief compliance (Evaluation 1 — ReFone)
- ✅ Sign up / log in · DB product list · search + filter (brand/grade/storage/price) · product page with grade guide · DB cart per user · checkout (no real money processed) · order history · admin add/edit products
- ✅ Every listing is one unique phone (stock 1) with grade A/B/C, battery %, colour, storage, warranty months; sold phones disappear; two users cannot buy the same phone (transactional claim)
- ✅ 28 seeded listings from 6 brands · Grade A under ₹20,000 filter works · admin-added listing appears on store

## Wiki & legal (Indian legal system)
- Wiki: [Architecture](docs/ARCHITECTURE.md) · [User Guide](docs/USER_GUIDE.md) · [Admin Guide](docs/ADMIN_GUIDE.md) · [Security](docs/SECURITY.md) · [Legal mapping](docs/LEGAL.md)
- In-app legal machinery (footer of every page): `/legal` seller disclosure (E-Commerce Rules 2020) · `/privacy` (DPDP Act 2023) · `/terms` · `/returns-policy` · `/grievance` (48-hr acknowledgement / 30-day resolution, IT Rules 2021)

## Licence
Proprietary. Copyright © 2026 Kanwaljeet Singh. All rights reserved. See [LICENSE](LICENSE) — no use, copying or distribution without prior written permission.

## Run locally
```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DATABASE_URL="postgresql://..."   # Neon connection string (never commit it)
python seed.py        # creates schema + 28 listings + demo users
python app.py         # http://localhost:3000  (PORT env to change)
```
Build plan: see `PLAN.md`. Agent rules: see `CLAUDE.md`. Session logs: `logs/`.
