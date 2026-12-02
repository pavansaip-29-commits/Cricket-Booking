"""Boundary - core booking logic (no UI code).
Works offline with a local JSON file, or online with Supabase when
SUPABASE_URL and SUPABASE_KEY are provided."""
import json, os, random, re, string, zlib
from datetime import datetime

MATCHES = [
    {"id": "m1", "home": "Chennai Lions", "away": "Mumbai Mariners", "venue": "Riverside Stadium", "city": "Chennai", "when": "19 Dec 2026, 7:30 PM", "format": "T20"},
    {"id": "m2", "home": "Delhi Dynamos", "away": "Kolkata Knights", "venue": "Eden Gardens Arena", "city": "Kolkata", "when": "26 Dec 2026, 2:00 PM", "format": "ODI"},
    {"id": "m3", "home": "Bengaluru Bulls", "away": "Hyderabad Hawks", "venue": "Garden City Ground", "city": "Bengaluru", "when": "3 Jan 2027, 7:00 PM", "format": "T20"},
    {"id": "m4", "home": "India A", "away": "Australia A", "venue": "Sunrise Oval", "city": "Visakhapatnam", "when": "10 Jan 2027, 9:30 AM", "format": "Test, Day 1"},
]
STANDS = {"Pavilion": 3500, "Club House": 2200, "Lower Stand": 1200, "Upper Stand": 600}
BANKS = ["State Bank of India", "HDFC Bank", "ICICI Bank", "Axis Bank", "Indian Bank"]
ROWS, COLS, MAX_SEATS, FEE_RATE = "ABCDEF", 10, 6, 0.05


class SeatTaken(Exception):
    pass


def match_by_id(mid):
    return next(m for m in MATCHES if m["id"] == mid)


def price(stand, n):
    sub = STANDS[stand] * n
    fee = round(sub * FEE_RATE)
    return sub, fee, sub + fee


def pre_sold(mid, stand):
    """Sample 'already sold' seats so the map looks realistic (same every run)."""
    return {f"{r}{c}" for r in ROWS for c in range(1, COLS + 1)
            if zlib.crc32(f"{mid}{stand}{r}{c}".encode()) % 100 < 28}


# ---------- validation ----------
def luhn_ok(num):
    total = 0
    for i, ch in enumerate(reversed(num)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def check_details(name, phone):
    if len(name.strip()) < 2:
        return "Enter your full name."
    if not re.fullmatch(r"[6-9]\d{9}", phone.strip()):
        return "Enter a valid 10-digit mobile number."
    return ""


def check_payment(method, f):
    if method == "UPI":
        if not re.fullmatch(r"[\w.\-]{2,}@[A-Za-z]{2,}", f.get("upi", "").strip()):
            return "Enter a valid UPI ID, like name@bank."
    elif method == "Card":
        num = re.sub(r"\s", "", f.get("card", ""))
        if not re.fullmatch(r"\d{13,19}", num) or not luhn_ok(num):
            return "Card number is not valid."
        m = re.fullmatch(r"(\d{2})/(\d{2})", f.get("exp", "").strip())
        if not m or not 1 <= int(m[1]) <= 12:
            return "Enter the expiry as MM/YY."
        y, mo = 2000 + int(m[2]) + (int(m[1]) == 12), int(m[1]) % 12 + 1
        if datetime(y, mo, 1) <= datetime.now():
            return "This card has expired."
        if not re.fullmatch(r"\d{3,4}", f.get("cvv", "").strip()):
            return "Enter the 3 or 4 digit CVV."
        if len(f.get("cname", "").strip()) < 2:
            return "Enter the name on the card."
    elif not f.get("bank"):
        return "Choose your bank."
    return ""


def pay_label(method, f):
    if method == "UPI":
        return "UPI " + f["upi"].strip()
    if method == "Card":
        return "Card ending " + re.sub(r"\s", "", f["card"])[-4:]   # card number is never stored
    return "Net banking, " + f["bank"]


# ---------- storage ----------
class LocalStore:
    kind = "Local file (bookings.json) - only on this computer"

    def __init__(self, path="bookings.json"):
        self.path = path

    def _all(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def taken(self, mid, stand):
        s = pre_sold(mid, stand)
        for b in self._all():
            if b["match_id"] == mid and b["stand"] == stand:
                s.update(b["seats"])
        return s

    def save(self, b):
        if set(b["seats"]) & self.taken(b["match_id"], b["stand"]):
            raise SeatTaken()
        data = self._all() + [b]
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def by_phone(self, phone):
        return [b for b in self._all() if b["phone"] == phone]


class SupabaseStore:
    kind = "Supabase - shared online database"

    def __init__(self, url, key):
        from supabase import create_client
        self.db = create_client(url, key)
        self.db.table("bookings").select("id").limit(1).execute()   # fails early if setup is wrong

    def taken(self, mid, stand):
        rows = self.db.table("booked_seats").select("seat").eq("match_id", mid).eq("stand", stand).execute().data
        return pre_sold(mid, stand) | {r["seat"] for r in rows}

    def save(self, b):
        if set(b["seats"]) & pre_sold(b["match_id"], b["stand"]):
            raise SeatTaken()
        rows = [{"match_id": b["match_id"], "stand": b["stand"], "seat": s} for s in b["seats"]]
        try:   # the table's primary key rejects a seat that is already booked
            self.db.table("booked_seats").insert(rows).execute()
        except Exception as e:
            raise SeatTaken() from e
        self.db.table("bookings").insert(b).execute()

    def by_phone(self, phone):
        return self.db.table("bookings").select("*").eq("phone", phone).execute().data


def get_store(url=None, key=None):
    url, key = url or os.getenv("SUPABASE_URL"), key or os.getenv("SUPABASE_KEY")
    if url and key:
        try:
            return SupabaseStore(url, key)
        except Exception:
            pass                       # fall back to the local file
    return LocalStore()


def make_booking(store, mid, stand, seats, name, phone, pay_method):
    seats = sorted(set(seats))
    valid = {f"{r}{c}" for r in ROWS for c in range(1, COLS + 1)}
    if not 1 <= len(seats) <= MAX_SEATS or not set(seats) <= valid:
        raise ValueError(f"Choose 1 to {MAX_SEATS} valid seats.")
    b = {"id": "BND" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6)),
         "match_id": mid, "stand": stand, "seats": seats, "name": name.strip(), "phone": phone.strip(),
         "amount": price(stand, len(seats))[2], "pay_method": pay_method,
         "created_at": datetime.now().isoformat(timespec="seconds")}
    store.save(b)
    return b
