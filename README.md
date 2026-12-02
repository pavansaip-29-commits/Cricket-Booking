# Boundary – Cricket Ticket Booking App

## 1. Abstract
Booking cricket tickets by phone or at the counter is slow, and fans cannot see which seats are free.
Boundary is a web application where a fan picks a match, chooses seats on a stadium seat map, pays
(UPI, card or net banking) and receives a ticket with a booking ID. Bookings are stored in a database so
that every user sees the same seat availability, and a seat can never be sold twice.

## 2. Problem Statement
Manual ticket booking causes queues, double-booked seats and no way to check availability online.

## 3. Objectives
- Show upcoming matches with date, venue and price
- Let users choose seats from a live seat map (max 6 per booking)
- Validate user details and payment inputs
- Prevent two people booking the same seat
- Issue a downloadable ticket and let users find it again by mobile number

## 4. System Architecture
User -> Streamlit UI (`app.py`) -> Booking logic (`booking.py`) -> Storage:
Supabase database (shared, online) or local JSON file (offline fallback).

| File | Purpose |
|---|---|
| `app.py` | Web interface (Streamlit): matches, seat map, details, payment, ticket, my tickets |
| `booking.py` | Prices, validation, seat rules, storage classes |
| `schema.sql` | Database tables for Supabase |
| `test_booking.py` | Automatic tests of the logic |
| `web_version/index.html` | Standalone version (single file, local storage) for GitHub Pages |

## 5. Methodology
| Part | Technique | Why |
|---|---|---|
| Seat map | 6 rows x 10 seats per stand, buttons per seat | Simple and clear to use |
| No double booking | Database primary key on (match, stand, seat) | The database itself rejects a seat taken twice |
| Card check | Luhn algorithm + expiry + CVV rules | Catches mistyped card numbers |
| Payment | Simulated (demo) | A real gateway needs a business account |
| Security | Card number and CVV are never saved | Only the last 4 digits appear on the ticket |

## 6. Setup & Run
1. Install Python 3.10+, then in this folder run:
```
pip install -r requirements.txt
streamlit run app.py
```
2. It works immediately using a local file `bookings.json`.

### Connect Supabase (shared database)
1. Create a free project at supabase.com.
2. SQL Editor -> paste `schema.sql` -> Run.
3. Settings -> API: copy the Project URL and the publishable key.
4. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste both values.
5. Run the app again. The sidebar shows "Storage: Supabase".

### Deploy for everyone
Streamlit Community Cloud (share.streamlit.io): connect your GitHub repository, choose `app.py`,
and paste the two secrets in the app's Secrets settings. Do not upload `secrets.toml` to GitHub.

## 7. Testing
`python test_booking.py` checks prices, validation, the card checksum and double-booking protection.
Test card for the demo: 4242 4242 4242 4242, any future expiry, any CVV.

## 8. Results (fill in after running)
| Test | Expected | Result |
|---|---|---|
| Book 2 seats | Ticket with ID and total incl. 5% fee | |
| Book the same seats again | Rejected: "seats were just sold" | |
| Expired card | Error message | |

## 9. Limitations
- Payment is simulated; no real money moves.
- The database policies in `schema.sql` are open for demo use; anyone with the public key could read bookings. A real system needs user login.
- Sold seats shown at the start are sample data.

## 10. Future Work
Real payment gateway (Razorpay), user login, email/SMS tickets, QR code tickets, admin page to add matches, refunds.

## 11. References
- Streamlit documentation – docs.streamlit.io
- Supabase documentation – supabase.com/docs
- Luhn algorithm (ISO/IEC 7812)
