# ReFone — Legal Wiki (Indian legal framework)

© 2026 Kanwaljeet Singh. All rights reserved. *General information, not legal advice.*

User-facing machinery lives in the app at `/legal`, `/privacy`, `/terms`, `/returns-policy`, `/grievance` (linked in the footer of every page). This wiki maps each page to its Indian statute:

| Page | Framework | What it implements |
|---|---|---|
| `/legal` | Consumer Protection (E-Commerce) Rules, 2020; CPA 2019 | Seller identity/contact disclosure, material product information (grade, battery, warranty shown per listing before purchase), jurisdiction/consumer forums |
| `/privacy` | DPDP Act, 2023 | Data fiduciary identity, categories of personal data, purpose/lawful basis, retention, data-principal rights (access/correction/erasure), grievance contact |
| `/terms` | Indian Contract Act, 1872 | Demo/no-contract disclaimer, refurbished-goods disclosure, account acceptable use, production pricing/invoice commitments |
| `/returns-policy` | CPA 2019; E-Commerce Rules 2020 (returns/refund policy disclosure) | 7-day-from-delivery return window (enforced in code), refund route/timeline (production), warranty scope, rejection grounds |
| `/grievance` | E-Commerce Rules 2020; IT Act 2000 + IT Rules 2021 | Named grievance officer (Kanwaljeet Singh, kawalsun@gmail.com), 48-hour acknowledgement, 30-day resolution |

## Enforcement in code (not just text)
- Return window: `make_return()` rejects requests >7 days after `orders.delivered_at` (server-side).
- Truthful listings: grade/battery/storage/colour/warranty are required listing fields shown on the product page before purchase.
- Grievance/privacy contact: kawalsun@gmail.com, published in the footer-linked pages.
- Production TODO before real trading: publish full registered address + GSTIN if applicable, issue tax invoices, add a PCI-DSS payment gateway for real payments, and take jurisdiction-specific legal advice.
