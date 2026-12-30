"""Business rules. Saari validation yahan code mein hai, AI par bharosa nahi."""
import csv, re, threading, uuid
from datetime import datetime, date, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

DATA = Path(__file__).parent / "data"
TZ = ZoneInfo("Asia/Karachi")
LOCK = threading.Lock()
FIELDS = {
    "orders": "order_id name email address items quantity total status created_at".split(),
    "reservations": "reservation_id name email date start_time party_size table_no status".split(),
    "complaints": "complaint_id order_id description status created_at".split(),
}
MENU = {  # code: (name, price)
    c: (n, int(p.replace(",", ""))) for c, n, p in re.findall(
        r"^\s*([SMBRDK]\d)\s+(.+?)\s{2,}([\d,]+)\s",
        (Path(__file__).parent / "knowledge_base.md").read_text(encoding="utf-8"), re.M)
}
FEES = {"clifton": 100, "dha": 150, "saddar": 200, "pechs": 250}
TABLES = {1: 2, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 4, 8: 6, 9: 6, 10: 10}

def now():
    return datetime.now(TZ).replace(tzinfo=None)

def read(name):
    path = DATA / f"{name}.csv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def append(name, row):
    DATA.mkdir(exist_ok=True)
    path = DATA / f"{name}.csv"
    new = not path.exists()
    # Excel formula injection se bachao
    row = {k: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
           for k, v in row.items()}
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS[name])
        if new:
            w.writeheader()
        w.writerow(row)

def new_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"

def check_contact(name, email):
    if not name.strip():
        raise ValueError("Name is required.")
    if not re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", email.strip()):
        raise ValueError("Invalid email address.")

def opening(day):
    return time(14) if day.weekday() == 4 else time(12)

def quote_order(name, email, address, area, items):
    """items: {code: quantity}. Kuch save nahi karta."""
    check_contact(name, email)
    t = now()
    if not opening(t.date()) <= t.time() <= time(22, 15):
        raise ValueError("Delivery orders are accepted only from opening time until 22:15.")
    if area.strip().lower() not in FEES:
        raise ValueError("We deliver only to Clifton, DHA, Saddar and PECHS.")
    if not address.strip():
        raise ValueError("Delivery address is required.")
    if not items:
        raise ValueError("No items given.")
    lines, subtotal = [], 0
    for code, qty in items.items():
        code = code.upper()
        if code not in MENU:
            raise ValueError(f"Item code {code} is not on the menu.")
        if not 1 <= qty <= 20:
            raise ValueError("Quantity must be 1 to 20. Larger orders need the manager.")
        item, price = MENU[code]
        lines.append(f"{qty} x {item} = Rs {qty * price}")
        subtotal += qty * price
    if subtotal < 800:
        raise ValueError(f"Minimum order is Rs 800; current subtotal is Rs {subtotal}.")
    fee = FEES[area.strip().lower()]
    return {
        "name": name.strip(), "email": email.strip(), "address": f"{address.strip()}, {area.strip()}",
        "items": "; ".join(f"{c.upper()} {MENU[c.upper()][0]} x{q}" for c, q in items.items()),
        "quantity": sum(items.values()), "lines": lines, "subtotal": subtotal,
        "delivery_fee": fee, "total": subtotal + fee,
    }

def save_order(quote):
    with LOCK:
        row = {k: quote[k] for k in FIELDS["orders"] if k in quote}
        row.update(order_id=new_id("ORD"), status="confirmed", created_at=now().isoformat(timespec="seconds"))
        append("orders", row)
    return row["order_id"]

def free_table(day, start, party):
    begin = datetime.combine(day, start)
    busy = {int(r["table_no"]) for r in read("reservations")
            if r["status"] == "confirmed" and r["date"] == day.isoformat()
            and abs(datetime.combine(day, time.fromisoformat(r["start_time"])) - begin) < timedelta(minutes=90)}
    fits = sorted((seats, no) for no, seats in TABLES.items() if seats >= party and no not in busy)
    return fits[0][1] if fits else None

def book_table(name, email, day_text, start_text, party):
    check_contact(name, email)
    try:
        day, start = date.fromisoformat(day_text), time.fromisoformat(start_text).replace(second=0)
    except ValueError:
        raise ValueError("Use date YYYY-MM-DD and time HH:MM (24 hour).")
    t = now()
    if datetime.combine(day, start) <= t:
        raise ValueError("That date or time is in the past.")
    if day > t.date() + timedelta(days=30):
        raise ValueError("Bookings are allowed up to 30 days ahead.")
    if not opening(day) <= start <= time(21, 30):
        raise ValueError(f"On that day reservations start between {opening(day):%H:%M} and 21:30.")
    if not 1 <= party <= 10:
        raise ValueError("Party size must be 1 to 10. Larger parties must contact the manager.")
    with LOCK:
        table = free_table(day, start, party)
        if table is None:
            slots, slot = [], datetime.combine(day, opening(day))
            while slot.time() <= time(21, 30):
                if slot > t and free_table(day, slot.time(), party):
                    slots.append(slot)
                slot += timedelta(minutes=30)
            wanted = datetime.combine(day, start)
            near = [f"{s:%H:%M}" for s in sorted(slots, key=lambda s: abs(s - wanted))[:3]]
            raise ValueError(f"No table free at that time. Available: {', '.join(near) or 'none that day'}.")
        rid = new_id("RES")
        append("reservations", dict(reservation_id=rid, name=name.strip(), email=email.strip(),
               date=day.isoformat(), start_time=f"{start:%H:%M}", party_size=party,
               table_no=table, status="confirmed"))
    return {"reservation_id": rid, "table_no": table, "date": day.isoformat(), "start_time": f"{start:%H:%M}"}

def add_complaint(order_id, description):
    order = next((o for o in read("orders") if o["order_id"] == order_id.strip().upper()), None)
    if order is None:
        raise ValueError("Order ID not found.")
    if now() - datetime.fromisoformat(order["created_at"]) > timedelta(hours=24):
        raise ValueError("Complaints must be made within 24 hours. Please contact the manager.")
    if not description.strip():
        raise ValueError("Please describe the problem.")
    with LOCK:
        cid = new_id("CMP")
        append("complaints", dict(complaint_id=cid, order_id=order["order_id"], description=description.strip(),
               status="open", created_at=now().isoformat(timespec="seconds")))
    return cid
