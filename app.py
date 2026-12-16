"""
ReFone — refurbished-phone store (Python Flask backend + Jinja frontend).

PROPRIETARY LICENCE
Copyright (c) 2026 Kanwaljeet Singh. All rights reserved.
This software is proprietary. No part of it may be used, copied, modified,
distributed, sublicensed or sold without the prior written permission of
Kanwaljeet Singh. See the LICENSE file in this repository for full terms.

Architecture (see docs/ARCHITECTURE.md):
  * Browser -> Flask routes (this file) -> Neon Postgres via psycopg3.
  * Auth: scrypt password hashes + DB-backed session tokens in an httpOnly cookie.
  * Every protected route checks login/role on the SERVER (never only in the UI).
  * SQL is always parametrised; Jinja autoescaping is forced ON; user text is
    sanitised on input (see sanitize_text) — there is no LLM prompt anywhere in
    this app, so there is no prompt-injection surface (see docs/SECURITY.md).
"""
import hashlib, hmac, os, secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
import psycopg
from psycopg.rows import dict_row
from flask import Flask, request, redirect, g, render_template_string, url_for, abort

app = Flask(__name__)
# Defence in depth: force HTML autoescaping even for string templates, so any
# user-supplied text (names, notes, return reasons) is escaped on output.
app.jinja_env.autoescape = True

def sanitize_text(value, max_len=500):
    """Strip HTML-significant chars, control chars and excess length from user text.

    This is input hygiene (XSS / stored-injection defence). Output is ALSO
    Jinja-escaped, and SQL is always parametrised, so three independent layers
    protect the page even if one is bypassed.
    """
    if value is None:
        return ""
    cleaned = "".join(ch for ch in str(value) if ch >= " " or ch in "\t")
    cleaned = cleaned.replace("<", "").replace(">", "").replace('"', "").replace("'", "")
    return cleaned.strip()[:max_len]

@app.after_request
def security_headers(resp):
    """Baseline browser hardening headers on every response."""
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    resp.headers.setdefault("Content-Security-Policy", "default-src 'self'; img-src 'self' https: data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'")
    return resp
DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    # Local / temporary-deployment fallback: read .env.local next to this file (gitignored, never committed).
    # On the permanent Vercel project, set DATABASE_URL in Project Settings → Environment Variables instead.
    try:
        for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env.local")):
            if line.startswith("DATABASE_URL="):
                DATABASE_URL = line.split("=", 1)[1].strip()
    except FileNotFoundError:
        pass
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL env var (or .env.local) is required")

def db():
    """Open a new psycopg3 connection to Neon Postgres (dict rows). Callers use it as a context manager."""
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)

def inr(n): return "₹" + f"{int(n):,}".replace(",", ",")  # simple grouping; en-IN below
def inr_in(n):
    """Format a rupee amount using Indian digit grouping (lakhs/crores style)."""
    s = str(int(n)); out = s
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]; parts = []
        while head: parts.insert(0, head[-2:]); head = head[:-2]
        out = ",".join(parts + [tail])
    return "₹" + out

def hash_pw(pw):
    """Hash a password with scrypt; stored format is 'salt_hex:hash_hex'."""
    salt = secrets.token_hex(16)
    h = hashlib.scrypt(pw.encode(), salt=salt.encode(), n=16384, r=8, p=1, dklen=64).hex()
    return f"{salt}:{h}"

def verify_pw(pw, stored):
    """Constant-time check of a password against a stored scrypt hash."""
    try:
        salt, h = stored.split(":")
        cand = hashlib.scrypt(pw.encode(), salt=salt.encode(), n=16384, r=8, p=1, dklen=64).hex()
        return hmac.compare_digest(h, cand)
    except Exception:
        return False

# ---------- auth helpers (server-side, DB sessions + role column) ----------
def current_user():
    """Resolve the session cookie to a user row, or return None when logged out/expired."""
    token = request.cookies.get("refone_session")
    if not token: return None
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT u.id,u.name,u.email,u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=%s AND s.expires_at>now()", (token,))
        return cur.fetchone()

@app.before_request
def load_user():
    """before_request hook: load g.user and the cart count for the header on every page."""
    g.user = current_user()
    g.cart_count = 0
    if g.user:
        with db() as c, c.cursor() as cur:
            cur.execute("SELECT count(*) n FROM cart_items WHERE user_id=%s", (g.user["id"],))
            g.cart_count = cur.fetchone()["n"]

def login_required(view):
    """Decorator: send logged-out visitors to /login (server-side, not just hidden links)."""
    @wraps(view)
    def wrapped(*a, **kw):
        if not g.user: return redirect("/login?next=" + request.path)
        return view(*a, **kw)
    return wrapped

def admin_required(view):
    """Decorator: only role='admin' may proceed; everyone else is redirected server-side."""
    @wraps(view)
    def wrapped(*a, **kw):
        if not g.user: return redirect("/login?next=" + request.path)
        if g.user["role"] != "admin": return redirect("/?denied=admin")
        return view(*a, **kw)
    return wrapped

def new_session(user_id):
    """Create a DB session row and return its token for the httpOnly cookie."""
    token = secrets.token_hex(32)
    with db() as c, c.cursor() as cur:
        cur.execute("INSERT INTO sessions(token,user_id,expires_at) VALUES(%s,%s,now()+interval '7 days')", (token, user_id))
        c.commit()
    return token

def set_session_cookie(resp, token):
    """Attach the session token as an httpOnly cookie (Secure only over https)."""
    resp.set_cookie("refone_session", token, httponly=True, samesite="Lax", path="/", max_age=7*86400,
                    secure=request.url.startswith("https://"))
    return resp

def explain(l):
    """AI-style condition explainer: 3 plain bullets from grade + battery + notes. Deterministic templating — no LLM prompt, so user notes cannot inject instructions."""
    grade_line = {"A": "Grade A — looks almost new: no visible scratches on screen or body in normal use.",
                  "B": "Grade B — lightly used: light marks may be visible if you look closely, but nothing that affects use.",
                  "C": "Grade C — well used: visible scratches/dents expected; fully checked and working, best value."}.get(l["grade"], "")
    b = l["battery_health"]
    batt = (f"Battery at {b}% health — expect a full day of normal use, minimal charging worries." if b >= 90 else
            f"Battery at {b}% health — comfortable for a day of calls, social media and photos; carry a charger for heavy travel days." if b >= 80 else
            f"Battery at {b}% health — will need charging sooner (roughly 60–75% of a new phone's day); fine if you charge nightly or carry a power bank.")
    notes_line = (f"Inspector's note for this exact phone: {l['notes']}. Covered by {l['warranty_months']}-month warranty." if l.get("notes")
                  else f"This exact {l['colour']} unit passed all 40 checks. Covered by {l['warranty_months']}-month warranty.")
    return [grade_line, batt, notes_line]

