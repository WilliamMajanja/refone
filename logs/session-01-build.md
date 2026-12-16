# Session log — ReFone build (export summary, secrets stripped)
- Started from empty folder. Wrote PLAN.md and CLAUDE.md before coding.
- Created Neon Postgres project `refone` (aws-ap-southeast-1) via Neon MCP: create_project + get_connection_string. Connection string kept only in .env.local (gitignored) and later Vercel env — never committed.
- Built Next.js App Router store: listings from DB, filters (brand/grade/storage/max price/search/sort), product page with grade guide + AI explainer bullets, DB-backed cart (qty 1 per unique phone), fake-payment checkout with transactional sold-claim, per-user order history (IDOR-safe), 7-day returns, sell-your-phone fixed quotes, compare up to 3, role-guarded admin (add/edit listings, orders, returns, quote table), geolocation address fill.
- Seed: 28 listings / 6 brands, admin + shopper demo accounts, quote table, one delivered demo order for returns testing.
- Verification: npm run build + seed counts + live-URL click-through test list in README.
- Note: submitter GitHub account is kawalsun-ux; local gh was logged in as another account — repo pushed under whichever account gh allows; re-push as kawalsun-ux if needed.
