# ReFone — Checked refurbished phones, each one unique

**Live URL:** https://snappy-oxygen-333hpml.tmp.now (temporary Vercel deployment — claim it below to make permanent; claim link expires with the deployment, so claim promptly and update this line with the claimed project URL)
**Claim deployment:** https://vercel.com/claim-deployment?code=d3ee7c7c-99c1-4976-8aa0-2544c3e1b035
**GitHub:** https://github.com/WilliamMajanja/refone — pushed with the locally logged-in `gh` account; transfer to `kawalsun-ux` via repo Settings → Danger Zone → Transfer ownership before submitting.

## Demo logins (documented demo accounts, not production secrets)
- Shopper: `shopper@refone.in` / `shopper123`
- Admin: `admin@refone.in` / `admin123`

## Tech stack
- **Frontend/backend:** Next.js 15 (App Router, server components + route handlers), React 19
- **Database:** Neon Postgres (project `refone`, region `aws-ap-southeast-1`), `@neondatabase/serverless` driver, explicit parameterised SQL
- **Auth:** scrypt password hashing (`node:crypto`), DB-backed sessions + httpOnly cookie, `role` column (`user`/`admin`) checked server-side on every page/action
- **Hosting:** Vercel (live URL above)
- **AI condition explainer:** generates 3 plain bullets from grade + battery health + inspector notes (server-side, deterministic fallback wording per grade/battery band)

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

## Run locally
```bash
npm install
# put DATABASE_URL=... (Neon) in .env.local
npm run seed   # creates schema + 28 listings + demo users
npm run dev
```
Build plan: see `PLAN.md`. Agent rules: see `CLAUDE.md`. Session logs: `logs/`.
