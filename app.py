#!/usr/bin/env python3
"""Timesheet Clarity: local web app for hours and invoicing. Needs only Python 3.9+ (no packages).

    python3 app.py            then open http://localhost:8765
Data lives in timesheet.db next to this file; a daily copy goes to backups/.
"""
import base64, csv, getpass, hashlib, hmac, io, ipaddress, json, os, re, secrets, signal, sqlite3, sys, threading, time, webbrowser
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse, urlsplit

from calendars import CALENDARS, holidays
from pdf import timesheet_pdf

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("TIMESHEET_DB", os.path.join(HERE, "timesheet.db"))
PORT = int(os.environ.get("TIMESHEET_PORT", "8765"))
HOSTS = {"localhost:%d" % PORT, "127.0.0.1:%d" % PORT}

# Server mode, for a NAS or home server (see README): other devices can connect, so a password is required.
LISTEN = os.environ.get("TIMESHEET_LISTEN", "127.0.0.1")
SERVER = LISTEN not in ("127.0.0.1", "localhost")
NAMES = {n.strip().lower() for n in os.environ.get("TIMESHEET_NAMES", "").split(",") if n.strip()}
BACKUP_DAYS = max(1, int(os.environ.get("TIMESHEET_BACKUP_DAYS", "7")))
PASSWORD_FILE = os.path.join(os.path.dirname(os.path.abspath(DB)), "password.txt")
SESSION_DAYS = 30
MAX_BODY = 2000000

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
  billing TEXT NOT NULL CHECK(billing IN('month','quarter')), active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS client_rates(client_id INTEGER NOT NULL REFERENCES clients(id), start TEXT NOT NULL,
  rate REAL NOT NULL, PRIMARY KEY(client_id, start));
