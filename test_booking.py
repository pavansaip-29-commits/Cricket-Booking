"""Run:  python test_booking.py   (prints OK if every check passes)"""
import os, tempfile
import booking as B

assert B.price("Pavilion", 2) == (7000, 350, 7350)
assert B.luhn_ok("4242424242424242") and not B.luhn_ok("4242424242424241")
assert B.check_details("Ravi", "9876543210") == "" and B.check_details("R", "123")
assert B.check_payment("UPI", {"upi": "ravi@okbank"}) == "" and B.check_payment("UPI", {"upi": "ravi"})
good = {"card": "4242 4242 4242 4242", "exp": "12/35", "cvv": "123", "cname": "Ravi"}
assert B.check_payment("Card", good) == ""
assert B.check_payment("Card", {**good, "exp": "01/20"}) == "This card has expired."
assert B.pay_label("Card", good) == "Card ending 4242"

store = B.LocalStore(os.path.join(tempfile.mkdtemp(), "b.json"))
free = sorted(set(f"{r}{c}" for r in B.ROWS for c in range(1, 11)) - store.taken("m1", "Pavilion"))[:2]
t = B.make_booking(store, "m1", "Pavilion", free, "Ravi", "9876543210", "UPI ravi@okbank")
assert t["amount"] == 7350 and store.by_phone("9876543210")[0]["id"] == t["id"]
try:
    B.make_booking(store, "m1", "Pavilion", free, "Sam", "9123456780", "UPI sam@okbank")
    raise SystemExit("double booking was allowed!")
except B.SeatTaken:
    pass
print("OK - all checks passed")