LAYOUT = """
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ReFone — Checked refurbished phones, each one unique</title><link rel="stylesheet" href="/static/style.css"></head><body>
<header class="top"><div class="topin"><a class="logo" href="/">Re<span>Fone</span></a>
<nav class="topnav"><a href="/">Store</a><a href="/sell">Sell your phone</a><a href="/compare">Compare</a>
{% if user %}<a href="/cart">Cart ({{cart_count}})</a><a href="/orders">My orders</a>{% if user.role=='admin' %}<a href="/admin">Admin</a>{% endif %}
<span class="small">Hi, {{user.name}} ({{user.role}})</span><form action="/logout" method="post" style="display:inline"><button class="secondary" style="padding:6px 12px">Log out</button></form>
{% else %}<a href="/login">Log in</a><a class="pill" href="/signup">Sign up</a>{% endif %}</nav></div></header>
<main class="wrap">{% block body %}{% endblock %}</main>
<footer style="text-align:center;padding:24px" class="muted small">ReFone · Every phone is one-of-a-kind · 40-point check · Warranty on every phone · Store (Python Flask + Neon)<br>
<a href="/legal">Legal &amp; policies</a> · <a href="/privacy">Privacy (DPDP Act)</a> · <a href="/terms">Terms of use</a> · <a href="/returns-policy">Returns &amp; warranty</a> · <a href="/grievance">Grievance officer</a><br>
© 2026 Kanwaljeet Singh. All rights reserved. Proprietary software — see LICENSE.</footer>
</body></html>"""

def page(tpl):
    """Render a body fragment inside the shared site layout."""
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", tpl))