CREATE TABLE IF NOT EXISTS locations(code INTEGER PRIMARY KEY, label TEXT NOT NULL, meaning TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS km_rates(start TEXT PRIMARY KEY, stop TEXT NOT NULL, rate REAL NOT NULL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS invoices(id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL REFERENCES clients(id),
  number TEXT NOT NULL DEFAULT '', date TEXT, imported INTEGER NOT NULL DEFAULT 0, amount REAL);
CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, date TEXT NOT NULL,
  client_id INTEGER NOT NULL REFERENCES clients(id), hours REAL NOT NULL, rate REAL NOT NULL,
  custom_rate INTEGER NOT NULL DEFAULT 0,
  location INTEGER NOT NULL REFERENCES locations(code), km REAL NOT NULL DEFAULT 0, km_rate REAL NOT NULL DEFAULT 0,
  expense REAL NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '', invoice_id INTEGER REFERENCES invoices(id));
CREATE INDEX IF NOT EXISTS entries_date ON entries(date);
"""


class Login:
    """One password for the whole tool. Only a salted hash is stored, next to the database."""
    sessions = {}      # token -> (end time, password hash it was made with)
    failures = []      # times of recent wrong passwords
    lock = threading.Lock()

    @staticmethod
    def stored():
        try:
            with open(PASSWORD_FILE) as f:
                return f.read().strip()
        except FileNotFoundError:
            return ""

    @staticmethod
    def make(password, salt=None, rounds=600000):
        salt = salt or secrets.token_hex(16)
        key = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), rounds)
        return "%d$%s$%s" % (rounds, salt, key.hex())

    @classmethod
    def enter(cls, password):
        """A session token for the right password. Five wrong ones block everyone for a minute."""
        with cls.lock:   # one at a time, so guessing in parallel does not help
            now = time.time()
            cls.failures[:] = [t for t in cls.failures if t > now - 60]
            if len(cls.failures) >= 5:
                raise Bad("Too many wrong passwords. Wait a minute and try again.")
            stored = cls.stored()
            rounds, salt, _ = stored.split("$") if stored else (1, "00", "")
            if not stored or not hmac.compare_digest(cls.make(str(password)[:1000], salt, int(rounds)), stored):
                cls.failures.append(now)
                raise Bad("Wrong password.")
            cls.sessions = {t: v for t, v in cls.sessions.items() if v[0] > now}
            token = secrets.token_urlsafe(32)
            cls.sessions[token] = (now + SESSION_DAYS * 86400, stored)
            return token

    @classmethod
    def valid(cls, token):
        end, stored = cls.sessions.get(token, (0, ""))
        return end > time.time() and stored == cls.stored()   # a new password ends all sessions


def set_password():
    first = getpass.getpass("New password (at least 12 characters): ")
    if len(first) < 12:
        sys.exit("Too short. Nothing was changed.")
    if getpass.getpass("Repeat it: ") != first:
        sys.exit("The two are not the same. Nothing was changed.")
    with open(os.open(PASSWORD_FILE + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(Login.make(first))
    os.replace(PASSWORD_FILE + ".new", PASSWORD_FILE)
    print("Password saved. Everyone has to log in again.")


class Bad(Exception):
    """A problem to show to the user."""


def connect():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def rows(c, sql, *a):
    return [dict(r) for r in c.execute(sql, a)]


def number(v, name, low=0, high=1e7):
    try:
        n = float(str(v if v not in (None, "") else 0).strip().replace(",", "."))
    except ValueError:
        raise Bad("%s is not a number." % name)
    if not low <= n <= high:   # also rejects NaN
        raise Bad("%s must be between %g and %g." % (name, low, high))
    return n


def amount(v):
    """What was really invoiced, excluding VAT. Empty means: the total of the lines.
    Reads 3240, 3240,50, 3.240 and 3.240,50 the Belgian way."""
    v = re.sub(r"[\s\u20ac]", "", str(v if v is not None else ""))
    if not v:
        return None
    if "," in v or re.fullmatch(r"\d{1,3}(\.\d{3})+", v):
        v = v.replace(".", "")
    return number(v, "Invoiced amount")


def day(v, name="Date"):
    try:
        d = date.fromisoformat(str(v))
    except ValueError:
        raise Bad("%s is not a valid date." % name)
    return d.isoformat()


def one(c, table, key, value, what):
    r = c.execute("SELECT * FROM %s WHERE %s=?" % (table, key), (value,)).fetchone()
    if not r:
        raise Bad("Unknown %s." % what)
    return r


def entries(c, where="1", *a):
    out = rows(c, """SELECT e.*, k.name AS client, l.label AS location_label, l.meaning AS location_name FROM entries e
        JOIN clients k ON k.id=e.client_id JOIN locations l ON l.code=e.location
        WHERE %s ORDER BY e.date, k.name, e.id""" % where, *a)
    for e in out:
        e["hours_eur"] = e["hours"] * e["rate"]
        e["km_eur"] = e["km"] * e["km_rate"]
        e["total"] = e["hours_eur"] + e["km_eur"] + e["expense"]
    return out


def client_rate(c, client, d):
    """The rate period that covers a date: the last one starting on or before it."""
    r = c.execute("SELECT rate FROM client_rates WHERE client_id=? AND start<=? ORDER BY start DESC LIMIT 1",
                  (client["id"], d)).fetchone()
    if not r:
        raise Bad("No hourly rate for %s on %s. Add a rate period under Settings." % (client["name"], nice(d)))
    return r["rate"]


def km_rate_on(c, d):
    r = c.execute("SELECT rate FROM km_rates WHERE ? BETWEEN start AND stop", (d,)).fetchone()
    if not r:
        raise Bad("No km rate for %s yet. Add that quarter under Settings." % nice(d))
    return r["rate"]


def nice(d):
    return "/".join(reversed(d.split("-")))


def country(c):
    """Whose public holidays to use: a code from calendars.py, or '' for none."""
    r = c.execute("SELECT value FROM settings WHERE key='country'").fetchone()
    return r["value"] if r else "BE"


def known_country(v):
    v = str(v or "")
    if v and v not in CALENDARS:
        raise Bad("Unknown country.")
    return v


def save_country(c, b):
    c.execute("INSERT OR REPLACE INTO settings VALUES('country',?)", (known_country(b.get("value")),))


def state(c):
    hol = {}
    for y in range(2020, date.today().year + 6):
        hol.update(holidays(country(c), y))
    img = logo(c)
    return {"today": date.today().isoformat(), "entries": entries(c), "holidays": hol,
            "clients": rows(c, "SELECT * FROM clients ORDER BY name COLLATE NOCASE"),
            "rates": rows(c, "SELECT * FROM client_rates ORDER BY client_id, start"),
            "locations": rows(c, "SELECT * FROM locations ORDER BY code"),
            "km_rates": rows(c, "SELECT * FROM km_rates ORDER BY start DESC"),
            "invoices": rows(c, "SELECT * FROM invoices"),
            "company": company(c), "logo": hashlib.sha256(img).hexdigest()[:12] if img else "",
            "country": country(c),
            "server": SERVER,
            "countries": [[k, v[0]] for k, v in CALENDARS.items()], "settings": {r["key"]: r["value"] for r in c.execute("SELECT * FROM settings WHERE key<>'logo'")}}


def open_entry(c, i):
    e = one(c, "entries", "id", i, "entry")
    if e["invoice_id"]:
        raise Bad("This line is already invoiced. Undo the invoice first to change it.")
    return e


def save_entry(c, b):
    d = day(b.get("date"))
    client = one(c, "clients", "id", b.get("client_id"), "client")
    one(c, "locations", "code", b.get("location"), "location")
    km = number(b.get("km"), "Km")
    km_rate = km_rate_on(c, d) if km else 0
    custom = b.get("rate") not in (None, "")   # a rate typed on the line itself wins over the client's rate
    rate = number(b["rate"], "Rate") if custom else client_rate(c, client, d)
    v = (d, client["id"], number(b.get("hours"), "Hours", 0, 24), rate, int(custom), b["location"], km, km_rate,
         number(b.get("expense"), "Other cost"), str(b.get("note") or "").strip()[:500])
    if b.get("id"):
        open_entry(c, b["id"])
        c.execute("UPDATE entries SET date=?,client_id=?,hours=?,rate=?,custom_rate=?,location=?,km=?,km_rate=?,expense=?,note=? "
                  "WHERE id=?", v + (b["id"],))
    else:
        cur = c.execute("INSERT INTO entries(date,client_id,hours,rate,custom_rate,location,km,km_rate,expense,note) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?)", v)
        return cur.lastrowid
    return b["id"]


def delete_entry(c, b):
    open_entry(c, b.get("id"))
    c.execute("DELETE FROM entries WHERE id=?", (b["id"],))


def fill(c, b):
    """Same hours on every weekday in a range, skipping public holidays and days this client already has."""
    d, stop = date.fromisoformat(day(b.get("start"), "From")), date.fromisoformat(day(b.get("stop"), "To"))
    if stop < d or (stop - d).days > 366:
        raise Bad("Pick a range of at most one year, with To after From.")
    if not number(b.get("hours"), "Hours", 0, 24):
        raise Bad("Enter the hours per day.")
    off = known_country(b["country"]) if "country" in b else country(c)
    while d <= stop:
        if d.weekday() < 5 and d.isoformat() not in holidays(off, d.year) and not c.execute("SELECT 1 FROM entries WHERE date=? AND client_id=?",
                                             (d.isoformat(), b.get("client_id"))).fetchone():
            save_entry(c, {"date": d.isoformat(), "client_id": b.get("client_id"), "hours": b["hours"],
                           "location": b.get("location")})
        d += timedelta(days=1)


def make_invoice(c, b):
    ids = sorted(set(b.get("entry_ids") or []))
    if not ids:
        raise Bad("Select at least one line.")
    client = {open_entry(c, i)["client_id"] for i in ids}
    if len(client) > 1:
        raise Bad("An invoice can only hold lines of one client.")
    cur = c.execute("INSERT INTO invoices(client_id,number,date,amount) VALUES(?,?,?,?)",
                    (client.pop(), str(b.get("number") or "").strip()[:60], day(b.get("date"), "Invoice date"),
                     amount(b.get("amount"))))
    c.executemany("UPDATE entries SET invoice_id=? WHERE id=?", [(cur.lastrowid, i) for i in ids])


def update_invoice(c, b):
    one(c, "invoices", "id", b.get("id"), "invoice")
    c.execute("UPDATE invoices SET number=?, date=?, amount=? WHERE id=?",
              (str(b.get("number") or "").strip()[:60], day(b["date"]) if b.get("date") else None,
               amount(b.get("amount")), b["id"]))


def undo_invoice(c, b):
    one(c, "invoices", "id", b.get("id"), "invoice")
    c.execute("UPDATE entries SET invoice_id=NULL WHERE invoice_id=?", (b["id"],))
    c.execute("DELETE FROM invoices WHERE id=?", (b["id"],))


def save_client(c, b):
    name = str(b.get("name") or "").strip()
    if not name:
        raise Bad("Enter a client name.")
    if b.get("billing") not in ("month", "quarter"):
        raise Bad("Choose monthly or quarterly.")
    if c.execute("SELECT 1 FROM clients WHERE name=? COLLATE NOCASE AND id<>?", (name, b.get("id") or 0)).fetchone():
        raise Bad("There is already a client called %s." % name)
    v = (name, b["billing"], 1 if b.get("active", True) else 0)
    if b.get("id"):
        c.execute("UPDATE clients SET name=?,billing=?,active=? WHERE id=?", v + (b["id"],))
    else:
        cur = c.execute("INSERT INTO clients(name,billing,active) VALUES(?,?,?)", v)
        save_rate(c, {"client_id": cur.lastrowid, "start": b.get("start"), "rate": b.get("rate")})


def reprice(c, client):
    """Apply the rate periods to lines not invoiced yet. Invoiced lines and rates typed on a line stay."""
    for e in rows(c, "SELECT id,date FROM entries WHERE client_id=? AND invoice_id IS NULL AND custom_rate=0", client["id"]):
        c.execute("UPDATE entries SET rate=? WHERE id=?", (client_rate(c, client, e["date"]), e["id"]))


def save_rate(c, b):
    client = one(c, "clients", "id", b.get("client_id"), "client")
    if b.get("rate") in (None, ""):
        raise Bad("Enter the hourly rate.")
    c.execute("INSERT OR REPLACE INTO client_rates VALUES(?,?,?)",
              (client["id"], day(b.get("start"), "From"), number(b["rate"], "Rate")))
    reprice(c, client)


def delete_rate(c, b):
    client = one(c, "clients", "id", b.get("client_id"), "client")
    c.execute("DELETE FROM client_rates WHERE client_id=? AND start=?", (client["id"], b.get("start")))
    reprice(c, client)


def logo(c):
    r = c.execute("SELECT value FROM settings WHERE key='logo'").fetchone()
    return base64.b64decode(r["value"]) if r else None


def save_logo(c, b):
    """The page sends a small PNG it made from the chosen image. Empty removes the logo."""
    if not b.get("png"):
        c.execute("DELETE FROM settings WHERE key='logo'")
        return
    try:
        data = base64.b64decode(b["png"], validate=True)
    except (ValueError, TypeError):
        data = b""
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) > 1000000:
        raise Bad("This image could not be used as a logo.")
    c.execute("INSERT OR REPLACE INTO settings VALUES('logo',?)", (base64.b64encode(data).decode(),))


def save_default_client(c, b):
    """'' = the client used last, 'all' = the overview, otherwise a client id."""
    v = str(b.get("value") or "")
    if v not in ("", "all"):
        one(c, "clients", "id", v, "client")
    c.execute("INSERT OR REPLACE INTO settings VALUES('default_client',?)", (v,))


def company(c):
    r = c.execute("SELECT value FROM settings WHERE key='company'").fetchone()
    return r["value"] if r else "Energy Clarity BV"


def save_company(c, b):
    name = str(b.get("value") or "").strip()[:80]
    if not name:
        raise Bad("Enter a company name.")
    c.execute("INSERT OR REPLACE INTO settings VALUES('company',?)", (name,))


def save_km(c, b):
    start, stop = day(b.get("start"), "From"), day(b.get("stop"), "To")
    if stop < start:
        raise Bad("To must be after From.")
    if c.execute("SELECT 1 FROM km_rates WHERE start<=? AND stop>=? AND start<>?", (stop, start, start)).fetchone():
        raise Bad("This period overlaps with an existing one.")
    c.execute("INSERT OR REPLACE INTO km_rates VALUES(?,?,?)", (start, stop, number(b.get("rate"), "Rate", 0.0001, 10)))
    reprice_km(c)


def delete_km(c, b):
    c.execute("DELETE FROM km_rates WHERE start=?", (b.get("start"),))
    reprice_km(c)


def reprice_km(c):
    for e in rows(c, "SELECT id,date FROM entries WHERE km>0 AND invoice_id IS NULL"):
        c.execute("UPDATE entries SET km_rate=? WHERE id=?", (km_rate_on(c, e["date"]), e["id"]))


ACTIONS = {"entry": save_entry, "entry/delete": delete_entry, "fill": fill, "invoice": make_invoice,
           "invoice/update": update_invoice, "invoice/undo": undo_invoice, "client": save_client,
           "rate": save_rate, "rate/delete": delete_rate, "default_client": save_default_client, "company": save_company, "logo": save_logo,
           "country": save_country, "km": save_km, "km/delete": delete_km}


def month_pdf(c, q):
    month = q.get("month", "")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise Bad("Unknown month.")
    client = one(c, "clients", "id", q.get("client"), "client")
    lines = [e for e in entries(c, "e.client_id=? AND substr(e.date,1,7)=?", client["id"], month)
             if e["hours"] or e["total"]]
    if not lines:
        raise Bad("No hours for %s in %s." % (client["name"], month))
    name = "Timesheet %s %s.pdf" % (re.sub(r"[^\w .-]", "", client["name"]), month)
    return name, timesheet_pdf(company(c), client["name"], month, lines, q.get("amounts") == "1", q.get("comments") == "1")


def all_csv(c):
    """Semicolons and decimal commas, so Dutch-locale Excel opens it directly."""
    f = io.StringIO()
    w = csv.writer(f, delimiter=";", lineterminator="\r\n")
    w.writerow(["Date", "Client", "Hours", "Rate (EUR/h)", "Hours (EUR)", "Location", "Km",
                "Km (EUR)", "Other cost (EUR)", "Total (EUR)", "Comment", "Invoiced", "Invoice number", "Invoice date"])
    inv = {i["id"]: i for i in rows(c, "SELECT * FROM invoices")}
    n = lambda x: ("%.4f" % x).rstrip("0").rstrip(".").replace(".", ",")
    # A leading quote stops Excel from running text such as =1+1 as a formula.
    t = lambda s: "'" + s if s[:1] in "=+-@" and s else s
    for e in entries(c):
        i = inv.get(e["invoice_id"])
        w.writerow([e["date"], t(e["client"]), n(e["hours"]), n(e["rate"]), n(e["hours_eur"]),
                    t(e["location_name"]), n(e["km"]), n(e["km_eur"]), n(e["expense"]), n(e["total"]), t(e["note"]),
                    "yes" if i else "no", t(i["number"]) if i else "", (i["date"] or "") if i else ""])
    return "Timesheet export %s.csv" % date.today().isoformat(), f.getvalue().encode("utf-8-sig")


class Handler(BaseHTTPRequestHandler):
    stop = False
    timeout = 60   # seconds a connection may stay silent

    def reply(self, code, body, kind="application/json", name=None, cookie=None):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        if cookie:
            https = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
            self.send_header("Set-Cookie", cookie + "; Path=/; HttpOnly; SameSite=Strict" + https)
        if name:
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(name))
        self.end_headers()
        self.wfile.write(body)

    def known_address(self):
        """Only answer to our own address, so other websites cannot reach the data through the browser."""
        host = self.headers.get("Host", "").lower()
        if host in HOSTS:
            return True
        if not SERVER:
            return False
        try:
            name = urlsplit("//" + host).hostname or ""
            if name in NAMES:
                return True
            ipaddress.ip_address(name)   # a plain IP address cannot be faked by another website
            return True
        except ValueError:
            return False

    def token(self):
        m = re.search(r"(?:^|;\s*)timesheet=([\w-]+)", self.headers.get("Cookie", ""))
        return m.group(1) if m else ""

    def body(self):
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 <= size <= MAX_BODY:
            raise Bad("This is too large.")
        data = json.loads(self.rfile.read(size))
        if not isinstance(data, dict):
            raise Bad("Unexpected data.")
        return data

    def login_page(self):
        with open(os.path.join(HERE, "login.html"), "rb") as f:
            page = f.read()
        self.reply(200, page.replace(b"{{READY}}", b"yes" if Login.stored() else b"no"), "text/html; charset=utf-8")

    def handle_request(self, work):
        if not self.known_address():
            hint = "Open the app by its IP address, or add this name to TIMESHEET_NAMES." if SERVER else \
                "Open the app at http://localhost:%d" % PORT
            return self.reply(403, {"error": hint})
        if SERVER and not Login.valid(self.token()):
            if self.command == "GET" and urlparse(self.path).path == "/":
                return self.login_page()
            return self.reply(401, {"error": "You are logged out. Reload the page and log in again."})
        c = connect()
        try:
            with c:
                result = work(c)
            self.reply(*result)
        except Bad as e:
            self.reply(400, {"error": str(e)})
        except Exception as e:
            sys.stderr.write("Error: %r\n" % e)
            self.reply(500, {"error": "Something went wrong: %s" % e})
        finally:
            c.close()

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}

        def work(c):
            if u.path == "/":
                with open(os.path.join(HERE, "index.html"), "rb") as f:
                    return 200, f.read(), "text/html; charset=utf-8"
            if u.path == "/api/state":
                return 200, state(c)
            if u.path == "/logo":
                img = logo(c)
                return (200, img, "image/png") if img else (404, {"error": "No logo"})
            if u.path == "/pdf":
                name, data = month_pdf(c, q)
                return 200, data, "application/pdf", name
            if u.path == "/csv":
                name, data = all_csv(c)
                return 200, data, "text/csv; charset=utf-8", name
            return 404, {"error": "Not found"}
        self.handle_request(work)

    def log_in_or_out(self, name):
        if not self.known_address() or self.headers.get("Content-Type") != "application/json":
            return self.reply(403, {"error": "Not allowed."})
        try:
            if name == "logout":
                Login.sessions.pop(self.token(), None)
                return self.reply(200, {}, cookie="timesheet=; Max-Age=0")
            token = Login.enter(self.body().get("password") or "")
            self.reply(200, {}, cookie="timesheet=%s; Max-Age=%d" % (token, SESSION_DAYS * 86400))
        except Bad as e:
            self.reply(400, {"error": str(e)})
        except ValueError:
            self.reply(400, {"error": "Unexpected data."})

    def do_POST(self):
        path = urlparse(self.path).path[len("/api/"):]
        if SERVER and path in ("login", "logout"):
            return self.log_in_or_out(path)

        def work(c):
            name = urlparse(self.path).path[len("/api/"):]
            action = ACTIONS.get(name)
            if not action and (name != "stop" or SERVER):
                return 404, {"error": "Not found"}
            if self.headers.get("Content-Type") != "application/json":
                return 415, {"error": "JSON only"}
            if name == "stop":
                self.stop = True
                return 200, {}
            saved = action(c, self.body())
            return 200, dict(state(c), saved=saved)
        self.handle_request(work)
        if self.stop:   # the page has its answer; same effect as Ctrl+C
            threading.Thread(target=self.server.shutdown).start()

    def log_message(self, *a):
        pass


# Code, short name (on PDFs and in lists) and full name (when choosing, and in the CSV).
# Lines store only the code, which is never shown.
LOCATIONS = [(10, "Remote", "Remote"), (20, "Head office", "Head office, large client"),
             (21, "Head office (short)", "Head office, large client (short stop)"),
             (25, "Other site", "Other site, large client"),
             (30, "Head office", "Small client, any site"),
             (40, "External", "External visit")]
# Names from earlier versions, replaced by the ones above. Names changed by the user stay.
OLD_LOCATIONS = {"Thuiswerk / Remote", "Hoofdkantoor grote klant (vaste locatie)", "Hoofdkantoor grote klant (korte stop)",
                 "Andere vestiging grote klant", "Hoofdkantoor kleine klant of andere locatie kleine klant",
                 "Extern bezoek (relatie / eindklant)", "Remote / working from home", "Head office, large client",
                 "Head office, large client (short stop)", "Other site of a large client",
                 "Head office or other site of a small client", "External visit (relation or end customer)"}


def setup():
    c = connect()
    c.executescript(SCHEMA)
    if "amount" not in [r["name"] for r in c.execute("PRAGMA table_info(invoices)")]:   # databases from before this field
        c.execute("ALTER TABLE invoices ADD COLUMN amount REAL")
    if not c.execute("SELECT 1 FROM locations").fetchone():
        c.executemany("INSERT INTO locations VALUES(?,?,?)", LOCATIONS)
        c.execute("INSERT OR IGNORE INTO settings VALUES('company','My company')")
    for code, label, meaning in LOCATIONS:
        r = c.execute("SELECT * FROM locations WHERE code=?", (code,)).fetchone()
        if r and r["meaning"] in OLD_LOCATIONS and (r["label"], r["meaning"]) != (label, meaning):
            c.execute("UPDATE locations SET label=?, meaning=? WHERE code=?", (label, meaning, code))
    c.commit()
    c.close()


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"   # on Windows this would let two copies share the port


def backup():
    """A copy of the database when the newest one is BACKUP_DAYS old. Keeps the last 60."""
    folder = os.path.join(os.path.dirname(os.path.abspath(DB)), "backups")
    os.makedirs(folder, exist_ok=True)
    made = sorted(f for f in os.listdir(folder) if re.fullmatch(r"timesheet-\d{4}-\d\d-\d\d\.db", f))
    if made and (date.today() - date.fromisoformat(made[-1][10:20])).days < BACKUP_DAYS:
        return
    target = os.path.join(folder, "timesheet-%s.db" % date.today().isoformat())
    a, b = sqlite3.connect(DB, timeout=30), sqlite3.connect(target + ".new")
    a.backup(b)
    a.close(), b.close()
    os.replace(target + ".new", target)
    for old in made[:-59]:
        os.remove(os.path.join(folder, old))


def keep_backing_up():
    while True:
        time.sleep(3600)
        try:
            backup()
        except Exception as e:
            sys.stderr.write("Backup failed: %r\n" % e)


def interrupt(*_):
    raise KeyboardInterrupt


if __name__ == "__main__":
    if "--set-password" in sys.argv:
        sys.exit(set_password())
    show = not SERVER and "--no-browser" not in sys.argv
    setup()
    backup()
    url = "http://localhost:%d" % PORT
    try:
        server = Server((LISTEN, PORT), Handler)
    except OSError:
        print("Port %d is in use, so the app is probably already running. Opening %s" % (PORT, url))
        if show:
            webbrowser.open(url)
        sys.exit(1 if SERVER else 0)
    signal.signal(signal.SIGTERM, interrupt)   # how Docker stops a program
    threading.Thread(target=keep_backing_up, daemon=True).start()
    if SERVER:
        print("Timesheet Clarity running for other devices on port %d" % PORT)
        if not Login.stored():
            print("No password yet. Set one with: python app.py --set-password")
    else:
        print("Timesheet Clarity running at %s  (Ctrl+C stops it)" % url)
    if show:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    server.server_close()
    print("Stopped. You can close this window.")
