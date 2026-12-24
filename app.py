import os, pickle, re, secrets, sqlite3
from flask import (Flask, abort, flash, g, jsonify, redirect,
                   render_template, request, session, url_for)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(16)
BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "db.sqlite")
with open(os.path.join(BASE, "model.pkl"), "rb") as f:
    model = pickle.load(f)

CATEGORIES = ["Pass", "Needs Improvement", "Fail"]
PER_PAGE = 8
# field: (label, maximum, recommended minimum, advice)
# The order must match the column order used in model.py
FIELDS = {
    "attendance": ("Attendance %", 100, 75, "Attend every class you can, check your percentage weekly and tell your teacher early about absences."),
    "internal": ("Internal marks", 100, 60, "Revise after each class, practise past papers and ask about topics you lost marks on."),
    "assignment": ("Assignment completion %", 100, 80, "List due dates, start early and submit pending work first."),
    "study_hours": ("Study hours per day", 24, 3, "Fix a daily time slot and study in short focused blocks with breaks."),
    "previous": ("Previous semester marks", 100, 60, "Rebuild weak basics from last semester before moving ahead."),
}

# ---------- Database ----------
def db():
    """Open one connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_):
    if "db" in g:
        g.db.close()

with sqlite3.connect(DB) as con:  # create the table on first run
    con.execute("""CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll TEXT NOT NULL UNIQUE COLLATE NOCASE, name TEXT NOT NULL,
        attendance REAL, internal REAL, assignment REAL,
        study_hours REAL, previous REAL, prediction TEXT)""")

# ---------- Security and errors ----------
@app.before_request
def csrf():
    """Every POST must carry the secret token stored in the session."""
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST":
        sent = request.form.get("csrf") or request.headers.get("X-CSRF")
        if sent != session["csrf"]:
            abort(400)

@app.errorhandler(400)
@app.errorhandler(404)
def handle_error(e):
    message = ("Page or student not found." if e.code == 404 else
               "Your request could not be verified. Reload the page and try again.")
    flash(message, "danger")
    return render_template("base.html"), e.code

# ---------- Read: list, search, filter, paginate ----------
@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    cat = request.args.get("category", "")
    # "?" placeholders keep user input out of the SQL text
    where, args = "WHERE (name LIKE ? OR roll LIKE ?)", [f"%{q}%", f"%{q}%"]
    if cat in CATEGORIES:
        where += " AND prediction = ?"
        args.append(cat)
    total = db().execute(f"SELECT COUNT(*) FROM students {where}", args).fetchone()[0]
    pages = max(1, -(-total // PER_PAGE))  # round up
    page = min(max(request.args.get("page", 1, type=int), 1), pages)
    rows = db().execute(
        f"SELECT * FROM students {where} ORDER BY id DESC LIMIT ? OFFSET ?",
        args + [PER_PAGE, (page - 1) * PER_PAGE]).fetchall()
    return render_template("index.html", rows=rows, q=q, cat=cat, page=page,
                           pages=pages, total=total, categories=CATEGORIES)

# ---------- Create and Update ----------
@app.route("/add", methods=["GET", "POST"])
@app.route("/edit/<int:sid>", methods=["GET", "POST"])
def student_form(sid=None):
    student = {}
    if sid:
        student = db().execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
        if not student:
            abort(404)
    if request.method == "POST":
        student = request.form
        name = student.get("name", "").strip()
        roll = student.get("roll", "").strip()
        try:
            if not name or not roll:
                raise ValueError("Enter both name and roll number.")
            values = []
            for key, (label, high, *_) in FIELDS.items():
                try:
                    v = float(student.get(key, ""))
                except ValueError:
                    raise ValueError(f"{label} must be a number.")
                if not 0 <= v <= high:
                    raise ValueError(f"{label} must be between 0 and {high}.")
                values.append(v)
            result = str(model.predict([values])[0])  # ML prediction
            data = [roll, name, *values, result]
            if sid:
                db().execute("""UPDATE students SET roll=?, name=?, attendance=?,
                    internal=?, assignment=?, study_hours=?, previous=?,
                    prediction=? WHERE id=?""", data + [sid])
            else:
                db().execute("""INSERT INTO students(roll,name,attendance,internal,
                    assignment,study_hours,previous,prediction)
                    VALUES(?,?,?,?,?,?,?,?)""", data)
            db().commit()
            flash(f"Saved. {name}: {result}", "success")
            return redirect(url_for("index"))
        except ValueError as e:
            flash(str(e), "danger")
        except sqlite3.IntegrityError:
            flash("That roll number already exists.", "danger")
    return render_template("form.html", s=student, sid=sid, fields=FIELDS)

# ---------- Delete ----------
@app.post("/delete/<int:sid>")
def delete(sid):
    db().execute("DELETE FROM students WHERE id=?", (sid,))
    db().commit()
    flash("Student deleted.", "success")
    return redirect(url_for("index"))

# ---------- Dashboard and About ----------
@app.route("/dashboard")
def dashboard():
    counts = dict(db().execute(
        "SELECT prediction, COUNT(*) FROM students GROUP BY prediction").fetchall())
    return render_template("dashboard.html", categories=CATEGORIES,
                           counts=counts, total=sum(counts.values()))

@app.route("/about")
def about():
    return render_template("about.html")

# ---------- Rule-based chatbot ----------
def mentions(text, msg):
    """True if text appears in msg as a whole word."""
    return re.search(rf"(?<!\w){re.escape(text)}(?!\w)", msg, re.I)

def reply(msg):
    rows = db().execute("SELECT * FROM students").fetchall()
    # Look for a roll number first, then a name
    found = ([r for r in rows if mentions(r["roll"], msg)]
             or [r for r in rows if mentions(r["name"], msg)])
    if len(found) > 1:
        return "More than one student matches. Please use one roll number."
    low = msg.lower()
    if found:
        s = found[0]
        weak = [f"{label}: {s[k]:g} (aim for {target}+). {tip}"
                for k, (label, _, target, tip) in FIELDS.items() if s[k] < target]
        head = f"{s['name']} ({s['roll']}) is predicted: {s['prediction']}."
        if weak:
            return head + "\nAreas below the recommended level:\n- " + "\n- ".join(weak)
        return head + "\nAll inputs meet the recommended levels."
    # General advice based on keywords
    words = {"attendance": "attend", "internal": "internal",
             "assignment": "assignment", "study_hours": "study", "previous": "previous"}
    tips = [FIELDS[k][3] for k, w in words.items() if w in low]
    if tips:
        return "\n".join(tips)
    if "why" in low:
        return "Tell me the roll number, for example: Why was R101 predicted to fail?"
    return "Ask how to improve attendance, marks or study habits, or ask about a roll number."

@app.post("/chat/ask")
def ask():
    return jsonify(answer=reply(request.form.get("message", "")[:300]))

@app.route("/chat")
def chat():
    return render_template("chat.html", q=request.args.get("q", ""))

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")