# ---------- store ----------
@app.get("/")
def home():
    """Storefront: list available phones from the DB with search/filter/sort (all server-side)."""
    q = (request.args.get("q") or "").strip(); brand = request.args.get("brand") or ""; grade = request.args.get("grade") or ""
    storage = request.args.get("storage") or ""; max_price = request.args.get("maxPrice") or ""; sort = request.args.get("sort") or ""
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM listings WHERE status='available' ORDER BY created_at DESC"); rows = cur.fetchall()
    brands = sorted({r["brand"] for r in rows}); storages = sorted({r["storage_gb"] for r in rows})
    if q: rows = [r for r in rows if q.lower() in (r["brand"]+" "+r["model"]+" "+r["colour"]).lower()]
    if brand: rows = [r for r in rows if r["brand"] == brand]
    if grade: rows = [r for r in rows if r["grade"] == grade]
    if storage: rows = [r for r in rows if str(r["storage_gb"]) == str(storage)]
    if max_price: rows = [r for r in rows if r["price"] <= int(max_price)]
    if sort == "low": rows.sort(key=lambda r: r["price"])
    if sort == "high": rows.sort(key=lambda r: -r["price"])
    if sort == "batt": rows.sort(key=lambda r: -r["battery_health"])
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", """
    <section class="hero"><h1>A great phone, checked once — for you only.</h1>
    <p>Every ReFone listing is a single, real phone with its own grade, battery health and warranty. When it's sold, it's gone.</p>
    <div class="badges"><span>✓ 40-point check</span><span>✓ Grade A / B / C explained</span><span>✓ Battery shown</span><span>✓ Warranty</span><span>✓ 7-day returns</span></div></section>
    {% if denied %}<div class="err">That page is for admins only. Your role is saved in the database and checked on the server.</div>{% endif %}
    <form class="filters" method="get">
      <div class="fgroup"><label>Search</label><input name="q" value="{{q}}" placeholder="iPhone, Pixel, blue…"></div>
      <div class="fgroup"><label>Brand</label><select name="brand"><option value="">All brands</option>{% for b in brands %}<option {% if b==brand %}selected{% endif %}>{{b}}</option>{% endfor %}</select></div>
      <div class="fgroup"><label>Grade</label><select name="grade"><option value="">All grades</option>{% for gr in ['A','B','C'] %}<option {% if gr==grade %}selected{% endif %}>{{gr}}</option>{% endfor %}</select></div>
      <div class="fgroup"><label>Storage</label><select name="storage"><option value="">Any</option>{% for s in storages %}<option value="{{s}}" {% if s|string==storage %}selected{% endif %}>{{s}} GB</option>{% endfor %}</select></div>
      <div class="fgroup"><label>Max price ₹</label><input name="maxPrice" type="number" value="{{max_price}}" placeholder="20000"></div>
      <div class="fgroup"><label>Sort</label><select name="sort"><option value="">Newest</option><option value="low" {% if sort=='low' %}selected{% endif %}>Price low→high</option><option value="high" {% if sort=='high' %}selected{% endif %}>Price high→low</option><option value="batt" {% if sort=='batt' %}selected{% endif %}>Battery</option></select></div>
      <button type="submit">Apply filters</button><a class="btn secondary" href="/">Clear</a></form>
    <p class="muted">{{rows|length}} unique phone(s) available. Try Grade A + max 20000.</p>
    <div class="grid">{% for l in rows %}
      <article class="card"><a href="/product/{{l.id}}"><img src="{{l.image_url}}" alt="{{l.brand}} {{l.model}}" loading="lazy"></a>
      <div class="b"><span class="tag {% if l.grade=='B' %}amber{% elif l.grade=='C' %}red{% endif %}">Grade {{l.grade}}</span><span class="tag">{{l.battery_health}}% battery</span>
      <h3><a href="/product/{{l.id}}">{{l.brand}} {{l.model}}</a></h3><p class="small muted">{{l.storage_gb}} GB · {{l.colour}} · {{l.warranty_months}} mo warranty</p>
      <p class="price">{{ inr(l.price) }}</p><div class="flex"><a class="btn" href="/product/{{l.id}}">View this phone</a>
      <form action="/cart/add" method="post"><input type="hidden" name="listing_id" value="{{l.id}}"><button class="secondary" type="submit">Add to cart</button></form></div>
      <p class="small muted">Only 1 exists — once sold, it's gone.</p></div></article>{% endfor %}</div>
    {% if not rows %}<div class="panel">No phones match those filters. Try clearing one.</div>{% endif %}"""),
        user=g.user, cart_count=g.cart_count, rows=rows, brands=brands, storages=storages, q=q, brand=brand, grade=grade,
        storage=storage, max_price=max_price, sort=sort, denied=request.args.get("denied"), inr=inr_in)

@app.get("/product/<int:lid>")
def product(lid):
    """Product page for ONE unique listing, incl. grade guide and condition explainer."""
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM listings WHERE id=%s", (lid,)); l = cur.fetchone()
    if not l: abort(404)
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", """
    <a href="/">← Back to store</a>{% if msg %}<div class="err">{{msg}}</div>{% endif %}
    <div class="two" style="margin-top:14px"><div><img class="bigimg" src="{{l.image_url}}" alt="{{l.brand}} {{l.model}}">
    <div class="panel" style="margin-top:16px"><h3>What Grade {{l.grade}} means</h3><div class="gradebox">
    <div><b>Grade A — Almost new</b><p class="small">No visible scratches in normal light. Battery usually 90%+.</p></div>
    <div><b>Grade B — Lightly used</b><p class="small">Light marks possible up close. Fully working, battery 80%+.</p></div>
    <div><b>Grade C — Well used, best value</b><p class="small">Visible scratches/dents expected. Checked &amp; working, biggest saving.</p></div></div></div></div>
    <div class="panel"><h1 style="margin-top:0">{{l.brand}} {{l.model}}</h1><p class="price">{{ inr(l.price) }}</p>
    <table><tbody><tr><td><b>Grade</b></td><td>{{l.grade}}</td></tr><tr><td><b>Battery health</b></td><td>{{l.battery_health}}%</td></tr>
    <tr><td><b>Storage</b></td><td>{{l.storage_gb}} GB</td></tr><tr><td><b>Colour</b></td><td>{{l.colour}}</td></tr>
    <tr><td><b>Warranty</b></td><td>{{l.warranty_months}} months</td></tr><tr><td><b>Status</b></td><td>{{l.status}}</td></tr></tbody></table>
    <h3>🤖 AI condition explainer — what to expect</h3><ul>{% for b in bullets %}<li>{{b}}</li>{% endfor %}</ul>
    <p class="small muted">Generated in Python from this phone's grade, battery health and inspector notes.</p>
    {% if l.status=='available' %}<div class="flex"><form action="/cart/add" method="post"><input type="hidden" name="listing_id" value="{{l.id}}"><button type="submit">Add to cart</button></form>
    <a class="btn secondary" href="/checkout">Buy now</a><a class="btn secondary" href="/compare?ids={{l.id}}">Compare this phone</a></div>
    {% else %}<div class="err">This phone has been sold and has disappeared from the store.</div>{% endif %}
    <p class="small muted">Buying needs login. Cart is saved in the database for your account.</p></div></div>"""),
        user=g.user, cart_count=g.cart_count, l=l, bullets=explain(l), msg=request.args.get("msg"), inr=inr_in)

# ---------- auth ----------
AUTH_TPL = """
<h1>{{title}}</h1>{% if err %}<div class="err">{{err}}</div>{% endif %}
<div class="panel"><form class="stack" action="/{{mode|lower}}" method="post"><input type="hidden" name="next" value="{{nxt}}">
{% if mode=='signup' %}<div><label>Full name</label><input name="name" required></div>{% endif %}
<div><label>Email</label><input name="email" type="email" required placeholder="shopper@refone.in"></div>
<div><label>Password</label><input name="password" type="password" required minlength="6"></div>
<button type="submit">{{title}}</button></form>
{% if mode=='login' %}<p class="small muted">Demo: shopper@refone.in / shopper123 · admin@refone.in / admin123</p><p>New here? <a href="/signup">Create an account</a></p>
{% else %}<p class="small muted">Your role (<b>user</b>) is saved in the database. Only <b>admin</b> accounts open admin pages.</p>{% endif %}</div>"""

@app.route("/login", methods=["GET", "POST"])
def login():
    """Login form (GET) and credential check (POST); bad credentials never reveal which field failed."""
    nxt = request.values.get("next") or "/"
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower(); pw = request.form.get("password") or ""
        with db() as c, c.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE email=%s", (email,)); u = cur.fetchone()
        if not u or not verify_pw(pw, u["pw_hash"]):
            return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", AUTH_TPL), user=g.user, cart_count=g.cart_count, title="Log in to ReFone", mode="login", nxt=nxt, err="Wrong email or password.")
        resp = redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else "/")
        return set_session_cookie(resp, new_session(u["id"]))
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", AUTH_TPL), user=g.user, cart_count=g.cart_count, title="Log in to ReFone", mode="login", nxt=nxt, err=request.args.get("err"))

@app.route("/signup", methods=["GET", "POST"])
def signup():
    """Signup form (GET) and account creation (POST); new accounts always get role='user'."""
    nxt = request.values.get("next") or "/"
    if request.method == "POST":
        name = sanitize_text(request.form.get("name"), 120); email = (request.form.get("email") or "").strip().lower()[:254]; pw = request.form.get("password") or ""
        err = None
        if not name or "@" not in email or len(pw) < 6: err = "Enter your name, a valid email and a 6+ character password."
        with db() as c, c.cursor() as cur:
            if not err:
                cur.execute("SELECT id FROM users WHERE email=%s", (email,))
                if cur.fetchone(): err = "An account with this email already exists. Please log in."
            if err:
                return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", AUTH_TPL), user=g.user, cart_count=g.cart_count, title="Create your account", mode="signup", nxt=nxt, err=err)
            cur.execute("INSERT INTO users(name,email,pw_hash,role) VALUES(%s,%s,%s,'user') RETURNING id", (name, email, hash_pw(pw)))
            uid = cur.fetchone()["id"]; c.commit()
        return set_session_cookie(redirect(nxt if nxt.startswith("/") else "/"), new_session(uid))
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", AUTH_TPL), user=g.user, cart_count=g.cart_count, title="Create your account", mode="signup", nxt=nxt, err=request.args.get("err"))

@app.post("/logout")
def logout():
    """Delete the DB session row (real logout, not just clearing the cookie) and redirect home."""
    token = request.cookies.get("refone_session")
    if token:
        with db() as c, c.cursor() as cur:
            cur.execute("DELETE FROM sessions WHERE token=%s", (token,)); c.commit()
    resp = redirect("/"); resp.delete_cookie("refone_session", path="/"); return resp

# ---------- cart / checkout ----------
@app.post("/cart/add")
@login_required
def cart_add():
    """Add one unique phone to the logged-in user's DB cart; sold phones are refused."""
    lid = int(request.form["listing_id"])
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM listings WHERE id=%s AND status='available'", (lid,)); l = cur.fetchone()
        if not l: return redirect(f"/product/{lid}?msg=" + "Sorry — this phone is no longer available (sold).")
        cur.execute("INSERT INTO cart_items(user_id,listing_id) VALUES(%s,%s) ON CONFLICT(user_id,listing_id) DO NOTHING", (g.user["id"], lid)); c.commit()
    return redirect("/cart")

@app.post("/cart/remove")
@login_required
def cart_remove():
    """Remove a phone from the logged-in user's own cart only (user_id in WHERE)."""
    with db() as c, c.cursor() as cur:
        cur.execute("DELETE FROM cart_items WHERE user_id=%s AND listing_id=%s", (g.user["id"], int(request.form["listing_id"]))); c.commit()
    return redirect("/cart")

def cart_items():
    """Fetch the current user's cart rows joined to listing details."""
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT l.* FROM cart_items ci JOIN listings l ON l.id=ci.listing_id WHERE ci.user_id=%s ORDER BY ci.added_at DESC", (g.user["id"],))
        return cur.fetchall()

