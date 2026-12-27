"""Writes the monthly timesheet as a PDF, without any packages."""
from datetime import date

# Helvetica character widths (ASCII 32-126), needed to right-align and shorten text.
REG = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556,
       556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278,
       500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278,
       469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556,
       333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]
BOLD = [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556,
       556, 556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278,
       556, 722, 611, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333,
       584, 556, 333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611,
       389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584]
MONTHS = "January February March April May June July August September October November December".split()
DAYS = "Mon Tue Wed Thu Fri Sat Sun".split()
LEFT, RIGHT, TOP, BOTTOM = 50, 545, 790, 70


def width(s, size, bold=False):
    t = BOLD if bold else REG
    return sum(t[ord(ch) - 32] if 32 <= ord(ch) < 127 else 556 for ch in s) * size / 1000


def num(x, digits=2):
    """1234.5 -> 1.234,50"""
    return "{:,.{}f}".format(x, digits).translate(str.maketrans(",.", ".,"))


def wrap(s, room, size=9.5):
    out = [""]
    for word in s.split():
        t = (out[-1] + " " + word).strip()
        if width(t, size) <= room:
            out[-1] = t
            continue
        while width(word, size) > room:   # a single word longer than the column
            n = len(word)
            while width(word[:n], size) > room:
                n -= 1
            out.append(word[:n])
            word = word[n:]
        out.append(word)
    return out if out[0] or len(out) == 1 else out[1:]


class Page:
    def __init__(self):
        self.ops = []

    def text(self, x, y, s, size=9.5, bold=False, right=False, grey=0.1, room=None):
        s = str(s)
        if room and width(s, size, bold) > room:
            while s and width(s + "...", size, bold) > room:
                s = s[:-1]
            s += "..."
        if right:
            x -= width(s, size, bold)
        raw = s.encode("cp1252", "replace").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
        self.ops.append(b"BT %.2f g /%s %.1f Tf %.2f %.2f Td (%s) Tj ET"
                        % (grey, b"F2" if bold else b"F1", size, x, y, raw))

    def line(self, y, grey=0.8, weight=0.5):
        self.ops.append(b"%.2f G %.2f w %d %.2f m %d %.2f l S" % (grey, weight, LEFT, y, RIGHT, y))


def timesheet_pdf(company, client, month, lines, amounts=False, comments=False):
    year, m = int(month[:4]), int(month[5:])
    # (title, x, right-aligned, room, value)
    if amounts:
        cols = [("Date", 50, 0, 95, "date"), ("Hours", 175, 1, 40, "hours"), ("Location", 195, 0, 90, "loc"),
                ("Rate", 330, 1, 60, "rate"), ("Hours EUR", 405, 1, 70, "hours_eur"),
                ("Travel/other", 475, 1, 65, "extra"), ("Total EUR", 545, 1, 65, "total")]
    else:
        cols = [("Date", 50, 0, 95, "date"), ("Client", 155, 0, 165, "client"), ("Performed hours", 405, 1, 80, "hours"),
                ("Location", 430, 0, 115, "loc")]
    if comments and not amounts:   # the comment takes the place of the repeated client name
        cols = [("Date", 50, 0, 95, "date"), ("Hours", 175, 1, 40, "hours"), ("Location", 195, 0, 100, "loc"),
                ("Comment", 305, 0, 240, "note")]
    pages, page, y = [], None, 0

    def header(p, y):
        for title, x, right, room, _ in cols:
            p.text(x, y, title, 8.5, True, right, 0.35)
        p.line(y - 6, 0.3, 0.8)
        return y - 21

    def fresh():
        p = Page()
        pages.append(p)
        return p

    page = fresh()
    page.text(LEFT, TOP - 8, "Timesheet", 20, True)
    page.text(RIGHT, TOP - 4, company, 10, True, True, room=330)
    page.text(LEFT, TOP - 42, "Client", 8.5, grey=0.45)
    page.text(LEFT, TOP - 56, client, 11, True, room=220)
    page.text(290, TOP - 42, "Period", 8.5, grey=0.45)
    page.text(290, TOP - 56, "%s %d" % (MONTHS[m - 1], year), 11, True)
    page.text(RIGHT, TOP - 42, "Total hours", 8.5, right=True, grey=0.45)
    page.text(RIGHT, TOP - 56, num(sum(e["hours"] for e in lines)), 11, True, True)
    y = header(page, TOP - 92)
    for e in lines:
        notes = wrap(e.get("note", ""), 240) if comments and not amounts else [""]
        if y - 12 * (len(notes) - 1) < BOTTOM:
            page = fresh()
            y = header(page, TOP - 8)
        d = date.fromisoformat(e["date"])
        v = {"date": "%s %s" % (DAYS[d.weekday()], d.strftime("%d/%m/%Y")), "client": e["client"], "note": e.get("note", ""),
             "hours": num(e["hours"]), "loc": e["location_label"], "rate": num(e["rate"]),
             "hours_eur": num(e["hours_eur"]), "total": num(e["total"]),
             "extra": num(e["km_eur"] + e["expense"]) if e["km_eur"] + e["expense"] else ""}
        for _, x, right, room, key in cols:
            if key == "note":
                for i, t in enumerate(notes):
                    page.text(x, y - 12 * i, t)
            else:
                page.text(x, y, v[key], right=right, room=room)
        y -= 12 * (len(notes) - 1)
        page.line(y - 5.5, 0.88, 0.4)
        y -= 18
    if y < BOTTOM:
        page = fresh()
        y = TOP - 8
    page.line(y + 12.5, 0.3, 0.8)
    s = lambda k: num(sum(e[k] for e in lines))
    totals = {"date": "Total", "hours": s("hours"), "hours_eur": s("hours_eur"), "total": s("total"),
              "extra": num(sum(e["km_eur"] + e["expense"] for e in lines))}
    for _, x, right, room, key in cols:
        if key in totals:
            page.text(x, y - 2, totals[key], bold=True, right=right)
    if amounts:
        page.text(LEFT, y - 22, "Amounts in EUR, excluding VAT.", 8, grey=0.45)
    for i, p in enumerate(pages):
        p.text(RIGHT, 35, "%d / %d" % (i + 1, len(pages)), 8, right=True, grey=0.45)
        p.text(LEFT, 35, "%s, %s %d" % (client, MONTHS[m - 1], year), 8, grey=0.45, room=350)
    return build(pages, company, "Timesheet %s %s" % (client, month))


def build(pages, company, title):
    n = len(pages)
    font = "<</Type/Font/Subtype/Type1/BaseFont/%s/Encoding/WinAnsiEncoding>>"
    objs = [b"<</Type/Catalog/Pages 2 0 R>>",
            ("<</Type/Pages/Count %d/Kids[%s]>>" % (n, " ".join("%d 0 R" % (6 + 2 * i) for i in range(n)))).encode(),
            (font % "Helvetica").encode(), (font % "Helvetica-Bold").encode(),
            b"<</Title<FEFF" + title.encode("utf-16-be").hex().encode() + b">/Author<FEFF" + company.encode("utf-16-be").hex().encode() + b">>>"]
    for i, p in enumerate(pages):
        body = b"\n".join(p.ops)
        objs.append(("<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents %d 0 R"
                     "/Resources<</Font<</F1 3 0 R/F2 4 0 R>>>>>>" % (7 + 2 * i)).encode())
        objs.append(b"<</Length %d>>stream\n%s\nendstream" % (len(body), body))
    out, at = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
    for i, o in enumerate(objs):
        at.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i + 1, o)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % a for a in at)
    out += b"trailer<</Size %d/Root 1 0 R/Info 5 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)
