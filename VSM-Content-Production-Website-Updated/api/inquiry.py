import io, os, re, json, time, smtplib, hashlib
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse
from xml.sax.saxutils import escape
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib.styles import getSampleStyleSheet

FIELDS = [("name","Full Name",80),("mobile","Mobile Number",20),("whatsapp","WhatsApp Number",20),("instagram","Instagram ID",60),
          ("type","Customer Type",30),("business","Business / Creator Name",100),("city","City",60),("services","Services Required",300),
          ("budget","Monthly Budget",40),("description","Project Description",2000),("contact","Preferred Contact Method",20)]
OPTIONAL = {"instagram"}
HITS, SENT = {}, {}   # per server instance only

def validate(d):
    out = {}
    for key, label, limit in FIELDS:
        v = d.get(key, "")
        if isinstance(v, list): v = ", ".join(str(x) for x in v)
        v = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(v)).strip()
        if not v and key not in OPTIONAL: raise ValueError(label + " is required.")
        if len(v) > limit: raise ValueError(label + " is too long.")
        out[key] = v
    for key in ("mobile", "whatsapp"):
        if not re.fullmatch(r"\+?[\d\s-]{10,18}", out[key]): raise ValueError("Enter a valid " + key + " number.")
    if out["type"] not in ("Content Creator", "Business Owner"): raise ValueError("Choose a customer type.")
    return out

def rows(d, when):
    return [("Submitted (IST)", when)] + [(label, d[k] or "-") for k, label, _ in FIELDS]

def make_xlsx(data):
    wb = Workbook(); ws = wb.active; ws.title = "Inquiry"
    for col, (label, value) in enumerate(data, 1):
        h = ws.cell(1, col, label); h.font = Font(bold=True, color="FFFFFF"); h.fill = PatternFill("solid", fgColor="4B1D95")
        c = ws.cell(2, col, value); c.data_type = "s"  # never run customer text as a formula
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[2].height = 60
        ws.column_dimensions[h.column_letter].width = 52 if label == "Project Description" else (30 if label in ("Services Required", "Business / Creator Name") else 22)
    ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()

def make_pdf(data):
    buf, s = io.BytesIO(), getSampleStyleSheet()
    cell = lambda t: Paragraph(escape(t.replace("₹", "Rs ")).replace("\n", "<br/>"), s["BodyText"])
    table = Table([[cell(a), cell(b)] for a, b in data], colWidths=[125, 330])
    table.setStyle(TableStyle([("GRID",(0,0),(-1,-1),.5,colors.lightgrey),("BACKGROUND",(0,0),(0,-1),colors.HexColor("#F1EBFF")),("VALIGN",(0,0),(-1,-1),"TOP")]))
    SimpleDocTemplate(buf, title="VSM Client Inquiry").build([Paragraph("<font color='#4B1D95'>VSM CONTENT PRODUCTION</font>", s["Title"]),
        Paragraph("New client inquiry, Panipat, Haryana", s["Normal"]), Spacer(1,16), table])
    return buf.getvalue()

def build_email(d):
    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    data, stamp = rows(d, now.strftime("%d %b %Y, %I:%M %p")), now.strftime("%Y%m%d-%H%M%S")
    m = EmailMessage()
    m["Subject"] = "NEW CLIENT INQUIRY – VSM CONTENT PRODUCTION"
    m["From"] = os.environ["SMTP_USER"]
    m["To"] = os.environ.get("INQUIRY_TO", "vsm.contentproduction@gmail.com")
    m.set_content("A new customer has submitted an inquiry through the VSM Content Production website.\n\n"
                  "Please find the complete customer details attached in PDF and Excel format.")
    m.add_attachment(make_pdf(data), maintype="application", subtype="pdf", filename=f"VSM-inquiry-{stamp}.pdf")
    m.add_attachment(make_xlsx(data), maintype="application", subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet", filename=f"VSM-inquiry-{stamp}.xlsx")
    return m

def send(msg):
    required = ("SMTP_USER", "SMTP_PASS")
    missing = [name for name in required if not os.environ.get(name)]
    if missing: raise RuntimeError("Email configuration is incomplete: " + ", ".join(missing))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as s:
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"]); s.send_message(msg)

def process(body, ip):
    now = time.time()
    HITS[ip] = [t for t in HITS.get(ip, []) if now - t < 3600]
    if len(HITS[ip]) >= 5: return 429, "Too many requests. Please try again later."
    HITS[ip].append(now)
    if not isinstance(body, dict): return 400, "Invalid request."
    if body.get("website"): return 400, "Submission rejected."
    try:
        if float(body.get("elapsed", 0)) < 3: return 400, "Please wait a moment and submit again."
        d = validate(body)
    except ValueError as e: return 400, str(e)
    key = hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()
    if now - SENT.get(key, 0) < 600: return 200, "Already received."
    try: send(build_email(d))
    except Exception as e:
        print("Email failed:", type(e).__name__); return 502, "We could not send your inquiry. Please try again or message us on Instagram."
    SENT[key] = now
    return 200, "Sent."

class handler(BaseHTTPRequestHandler):
    def reply(self, code, message):
        out = json.dumps({"ok": code == 200, "message": message}).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff"); self.end_headers(); self.wfile.write(out)
    def do_POST(self):
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host"): return self.reply(403, "Not allowed.")
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 10000: return self.reply(400, "Invalid request.")
            body = json.loads(self.rfile.read(n))
        except Exception: return self.reply(400, "Invalid request.")
        self.reply(*process(body, self.headers.get("x-forwarded-for", self.client_address[0]).split(",")[0]))