@app.get("/cart")
@login_required
def cart_page():
    """Cart page for the logged-in user, totals in rupees."""
    items = cart_items(); total = sum(i["price"] for i in items)
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", """
    <h1>Your cart</h1>{% if not items %}<div class="panel">Your cart is empty. <a href="/">Browse unique phones →</a></div>{% else %}
    <div class="panel">{% for l in items %}<div class="flex" style="justify-content:space-between;border-bottom:1px solid #eee;padding:10px 0">
    <span><b>{{l.brand}} {{l.model}}</b> <span class="muted">Grade {{l.grade}} · {{l.battery_health}}% · {{l.storage_gb}}GB · {{l.colour}}</span></span><span>{{ inr(l.price) }}</span>
    <form action="/cart/remove" method="post"><input type="hidden" name="listing_id" value="{{l.id}}"><button class="danger" type="submit">Remove</button></form></div>{% endfor %}
    <p><b>Total: {{ inr(total) }}</b> <span class="small muted">(each phone is quantity 1)</span></p><a class="btn" href="/checkout">Go to checkout →</a></div>{% endif %}
    <p class="small muted">Cart rows live in the <code>cart_items</code> table, keyed by your user id.</p>"""),
        user=g.user, cart_count=g.cart_count, items=items, total=total, inr=inr_in)

GEO_JS = """
<button type="button" class="secondary" id="geoBtn">📍 Use my location</button><p class="small muted" id="geoNote"></p>
<script>
document.getElementById('geoBtn').onclick=()=>{
 const note=document.getElementById('geoNote'); note.textContent='Asking browser for your location…';
 if(!navigator.geolocation){note.textContent='This browser has no geolocation. Type city/pincode manually.';return;}
 navigator.geolocation.getCurrentPosition(async p=>{
  try{const r=await fetch('https://api.bigdatacloud.net/data/reverse-geocode-client?latitude='+p.coords.latitude+'&longitude='+p.coords.longitude+'&localityLanguage=en');
  const j=await r.json(); document.getElementById('city').value=j.city||j.locality||''; document.getElementById('pin').value=j.postcode||'';
  note.textContent=j.city?('Filled from your location: '+j.city+' '+(j.postcode||'')):'Location found — check pincode.';}
  catch(e){note.textContent='Location found — please type city/pincode.';}},()=>{note.textContent='Location permission denied — type city and pincode manually.'});};
</script>"""

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    """GET shows address form (with 'Use my location'); POST places an order atomically."""
    if request.method == "POST":
        address = sanitize_text(request.form.get("address"), 300); city = sanitize_text(request.form.get("city"), 120)
        pincode = (request.form.get("pincode") or "").strip(); name = sanitize_text(request.form.get("name"), 120)
        if not address or not city or not (pincode.isdigit() and 4 <= len(pincode) <= 6):
            return redirect("/checkout?err=" + "Please give a full address with city and a valid pincode.")
        items = cart_items()
        if not items: return redirect("/checkout?err=" + "Checkout with an empty cart is blocked — add a phone first.")
        total = sum(i["price"] for i in items)
        # Claim each phone atomically inside ONE transaction: UPDATE only succeeds while still available.
        try:
            with db() as c:
                with c.cursor() as cur:
                    for l in items:
                        cur.execute("UPDATE listings SET status='sold' WHERE id=%s AND status='available' RETURNING id", (l["id"],))
                        if not cur.fetchone():
                            raise RuntimeError(f'"{l["brand"]} {l["model"]}" was just bought by someone else. It has been removed from your cart.')
                    cur.execute("""INSERT INTO orders(user_id,total,name,address,city,pincode,payment_status,created_at,delivered_at)
                                   VALUES(%s,%s,%s,%s,%s,%s,'paid',now(),now()+interval '2 days') RETURNING id""",
                                (g.user["id"], total, name, address, city, pincode))
                    oid = cur.fetchone()["id"]
                    for l in items: cur.execute("INSERT INTO order_items(order_id,listing_id,price) VALUES(%s,%s,%s)", (oid, l["id"], l["price"]))
                    cur.execute("DELETE FROM cart_items WHERE user_id=%s", (g.user["id"],))
                c.commit()
            return redirect(f"/orders/{oid}?ok=1")
        except RuntimeError as e:
            with db() as c, c.cursor() as cur:
                for l in items:
                    cur.execute("SELECT status FROM listings WHERE id=%s", (l["id"],))
                    if cur.fetchone()["status"] != "available":
                        cur.execute("DELETE FROM cart_items WHERE user_id=%s AND listing_id=%s", (g.user["id"], l["id"]))
                c.commit()
            return redirect("/checkout?err=" + str(e))
    items = cart_items(); total = sum(i["price"] for i in items)
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", """
    <h1>Checkout</h1>{% if err %}<div class="err">{{err}}</div>{% endif %}
    {% if not items %}<div class="panel">Your cart is empty — checkout with an empty cart is blocked. <a href="/">Go shopping →</a></div>{% else %}
    <div class="two"><div class="panel"><h3>Delivery address</h3><form class="stack" action="/checkout" method="post">%%GEO%%
    <div><label>Full name</label><input name="name" required></div><div><label>Address</label><input name="address" required placeholder="House no, street, area"></div>
    <div><label>City</label><input id="city" name="city" required></div><div><label>Pincode</label><input id="pin" name="pincode" required placeholder="110001"></div>
    <div><label>Card</label><input name="card" value="4111 1111 1111 1111" required></div>
    <div class="flex"><div><label>Expiry</label><input name="exp" value="12/28" required></div><div><label>CVV</label><input name="cvv" value="123" required></div></div>
    <button type="submit">Pay &amp; place order</button></form></div>
    <div class="panel"><h3>Your unique phones</h3>{% for l in items %}<p>{{l.brand}} {{l.model}} (Grade {{l.grade}}) — <b>{{ inr(l.price) }}</b></p>{% endfor %}
    <p><b>Total {{ inr(total) }}</b></p><p class="small muted">No charge is made — payment is not processed on this deployment.</p></div></div>{% endif %}""").replace("%%GEO%%", GEO_JS),
        user=g.user, cart_count=g.cart_count, items=items, total=total, err=request.args.get("err"), inr=inr_in)

# ---------- orders / returns ----------
@app.get("/orders")
@login_required
def orders():
    """Order history for the logged-in user only (SQL filtered by user_id)."""
    with db() as c, c.cursor() as cur:
        cur.execute("""SELECT o.*, (SELECT string_agg(l.brand||' '||l.model||' (Grade '||l.grade||')',', ') FROM order_items oi JOIN listings l ON l.id=oi.listing_id WHERE oi.order_id=o.id) items
                       FROM orders o WHERE o.user_id=%s ORDER BY o.created_at DESC""", (g.user["id"],))
        rows = cur.fetchall()
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", """
    <h1>My orders</h1>{% if not rows %}<div class="panel">No orders yet. <a href="/">Find your phone →</a></div>{% endif %}
    {% for o in rows %}<div class="panel"><b>Order #{{o.id}}</b> · {{o.created_at.strftime('%d %b %Y')}} · {{o.items}} · <b>{{ inr(o.total) }}</b> · {{o.payment_status}}
    <br><span class="small muted">Delivered: {{o.delivered_at.strftime('%d %b %Y') if o.delivered_at else '—'}} · {{o.city}} {{o.pincode}}</span>
    <br><a href="/orders/{{o.id}}">View order &amp; returns →</a></div>{% endfor %}
    <p class="small muted">Orders are filtered by your user id in SQL — changing an order number cannot show someone else's order.</p>"""),
        user=g.user, cart_count=g.cart_count, rows=rows, inr=inr_in)

