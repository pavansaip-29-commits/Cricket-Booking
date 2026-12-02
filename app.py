"""Boundary - Cricket Ticket Booking (Streamlit).  Run:  streamlit run app.py"""
import time
import streamlit as st
import booking as B

st.set_page_config(page_title="Boundary - Cricket Tickets", page_icon="🏏")


@st.cache_resource
def store():
    try:
        url, key = st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"]
    except Exception:
        url = key = None
    return B.get_store(url, key)


ss = st.session_state
for k, v in dict(step="home", mid=None, stand="Upper Stand", sel=[], name="", phone="", ticket=None).items():
    ss.setdefault(k, v)


def go(step):
    ss.step = step


def toggle(seat):
    if seat in ss.sel:
        ss.sel.remove(seat)
    elif len(ss.sel) < B.MAX_SEATS:
        ss.sel.append(seat)
    else:
        st.toast(f"You can book up to {B.MAX_SEATS} seats.")


def ticket_card(t):
    m = B.match_by_id(t["match_id"])
    with st.container(border=True):
        st.markdown(f"### 🎟️ {m['home']} vs {m['away']}")
        st.write(f"{m['format']} · {m['when']} · {m['venue']}, {m['city']}")
        st.write(f"**{t['stand']}** – seats **{', '.join(t['seats'])}**")
        st.write(f"Name: {t['name']} · Mobile: {t['phone']}")
        st.write(f"Booking ID: **{t['id']}** · Paid ₹{t['amount']:,} ({t['pay_method']})")


def home():
    st.subheader("Upcoming matches")
    for m in B.MATCHES:
        with st.container(border=True):
            st.markdown(f"### {m['home']} vs {m['away']}")
            st.caption(f"{m['format']} · {m['when']} · {m['venue']}, {m['city']} · from ₹{min(B.STANDS.values()):,}")
            if st.button("Book seats", key="b" + m["id"]):
                ss.mid, ss.sel, ss.step = m["id"], [], "seats"
                st.rerun()


def seats():
    m = B.match_by_id(ss.mid)
    st.button("‹ All matches", on_click=go, args=("home",))
    st.subheader(f"{m['home']} vs {m['away']}")
    st.selectbox("Stand", list(B.STANDS), key="stand", format_func=lambda s: f"{s} – ₹{B.STANDS[s]:,} per seat",
                 on_change=lambda: ss.update(sel=[]))
    taken = store().taken(m["id"], ss.stand)
    st.caption("✖ sold · red = your pick")
    for r in B.ROWS:
        cols = st.columns([0.7] + [1] * B.COLS)
        cols[0].write(f"**{r}**")
        for n in range(1, B.COLS + 1):
            s = f"{r}{n}"
            if s in taken:
                cols[n].button("✖", key="s" + s, disabled=True)
            else:
                on = s in ss.sel
                cols[n].button("✔" if on else str(n), key="s" + s, on_click=toggle, args=(s,),
                               type="primary" if on else "secondary")
    if ss.sel:
        st.write(f"**Seats:** {', '.join(sorted(ss.sel))}  ·  **Total with fee:** ₹{B.price(ss.stand, len(ss.sel))[2]:,}")
        st.button("Continue", type="primary", on_click=go, args=("details",))
    else:
        st.info(f"Tap seats to select them (up to {B.MAX_SEATS}).")


def details():
    st.button("‹ Change seats", on_click=go, args=("seats",))
    st.subheader("Your details")
    with st.form("details"):
        name = st.text_input("Full name", ss.name)
        phone = st.text_input("Mobile number (10 digits)", ss.phone, max_chars=10)
        if st.form_submit_button("Continue to payment"):
            ss.name, ss.phone = name.strip(), phone.strip()
            err = B.check_details(name, phone)
            if err:
                st.error(err)
            else:
                ss.step = "payment"
                st.rerun()


def payment():
    sub, fee, tot = B.price(ss.stand, len(ss.sel))
    st.button("‹ Edit details", on_click=go, args=("details",))
    st.subheader("Payment")
    st.write(f"Seats {', '.join(sorted(ss.sel))} in {ss.stand}: ₹{sub:,} + booking fee ₹{fee:,} = **₹{tot:,}**")
    method = st.radio("Pay with", ["UPI", "Card", "Net banking"], horizontal=True)
    f = {}
    with st.form("pay"):
        if method == "UPI":
            f["upi"] = st.text_input("UPI ID", placeholder="name@bank")
        elif method == "Card":
            f["card"] = st.text_input("Card number", placeholder="4242 4242 4242 4242")
            c1, c2 = st.columns(2)
            f["exp"] = c1.text_input("Expiry (MM/YY)", placeholder="08/29")
            f["cvv"] = c2.text_input("CVV", type="password", max_chars=4)
            f["cname"] = st.text_input("Name on card")
        else:
            f["bank"] = st.selectbox("Your bank", [""] + B.BANKS)
        pay = st.form_submit_button(f"Pay ₹{tot:,}", type="primary")
    st.caption("Demo mode: no real money moves. Test card 4242 4242 4242 4242, any future expiry, any CVV.")
    if not pay:
        return
    err = B.check_payment(method, f)
    if err:
        st.error(err)
        return
    done = False
    try:
        with st.spinner("Processing payment..."):
            time.sleep(1.5)
        ss.ticket = B.make_booking(store(), ss.mid, ss.stand, ss.sel, ss.name, ss.phone, B.pay_label(method, f))
        done = True
    except B.SeatTaken:
        ss.sel = []
        st.error("Some seats were just sold. Please choose again.")
        st.button("Choose seats", on_click=go, args=("seats",))
    if done:
        ss.sel, ss.step = [], "ticket"
        st.rerun()


def ticket():
    st.success("Booking confirmed")
    t = ss.ticket
    ticket_card(t)
    st.download_button("Download ticket", f"Boundary ticket {t['id']}\n{t['stand']} seats {', '.join(t['seats'])}\n"
                       f"{t['name']} {t['phone']}\nPaid Rs {t['amount']}\n", f"ticket_{t['id']}.txt")
    st.button("Book another match", on_click=go, args=("home",))


def mine():
    st.subheader("My tickets")
    phone = st.text_input("Enter the mobile number you booked with", max_chars=10)
    if phone:
        found = store().by_phone(phone.strip())
        if not found:
            st.info("No tickets found for this number.")
        for t in reversed(found):
            ticket_card(t)


st.title("🏏 Boundary")
page = st.sidebar.radio("Menu", ["Book tickets", "My tickets"])
st.sidebar.caption("Storage: " + store().kind)
if page == "My tickets":
    mine()
else:
    {"home": home, "seats": seats, "details": details, "payment": payment, "ticket": ticket}[ss.step]()
