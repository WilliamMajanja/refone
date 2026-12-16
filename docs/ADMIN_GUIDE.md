# ReFone — Admin Guide (Wiki)

© 2026 Kanwaljeet Singh. All rights reserved.

Login as an `admin`-role account (demo: admin@refone.in / admin123) and open **Admin**. Every admin page *and* every admin form POST re-checks `role='admin'` on the server.

## Listings
- **Add a listing:** brand, model, grade A/B/C, battery %, storage GB, colour, warranty months, price ₹, image URL (must start http(s)://), inspector notes. New listings appear on the store immediately, stock = 1.
- **Edit:** change price and/or grade of an *available* listing inline (sold listings are locked).

## Orders
All orders with buyer email, items and totals. Clicking an order number opens the customer view.

## Returns
Pending requests show the customer's reason. **Approve** or **Reject**; the customer sees the status on their order page. (Returns are only submittable within 7 days of delivery.)

## Sell-your-phone requests
Requests arrive with the fixed quote that was shown to the customer, plus their notes.

## Quote table
Update a quote price inline, or add a new model+condition row. Changes take effect immediately on `/sell`. Quote model names must match what customers pick from the table.