@app.get("/orders/<int:oid>")
@login_required
def order_detail(oid):
    """One order, filtered by user_id in SQL so other users' orders 404 (IDOR-safe)."""
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM orders WHERE id=%s AND user_id=%s", (oid, g.user["id"])); o = cur.fetchone()  # IDOR-safe
        if not o: abort(404)
        cur.execute("SELECT l.*,oi.price FROM order_items oi JOIN listings l ON l.id=oi.listing_id WHERE oi.order_id=%s", (oid,)); items = cur.fetchall()
        cur.execute("SELECT * FROM returns WHERE order_id=%s ORDER BY created_at DESC", (oid,)); rets = cur.fetchall()
    can_return = bool(o["delivered_at"]) and (datetime.now(timezone.utc) - o["delivered_at"]).total_seconds() <= 7*86400
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", """
    <a href="/orders">← All orders</a><h1>Order #{{o.id}}</h1>
    {% if ok %}<div class="ok">🎉 Order placed. Your phone(s) are now marked SOLD.</div>{% endif %}
    {% if err %}<div class="err">{{err}}</div>{% endif %}
    <div class="panel"><p><b>{{ inr(o.total) }}</b> · {{o.payment_status}} · Ordered {{o.created_at.strftime('%d %b %Y %H:%M')}}<br>
    Deliver to: {{o.name}}, {{o.address}}, {{o.city}} {{o.pincode}}<br>Delivery date: {{o.delivered_at.strftime('%d %b %Y') if o.delivered_at else '—'}}</p>
    {% for l in items %}<p>📱 {{l.brand}} {{l.model}} — Grade {{l.grade}}, {{l.battery_health}}% battery, {{l.colour}}, {{l.storage_gb}}GB — {{ inr(l.price) }} <span class="tag red">sold</span></p>{% endfor %}</div>
    <div class="panel"><h3>Returns (within 7 days of delivery)</h3>
    {% for r in rets %}<p>Return #{{r.id}}: “{{r.reason}}” — <b>{{r.status}}</b></p>{% endfor %}
    {% if can_return %}<form class="stack" action="/returns" method="post"><input type="hidden" name="order_id" value="{{o.id}}">
    <div><label>Reason for return</label><input name="reason" required placeholder="Battery drains too fast"></div><button type="submit">Request return</button></form>
    {% else %}<p class="small muted">Returns open for 7 days after delivery. This window has closed for this order.</p>{% endif %}</div>"""),
        user=g.user, cart_count=g.cart_count, o=o, items=items, rets=rets, can_return=can_return,
        ok=request.args.get("ok"), err=request.args.get("err"), inr=inr_in)

@app.post("/returns")
@login_required
def make_return():
    """Create a return request only within 7 days of delivery, for the owner's own order."""
    oid = int(request.form["order_id"]); reason = (request.form.get("reason") or "").strip()
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM orders WHERE id=%s AND user_id=%s", (oid, g.user["id"])); o = cur.fetchone()
        if not o: return redirect("/orders")
        if not o["delivered_at"] or (datetime.now(timezone.utc) - o["delivered_at"]).total_seconds() > 7*86400:
            return redirect(f"/orders/{oid}?err=" + "Return window is 7 days from delivery — this order is outside it.")
        cur.execute("INSERT INTO returns(order_id,user_id,reason,status) VALUES(%s,%s,%s,'requested')", (oid, g.user["id"], sanitize_text(reason, 300))); c.commit()
    return redirect(f"/orders/{oid}")

