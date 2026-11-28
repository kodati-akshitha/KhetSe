# KhetSe - Direct Farmer-to-Consumer Marketplace (Full Stack)

Frontend: HTML, CSS, JavaScript | Backend: Python, FastAPI, SQLAlchemy | Database: SQLite (local demo) or MySQL

## Folder structure
```
khetse-fullstack/
├── database/schema.sql          MySQL tables (optional, the app can create them)
├── backend/
│   ├── requirements.txt
│   ├── .env.example             copy to .env and edit
│   ├── uploads/                 product photos are saved here
│   └── app/
│       ├── main.py              starts FastAPI and serves the frontend
│   ├── database.py          SQLite/MySQL connection
│       ├── models.py            tables as Python classes
│       ├── schemas.py           checks for incoming data
│       ├── security.py          JWT login token and role check
│       ├── routers/             auth.py, products.py, orders.py
│       └── services/            notify.py (SMS, email), ai_fill.py (voice text to fields)
└── frontend/
    ├── index.html
    ├── css/style.css
    └── js/                      api.js, core.js, auth.js, customer.js, farmer.js, main.js
```

## How to run
1. Install Python 3.10+.
2. In the backend folder:
   ```
   cd backend
   python -m venv venv
   venv\Scripts\activate          (Windows)   or   source venv/bin/activate   (Mac/Linux)
   pip install -r requirements.txt
   copy .env.example .env         (Windows)   or   cp .env.example .env
   ```
   SQLite is used by default; no database server setup is needed. To use MySQL, configure `DATABASE_URL` in `.env` and create the database with `database/schema.sql`.
3. Start the server (inside the backend folder):
   ```
   uvicorn app.main:app --reload
   ```
4. Open http://127.0.0.1:8000 for the app and http://127.0.0.1:8000/docs for the API.

## Local demo data
- On startup, the app adds sample farmer/customer accounts and six products to the SQLite database if they are missing.
- Demo farmer phone numbers: `9000000091`, `9000000092`, `9000000093`. Demo customer: `9000000099`.
- Without Twilio settings and with `DEV_MODE=1`, request an OTP and use the development code shown in the app. Set `DEV_OTP_CODE` to a six-digit value for a fixed local test code; this bypasses SMS and is ignored when `DEV_MODE=0`. With Twilio configured and no fixed test code, the OTP is sent by SMS and is not shown in the app. Product photos are stored locally in `backend/uploads/`.
- Farmers can create, view, edit, and remove products. New products and edits are saved in the local database.

## Test flow
1. Register one farmer and one customer (use two different phone numbers).
2. Log in as the farmer. Check the phone for the SMS code, or use the development code when running without Twilio.
3. Add a product with a photo. Try the voice button or type: tomatoes, 40 kg, 30 rupees per kg.
4. Log out, log in as the customer, add to cart, pay, and place the order.
5. Log in as the farmer again and move the order through the status steps.
6. Log in as the customer to see tracking and the SMS and email messages.

## Real SMS, email and payment
- The local catalog is seeded with 15 vegetables and 15 fruits in the same SQL database.
- Email: fill SMTP_* in `backend/.env` (for Gmail use an app password).
- SMS: in `backend/.env`, set `TWILIO_ACCOUNT_SID` and either `TWILIO_AUTH_TOKEN` or the `TWILIO_API_KEY_SID` / `TWILIO_API_KEY_SECRET` pair. Also configure exactly one `TWILIO_FROM` number or `TWILIO_MESSAGING_SERVICE_SID`. With Twilio configured, OTPs are sent by SMS and not returned in API responses. Set `DEV_MODE=0` to require real SMS/email delivery. For local testing, `DEV_OTP_CODE` can provide a fixed OTP in dev mode; it bypasses the SMS provider and is ignored in production mode.
- Payment: set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET in `backend/.env` using Razorpay test credentials. Online checkout verifies the payment signature and capture with Razorpay before creating paid orders. Cash on delivery remains available.
