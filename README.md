# Billing System — Mini Project

## Summary

Small billing system built with FastAPI, SQLModel and PostgreSQL.
Features:

* Product model with `product_id`, `name`, `stock`, `unit_price`, `tax_percent`
* Seed script to add sample products
* Billing page (Jinja template) to create bills (Page 1)
* `/api/generate-bill` endpoint: computes totals, saves sale and items, updates stock, generates invoice PDF, schedules email sending (async)
* Invoice PDF stored at `app/static/invoices/invoice_{sale_id}.pdf`
* PostgreSQL used for persistence (production-like)

## Assumptions

* The `.env` file is used to store `DATABASE_URL` and optional SMTP settings.
* If SMTP settings are not set, email sending is skipped.
* Currency is INR; rounding strategy: round(net_total) to nearest rupee.
* Denominations available are fixed: 500, 50, 20, 10, 5, 2, 1.

## Setup (Ubuntu / Linux Mint)

1. Clone repo and cd into it:

```bash
git clone <your-repo-url> billing-mini
cd billing-mini
```

2. Create venv and activate:

```bash
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create `.env` in project root with this content:

```
DATABASE_URL=postgresql+psycopg2://billinguser:billinguser@localhost:5432/billingdb
# optional: SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS
```

5. Ensure PostgreSQL user/database exist (run as postgres user):

```bash
sudo -u postgres psql -c "CREATE USER billinguser WITH PASSWORD 'billinguser';" 2>/dev/null || true
sudo -u postgres psql -c "CREATE DATABASE billingdb OWNER billinguser;" 2>/dev/null || true
sudo -u postgres psql -c "ALTER USER billinguser WITH PASSWORD 'billinguser';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE billingdb TO billinguser;"
sudo -u postgres psql -c "ALTER SCHEMA public OWNER TO billinguser;"
```

6. Seed sample data:

```bash
source venv/bin/activate
python -m scripts.generate_sample_data
```

7. Run app:

```bash
uvicorn app.main:app --reload
```

Open browser:

* UI: [http://127.0.0.1:8000/](http://127.0.0.1:8000/) (Page 1)
* API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## How to test

* Use Swagger UI to POST `/api/generate-bill` with payload:

```json
{
  "customer_email":"demo@example.com",
  "items":[{"product_id":"P001","quantity":2}],
  "denominations":{"_500":1,"_50":0,"_20":0,"_10":0,"_5":0,"_2":0,"_1":0},
  "cash_paid":3000
}
```

* Check `app/static/invoices/` for the generated `invoice_{sale_id}.pdf`
* Check Postgres tables (`product`, `sale`, `saleitem`) for records.

## What to include in submission

* Public GitHub repo URL
* Screenshots: Page 1, Page 2, Swagger, psql output
* Short README explaining assumptions and how to run

## Next improvements (optional)

* Implement a Page 2 HTML render (so result shows in browser before/after PDF)
* Add an endpoint `GET /purchases?email=...` and `GET /purchases/{id}` to view past purchases
* Add Alembic migrations for schema evolution
* Add unit tests for `crud.compute_totals` and denomination algorithm

---