# ---------- sell / compare ----------
@app.route("/sell", methods=["GET", "POST"])
def sell():
    """Sell-your-phone: fixed quote from the admin quote_table; POST saves a sell request (login required)."""
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM quote_table ORDER BY model,condition"); quotes = cur.fetchall()
    if request.method == "POST":
        if not g.user: return redirect("/login?next=/sell")
        with db() as c, c.cursor() as cur:
            cur.execute("INSERT INTO sell_requests(user_id,model,condition,quote,notes) VALUES(%s,%s,%s,%s,%s)",
                        (g.user["id"], sanitize_text(request.form["model"], 120), sanitize_text(request.form["condition"], 60), int(request.form["quote"]), sanitize_text(request.form.get("notes"), 300))); c.commit()
        return redirect("/sell?ok=1")
    model = request.args.get("model") or ""; cond = request.args.get("condition") or ""
    quote = next((q["price"] for q in quotes if q["model"] == model and q["condition"] == cond), None)
    models = sorted({q["model"] for q in quotes})
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", """
    <h1>Sell your phone to ReFone</h1><div class="panel">
    <p>Pick model + condition — you get a <b>fixed quote</b> from the admin-maintained table.</p>
    <form class="stack" method="get"><div><label>Model</label><select name="model" required><option value="" disabled {% if not model %}selected{% endif %}>Choose…</option>
    {% for m in models %}<option {% if m==model %}selected{% endif %}>{{m}}</option>{% endfor %}</select></div>
    <div><label>Condition</label><select name="condition" required>{% for cn in ['Like new','Good','Fair','Damaged screen'] %}<option {% if cn==cond %}selected{% endif %}>{{cn}}</option>{% endfor %}</select></div>
    <button type="submit">Get my fixed quote</button></form>
    {% if model and quote is not none %}<div class="ok">Your fixed quote for {{model}} ({{cond}}): <b>{{ inr(quote) }}</b></div>{% endif %}
    {% if model and quote is none %}<div class="err">No quote row for that combo yet — admin can add it in Admin → Quote table.</div>{% endif %}
    {% if quote is not none %}<form class="stack" action="/sell" method="post" style="margin-top:12px"><input type="hidden" name="model" value="{{model}}"><input type="hidden" name="condition" value="{{cond}}"><input type="hidden" name="quote" value="{{quote}}">
    <div><label>Your phone details / notes</label><input name="notes" placeholder="Battery 88%, no scratches, with box"></div>
    <button type="submit">{% if user %}Submit sell request at this quote{% else %}Log in to submit{% endif %}</button></form>{% endif %}
    {% if ok %}<div class="ok">✅ Sell request saved at the fixed quote.</div>{% endif %}</div>
    <div class="panel"><h3>Current fixed quote table (set by admin)</h3><table><thead><tr><th>Model</th><th>Condition</th><th>Quote</th></tr></thead><tbody>
    {% for q in quotes %}<tr><td>{{q.model}}</td><td>{{q.condition}}</td><td>{{ inr(q.price) }}</td></tr>{% endfor %}</tbody></table></div>"""),
        user=g.user, cart_count=g.cart_count, quotes=quotes, models=models, model=model, cond=cond, quote=quote, ok=request.args.get("ok"), inr=inr_in)

@app.get("/compare")
def compare():
    """Side-by-side comparison of up to 3 available listings."""
    ids = [int(x) for x in (request.args.get("ids") or "").split(",") if x.strip().isdigit()][:3]
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM listings WHERE status='available' ORDER BY brand,model"); all_rows = cur.fetchall()
    sel = [r for r in all_rows if r["id"] in ids]
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", """
    <h1>Compare up to 3 phones</h1><form class="panel" method="get"><label>Pick phones (Ctrl/Cmd-click, up to 3)</label>
    <select name="ids" multiple size="10" style="width:100%">{% for l in all %}<option value="{{l.id}}" {% if l.id in ids %}selected{% endif %}>{{l.brand}} {{l.model}} · Grade {{l.grade}} · {{l.battery_health}}% · {{ inr(l.price) }}</option>{% endfor %}</select>
    <p class="small muted">Tip: on a product page click “Compare this phone”, then add more here. Max 3 shown.</p><button type="submit">Compare side by side</button></form>
    {% if sel %}<div style="overflow-x:auto"><table><thead><tr><th></th>{% for l in sel %}<th><img src="{{l.image_url}}" style="width:100%;max-width:220px;height:130px;object-fit:cover;border-radius:10px"><br>{{l.brand}} {{l.model}}</th>{% endfor %}</tr></thead><tbody>
    <tr><th>Price</th>{% for l in sel %}<td>{{ inr(l.price) }}</td>{% endfor %}</tr>
    <tr><th>Grade</th>{% for l in sel %}<td>{{l.grade}}</td>{% endfor %}</tr>
    <tr><th>Battery</th>{% for l in sel %}<td>{{l.battery_health}}%</td>{% endfor %}</tr>
    <tr><th>Storage</th>{% for l in sel %}<td>{{l.storage_gb}} GB</td>{% endfor %}</tr>
    <tr><th>Colour</th>{% for l in sel %}<td>{{l.colour}}</td>{% endfor %}</tr>
    <tr><th>Warranty</th>{% for l in sel %}<td>{{l.warranty_months}} months</td>{% endfor %}</tr>
    <tr><th></th>{% for l in sel %}<td><a class="btn" href="/product/{{l.id}}">View / buy</a></td>{% endfor %}</tr>
    </tbody></table></div>{% else %}<div class="panel">Pick at least one phone above.</div>{% endif %}"""),
        user=g.user, cart_count=g.cart_count, all=all_rows, sel=sel, ids=ids, inr=inr_in)

# ---------- admin ----------
ADMIN_TPL = """
<h1>Admin — ReFone control room</h1><p class="muted">Logged in as {{user.email}} (role: admin, checked on the server for this page and every action).</p>
{% if ok %}<div class="ok">{{ok}}</div>{% endif %}
<div class="panel"><h2>Add a new unique listing</h2><form class="stack" action="/admin/listings" method="post">
<div class="flex"><div><label>Brand</label><input name="brand" required placeholder="Apple"></div><div><label>Model</label><input name="model" required placeholder="iPhone 12"></div></div>
<div class="flex"><div><label>Grade</label><select name="grade"><option>A</option><option>B</option><option>C</option></select></div>
<div><label>Battery %</label><input name="battery_health" type="number" min="50" max="100" required value="88"></div>
<div><label>Storage GB</label><input name="storage_gb" type="number" required value="128"></div><div><label>Colour</label><input name="colour" required value="Black"></div></div>
<div class="flex"><div><label>Warranty months</label><input name="warranty_months" type="number" required value="6"></div><div><label>Price ₹</label><input name="price" type="number" required min="1"></div></div>
<div><label>Image URL</label><input name="image_url" value="https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=900"></div>
<div><label>Inspector notes</label><input name="notes" placeholder="Light scratch on frame…"></div><button type="submit">Add listing (stock = 1)</button></form></div>
<div class="panel"><h2>All listings ({{listings|length}})</h2><div style="overflow-x:auto"><table><thead><tr><th>Phone</th><th>Grade/Batt</th><th>Price</th><th>Status</th><th>Edit</th></tr></thead><tbody>
{% for l in listings %}<tr><td>{{l.brand}} {{l.model}}<br><span class="small muted">{{l.storage_gb}}GB · {{l.colour}} · {{l.warranty_months}}mo</span></td><td>{{l.grade}} / {{l.battery_health}}%</td><td>{{ inr(l.price) }}</td><td>{{l.status}}</td>
<td>{% if l.status=='available' %}<form action="/admin/listings" method="post" class="flex"><input type="hidden" name="id" value="{{l.id}}"><input name="price" type="number" value="{{l.price}}" style="width:90px"><select name="grade">{% for gr in ['A','B','C'] %}<option {% if gr==l.grade %}selected{% endif %}>{{gr}}</option>{% endfor %}</select><button class="secondary" type="submit">Save</button></form>{% endif %}</td></tr>{% endfor %}
</tbody></table></div></div>
<div class="panel"><h2>All orders ({{orders|length}})</h2>{% if not orders %}<p class="muted">None yet.</p>{% else %}<table><thead><tr><th>#</th><th>Buyer</th><th>Items</th><th>Total</th><th>When</th></tr></thead><tbody>
{% for o in orders %}<tr><td><a href="/orders/{{o.id}}">{{o.id}}</a></td><td>{{o.buyer}}</td><td>{{o.items}}</td><td>{{ inr(o.total) }}</td><td>{{o.created_at.strftime('%d %b %Y')}}</td></tr>{% endfor %}</tbody></table>{% endif %}</div>
<div class="panel"><h2>Return requests</h2>{% if not rets %}<p class="muted">None.</p>{% endif %}
{% for r in rets %}<div class="flex" style="justify-content:space-between"><span>Order #{{r.order_id}} by {{r.email}}: “{{r.reason}}” — <b>{{r.status}}</b></span>
{% if r.status=='requested' %}<span class="flex"><form action="/admin/returns" method="post"><input type="hidden" name="id" value="{{r.id}}"><input type="hidden" name="status" value="approved"><button type="submit">Approve</button></form>
<form action="/admin/returns" method="post"><input type="hidden" name="id" value="{{r.id}}"><input type="hidden" name="status" value="rejected"><button class="danger" type="submit">Reject</button></form></span>{% endif %}</div>{% endfor %}</div>
<div class="panel"><h2>Sell-your-phone requests</h2>{% if not sells %}<p class="muted">None yet.</p>{% else %}<table><thead><tr><th>Who</th><th>Model</th><th>Condition</th><th>Fixed quote</th><th>Notes</th></tr></thead><tbody>
{% for s in sells %}<tr><td>{{s.email}}</td><td>{{s.model}}</td><td>{{s.condition}}</td><td>{{ inr(s.quote) }}</td><td>{{s.notes}}</td></tr>{% endfor %}</tbody></table>{% endif %}</div>
<div class="panel"><h2>Quote table (fixed prices for “Sell your phone”)</h2>
<table><thead><tr><th>Model</th><th>Condition</th><th>Quote ₹</th></tr></thead><tbody>
{% for q in quotes %}<tr><td>{{q.model}}</td><td>{{q.condition}}</td><td><form action="/admin/quotes" method="post" class="flex"><input type="hidden" name="id" value="{{q.id}}"><input name="price" type="number" value="{{q.price}}" style="width:110px"><button class="secondary" type="submit">Update</button></form></td></tr>{% endfor %}
</tbody></table>
<form action="/admin/quotes" method="post" class="flex" style="margin-top:12px"><input name="model" required placeholder="Model e.g. iPhone 12" style="max-width:200px">
<select name="condition" style="max-width:180px">{% for cn in ['Like new','Good','Fair','Damaged screen'] %}<option>{{cn}}</option>{% endfor %}</select>
<input name="price" type="number" required placeholder="Quote ₹" style="max-width:140px"><button type="submit">Add quote row</button></form></div>"""

@app.get("/admin")
@admin_required
def admin():
    """Admin dashboard (role-checked): listings, orders, returns, sell requests, quote table."""
    with db() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM listings ORDER BY status,created_at DESC"); listings = cur.fetchall()
        cur.execute("""SELECT o.*,u.email buyer,(SELECT string_agg(l.brand||' '||l.model,', ') FROM order_items oi JOIN listings l ON l.id=oi.listing_id WHERE oi.order_id=o.id) items
                       FROM orders o JOIN users u ON u.id=o.user_id ORDER BY o.created_at DESC"""); orders = cur.fetchall()
        cur.execute("SELECT r.*,u.email FROM returns r JOIN users u ON u.id=r.user_id ORDER BY r.created_at DESC"); rets = cur.fetchall()
        cur.execute("SELECT s.*,u.email FROM sell_requests s JOIN users u ON u.id=s.user_id ORDER BY s.created_at DESC"); sells = cur.fetchall()
        cur.execute("SELECT * FROM quote_table ORDER BY model,condition"); quotes = cur.fetchall()
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", ADMIN_TPL),
        user=g.user, cart_count=g.cart_count, listings=listings, orders=orders, rets=rets, sells=sells, quotes=quotes,
        ok=request.args.get("ok"), inr=inr_in)

@app.post("/admin/listings")
@admin_required
def admin_listings():
    """Admin-only: create a listing (stock=1) or edit price/grade of an available listing."""
    f = request.form
    # Server-side validation (never trust HTML min/max): grade whitelist + sane numeric ranges.
    grade = f.get("grade") or "A"
    if grade not in ("A", "B", "C"):
        return redirect("/admin?ok=" + "Invalid grade — use A, B or C.")
    try:
        price = int(f["price"]); battery = int(f.get("battery_health") or 0)
    except (TypeError, ValueError):
        return redirect("/admin?ok=" + "Invalid price/battery — enter whole numbers.")
    if price <= 0 or not (0 <= battery <= 100):
        return redirect("/admin?ok=" + "Price must be positive and battery health 0–100%.")
    img = (f.get("image_url") or "").strip()[:1000]
    if img and not img.startswith(("https://", "http://")):
        return redirect("/admin?ok=" + "Image URL must start with http(s)://.")
    with db() as c, c.cursor() as cur:
        if f.get("id"):
            cur.execute("UPDATE listings SET price=%s, grade=%s WHERE id=%s AND status='available'", (price, grade, int(f["id"])))
        else:
            cur.execute("""INSERT INTO listings(brand,model,grade,battery_health,storage_gb,colour,warranty_months,price,image_url,notes,status)
                           VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'available')""",
                        (sanitize_text(f["brand"], 80), sanitize_text(f["model"], 120), grade, battery, int(f["storage_gb"]), sanitize_text(f["colour"], 60), int(f["warranty_months"]),
                         price, img or "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=900", sanitize_text(f.get("notes"), 300)))
        c.commit()
    return redirect("/admin?ok=" + "Listing saved — it now appears on the store.")

@app.post("/admin/returns")
@admin_required
def admin_returns():
    """Admin-only: approve/reject a pending return request."""
    with db() as c, c.cursor() as cur:
        cur.execute("UPDATE returns SET status=%s WHERE id=%s AND status='requested'", (request.form["status"], int(request.form["id"]))); c.commit()
    return redirect("/admin?ok=" + f"Return {request.form['status']}.")

@app.post("/admin/quotes")
@admin_required
def admin_quotes():
    """Admin-only: create/update fixed sell-quote rows."""
    f = request.form
    with db() as c, c.cursor() as cur:
        if f.get("id"): cur.execute("UPDATE quote_table SET price=%s WHERE id=%s", (int(f["price"]), int(f["id"])))
        else: cur.execute("INSERT INTO quote_table(model,condition,price) VALUES(%s,%s,%s) ON CONFLICT(model,condition) DO UPDATE SET price=EXCLUDED.price",
                          (f["model"], f["condition"], int(f["price"])))
        c.commit()
    return redirect("/admin?ok=" + "Quote table updated.")

# ---------- Legal machinery for the Indian legal system (see docs/LEGAL.md) ----------
LEGAL_PAGES = {
"legal": ("Legal & seller information", """
<h1>Legal information — ReFone (India)</h1><div class="panel">
<h2>Seller / marketplace details</h2>
<p>This website is the ReFone Store. <b>Payment is not processed and no charge is made on this deployment</b>, and checkout does not by itself create a contract of sale. Before any real trading, the seller details below must be replaced with the actual legal particulars.</p>
<table><tbody>
<tr><td><b>Legal name of seller</b></td><td>Kanwaljeet Singh (sole proprietor, trading as “ReFone”)</td></tr>
<tr><td><b>Geographical address</b></td><td>India — full registered address to be published on the live production site before launch</td></tr>
<tr><td><b>Contact</b></td><td>kawalsun@gmail.com</td></tr>
<tr><td><b>Grievance officer</b></td><td>See <a href="/grievance">Grievance redressal</a></td></tr>
</tbody></table>
<h2>Governing framework (India)</h2><ul>
<li><b>Consumer Protection Act, 2019</b> and <b>Consumer Protection (E-Commerce) Rules, 2020</b> — seller disclosure, truthful listings, grievance redressal timelines, and the bar on misleading advertisements/unfair trade practices. Every listing here discloses grade, battery health and warranty before purchase, as those are the material characteristics of a refurbished good.</li>
<li><b>Digital Personal Data Protection Act, 2023 (DPDP Act)</b> — see the <a href="/privacy">Privacy Policy</a>.</li>
<li><b>Information Technology Act, 2000</b> and the <b>IT (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021</b> — grievance officer appointment and takedown/complaint handling (see <a href="/grievance">Grievance redressal</a>).</li>
<li><b>Indian Contract Act, 1872</b> — a binding online sale (in production) would be formed on acceptance/payment as described in the <a href="/terms">Terms of Use</a>. This demo forms no contract.</li>
<li><b>Sale of Goods Act, 1930</b> — implied conditions as to quality/fitness in a production deployment, subject to the disclosed grade of each refurbished unit.</li>
<li><b>Legal Metrology Act, 2009 / Packaged Commodities Rules</b> — production invoices must show quantity/unit of each phone and total price inclusive of taxes as applicable.</li>
</ul>
<h2>Jurisdiction</h2><p>Subject to production deployment, disputes are subject to the courts of India. Consumers may also approach the District/State/National Consumer Disputes Redressal Commissions under the Consumer Protection Act, 2019, or file on the National Consumer Helpline (INGRAM / 1915).</p>
<p class="small muted">This page is general information about the legal framework the service is designed around; it is not legal advice.</p></div>"""),
"privacy": ("Privacy Policy — DPDP Act, 2023", """
<h1>Privacy Policy</h1><div class="panel">
<p><b>Data Fiduciary:</b> Kanwaljeet Singh (“ReFone”). <b>Contact:</b> kawalsun@gmail.com.</p>
<h2>Personal data we collect</h2><ul>
<li>Account data: name, email address, and a scrypt-hashed password (the password itself is never stored).</li>
<li>Order data: delivery name/address, city, pincode (card details are not processed on this deployment and must never be real card details — see Terms).</li>
<li>Cart, order, return and sell-request records tied to your account.</li>
<li>Session cookie (httpOnly) used only to keep you logged in.</li></ul>
<h2>Purpose and lawful basis</h2><p>Processing is limited to operating the account, fulfilling orders, handling returns/grievances and complying with applicable Indian law, as contemplated by the DPDP Act, 2023. We do not sell personal data, and we do not send marketing messages.</p>
<h2>Retention and security</h2><p>Account/order records are kept while the account is active and as needed for legal/financial record-keeping in production. Passwords are scrypt-hashed; sessions expire after 7 days; access to admin pages is role-checked on the server. No system connected to the internet is perfectly secure.</p>
<h2>Your rights (DPDP Act)</h2><p>You may request access, correction/erasure, and grievance redressal regarding your personal data by writing to kawalsun@gmail.com. We will respond within a reasonable time and, in production, within the timelines prescribed under the DPDP Act and Rules.</p>
<h2>Demo note</h2><p>This demonstration deployment stores data in a Neon Postgres database for evaluation purposes. Do not use a real password or real card details.</p></div>"""),
"terms": ("Terms of Use", """
<h1>Terms of Use</h1><div class="panel">
<h2>1. Nature of service on this deployment</h2><p>On this deployment, payment is not processed, no charge is made, no contract of sale is formed and no goods are supplied. Do not enter real payment-card details.</p>
<h2>2. Refurbished goods disclosure</h2><p>Each listing is one unique used phone. Its grade (A/B/C), battery health %, storage, colour and warranty are disclosed on the product page and form part of the description. In a production sale, the contract would be for that specific unit in that disclosed condition.</p>
<h2>3. Accounts and acceptable use</h2><ul><li>You must give accurate registration details and keep your password secret.</li>
<li>You must not attempt unauthorised access to other users' accounts/orders, admin functions, or the underlying database.</li><li>Admin privileges are granted only to accounts with the admin role in our database.</li></ul>
<h2>4. Pricing and payment (production)</h2><p>Prices are shown in Indian Rupees (₹). In production, the total payable (including delivery/taxes as applicable) will be shown before payment, and a tax invoice/receipt will be issued.</p>
<h2>5. Limitation</h2><p>As a demo, the service is provided “as is” without warranties of availability or accuracy. Nothing in these terms limits rights that cannot be limited under Indian consumer law in a real deployment.</p></div>"""),
"returns-policy": ("Returns, refunds & warranty policy", """
<h1>Returns, refunds &amp; warranty</h1><div class="panel">
<h2>Returns</h2><p>A return may be requested from your order page <b>within 7 days of delivery</b>, with a reason. Requests are reviewed by the admin (approve/reject) and the outcome is shown on your order page. This mirrors the E-Commerce Rules, 2020 expectation of a clear, published return/refund policy including the timelines and process.</p>
<h2>Refunds (production)</h2><p>On an approved return, refunds in production will be made to the original payment method within the timelines prescribed by applicable law/banking rules. This demo processes no real payments or refunds.</p>
<h2>Warranty</h2><p>Every listing states its warranty in months on the product page. Warranty covers defects found in our 40-point check scope; accidental damage and consumable wear beyond the disclosed battery health are excluded unless a production warranty card states otherwise. Nothing here reduces statutory consumer rights under the Consumer Protection Act, 2019.</p>
<h2>Non-returnable / rejected returns</h2><p>Returns may be rejected where the device differs from the delivered unit (e.g., different IMEI/serial), is outside the 7-day window, or shows damage inconsistent with the stated reason. The decision and reason are recorded on the order.</p></div>"""),
"grievance": ("Grievance redressal — IT Act & E-Commerce Rules", """
<h1>Grievance redressal</h1><div class="panel">
<p>We follow the grievance timelines of the <b>Consumer Protection (E-Commerce) Rules, 2020</b> and the <b>IT Rules, 2021</b>:</p>
<table><tbody>
<tr><td><b>Grievance Officer</b></td><td>Kanwaljeet Singh</td></tr>
<tr><td><b>Email</b></td><td>kawalsun@gmail.com</td></tr>
<tr><td><b>Acknowledgement</b></td><td>Within 48 hours of a complaint</td></tr>
<tr><td><b>Resolution</b></td><td>Within 30 days of receipt of the complaint</td></tr>
<tr><td><b>Order complaints</b></td><td>Use “Request return” on the order page, or email the officer with your order number</td></tr>
</tbody></table>
<p>If your complaint is about a product listing (e.g., inaccurate grade/battery disclosure), quote the listing/order number so we can identify the single unit concerned — every phone on ReFone is one-of-a-kind.</p>
<p>Privacy requests under the DPDP Act (access, correction, erasure) may also be sent to the same address.</p></div>"""),
}

@app.get("/legal")
def legal_hub():
    """Legal hub listing every policy page (E-Commerce Rules disclosure)."""
    links = "".join(f'<li><a href="/{k}">{v[0]}</a></li>' for k, v in LEGAL_PAGES.items() if k != "legal")
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}",
        '<h1>Legal & policies</h1><div class="panel"><ul>' + links + '</ul><p class="small muted">Seller details, privacy (DPDP Act 2023), terms, returns/warranty and grievance redressal for the Indian legal framework.</p></div>'),
        user=g.user, cart_count=g.cart_count)

@app.get("/<page_name>")
def legal_page(page_name):
    """Serve a published legal/policy page (Indian legal framework)."""
    if page_name not in LEGAL_PAGES:
        abort(404)
    title, body = LEGAL_PAGES[page_name]
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", body), user=g.user, cart_count=g.cart_count, title=title)

@app.errorhandler(404)
def not_found(e):
    """404 page (also used for other users' orders, which must look non-existent)."""
    return render_template_string(LAYOUT.replace("{% block body %}{% endblock %}", "<h1>Not found</h1><p>That page — or that order — doesn't exist for you.</p><a href='/'>← Store</a>"),
                                  user=g.user, cart_count=g.cart_count), 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
