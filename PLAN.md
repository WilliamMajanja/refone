# ReFone — Build Plan (written before prompting)

## Steps in order
1. Scaffold Next.js (App Router) in empty folder; create Neon Postgres project `refone` in aws-ap-southeast-1.
2. Schema: users (role user/admin), sessions, listings (unique phone: grade A/B/C, battery %, colour, storage, warranty, price, image, status available/sold), cart_items (per user, unique listing), orders + order_items, returns, sell_requests, quote_table.
3. Seed 28 listings across 6+ brands (Apple, Samsung, OnePlus, Google, Xiaomi, Nothing), one admin + one shopper demo user.
4. Auth: signup/login with scrypt password hashing, httpOnly session cookie in DB. Server-side role checks on every protected page/action (not just UI hiding).
5. Store: database-driven list, search + filter by brand/grade/storage/max-price, sort.
6. Product page: grade guide (A/B/C explained), specs, AI condition explainer (3 plain bullets from grade+battery+notes; calls Neon AI Gateway if configured, rule fallback), Add to cart, Compare (up to 3).
7. Cart (DB per user, qty forced 1 because each phone is unique), Checkout (no real money processed, address + "Use my location" geolocation fill), atomic checkout: transaction marks listings sold so two users cannot buy same phone — loser gets clear error.
8. Orders: history per user only (IDOR-safe: query filters user_id), return request within 7 days of delivery, admin approve/reject.
9. Sell your phone: model+condition → fixed quote from admin-set quote_table; submit request.
10. Admin: add/edit listings, see all orders, manage returns, edit quote table. Server checks role=admin on page and every action.
11. Deploy to Vercel with DATABASE_URL env; verify on live URL in incognito; test list in README.
12. Push public GitHub repo with CLAUDE.md, PLAN.md, logs/, README.

## Decisions I made
- Next.js + Neon serverless driver; no ORM (explicit SQL is easier to explain in demo).
- Each listing stock = 1, enforced in DB schema/UI/checkout transaction, not just hidden.
- Session tokens stored in DB so admin can demo revocation/expiry by deleting a row.

## Amendment (submitter requirement: Python frontend + Python backend)
Steps 1/4/11 revised: Flask + Jinja Python app instead of Next.js; psycopg3 instead of the JS Neon driver; hashlib.scrypt (compatible with the seeded hashes) instead of node:crypto. All other steps, schema and features unchanged. The Python rebuild was re-verified end-to-end locally before redeploy.
