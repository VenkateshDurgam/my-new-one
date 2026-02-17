from flask import Flask, request, redirect, session, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "secret123"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

# ---------------- DATABASE ----------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT UNIQUE,
        name TEXT,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS reimbursements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        college TEXT,
        course TEXT,
        fee INTEGER,
        status TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------- CSS ----------------
CSS = """
<style>
body {
    font-family: Arial;
    background: #f4f6f9;
}
.container {
    width: 420px;
    background: white;
    padding: 20px;
    margin: 50px auto;
    border-radius: 10px;
    box-shadow: 0 0 10px #ccc;
}
h2 {
    text-align: center;
}
input, select, button {
    width: 100%;
    padding: 10px;
    margin-top: 10px;
}
button {
    background: #4CAF50;
    color: white;
    border: none;
    border-radius: 5px;
}
a {
    text-decoration: none;
}
table {
    width: 95%;
    margin: auto;
    border-collapse: collapse;
}
th, td {
    border: 1px solid #ccc;
    padding: 10px;
    text-align: center;
}
th {
    background: #4CAF50;
    color: white;
}
</style>
"""

# ---------------- HOME ----------------
@app.route("/")
def home():
    return render_template_string(CSS + """
    <div class="container">
        <h2>Automated Reimbursement Tracker</h2>
        <a href="/register">Student Register</a><br><br>
        <a href="/login">Student Login</a><br><br>
        <a href="/admin">Admin Panel</a>
    </div>
    """)

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        student_id = request.form["student_id"]
        name = request.form["name"]
        password = generate_password_hash(request.form["password"])

        try:
            conn = get_db()
            conn.execute(
                "INSERT INTO students (student_id, name, password) VALUES (?,?,?)",
                (student_id, name, password)
            )
            conn.commit()
            conn.close()
            return redirect("/login")
        except:
            return "Student ID already exists"

    return render_template_string(CSS + """
    <div class="container">
        <h2>Student Registration</h2>
        <form method="post">
            <input name="student_id" placeholder="Student ID" required>
            <input name="name" placeholder="Name" required>
            <input type="password" name="password" placeholder="Password" required>
            <button>Register</button>
        </form>
    </div>
    """)

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        student_id = request.form["student_id"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM students WHERE student_id=?",
            (student_id,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["student_id"] = student_id
            return redirect("/dashboard")
        else:
            return "Invalid login"

    return render_template_string(CSS + """
    <div class="container">
        <h2>Student Login</h2>
        <form method="post">
            <input name="student_id" placeholder="Student ID">
            <input type="password" name="password" placeholder="Password">
            <button>Login</button>
        </form>
    </div>
    """)

# ---------------- DASHBOARD ----------------
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "student_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        conn = get_db()
        conn.execute("""
        INSERT INTO reimbursements
        (student_id, college, course, fee, status)
        VALUES (?,?,?,?,?)
        """, (
            session["student_id"],
            request.form["college"],
            request.form["course"],
            request.form["fee"],
            "Pending"
        ))
        conn.commit()
        conn.close()

    conn = get_db()
    data = conn.execute(
        "SELECT * FROM reimbursements WHERE student_id=?",
        (session["student_id"],)
    ).fetchall()
    conn.close()

    return render_template_string(CSS + """
    <div class="container">
        <h2>Submit Reimbursement</h2>
        <form method="post">
            <input name="college" placeholder="College Name" required>
            <input name="course" placeholder="Course" required>
            <input name="fee" placeholder="Fee Amount" required>
            <button>Submit</button>
        </form>
    </div>

    <h2 style="text-align:center;">My Reimbursements</h2>
    <table>
        <tr>
            <th>College</th>
            <th>Course</th>
            <th>Fee</th>
            <th>Status</th>
        </tr>
        {% for row in data %}
        <tr>
            <td>{{row.college}}</td>
            <td>{{row.course}}</td>
            <td>{{row.fee}}</td>
            <td>{{row.status}}</td>
        </tr>
        {% endfor %}
    </table>

    <br><center><a href="/logout">Logout</a></center>
    """, data=data)

# ---------------- ADMIN ----------------
@app.route("/admin", methods=["GET", "POST"])
def admin():
    conn = get_db()

    if request.method == "POST":
        conn.execute(
            "UPDATE reimbursements SET status=? WHERE id=?",
            (request.form["status"], request.form["id"])
        )
        conn.commit()

    data = conn.execute("SELECT * FROM reimbursements").fetchall()
    conn.close()

    return render_template_string(CSS + """
    <h2 style="text-align:center;">Admin Panel</h2>
    <table>
        <tr>
            <th>Student ID</th>
            <th>College</th>
            <th>Course</th>
            <th>Fee</th>
            <th>Status</th>
            <th>Update</th>
        </tr>
        {% for row in data %}
        <tr>
            <td>{{row.student_id}}</td>
            <td>{{row.college}}</td>
            <td>{{row.course}}</td>
            <td>{{row.fee}}</td>
            <td>{{row.status}}</td>
            <td>
                <form method="post">
                    <input type="hidden" name="id" value="{{row.id}}">
                    <select name="status">
                        <option>Pending</option>
                        <option>Approved</option>
                        <option>Rejected</option>
                    </select>
                    <button>Update</button>
                </form>
            </td>
        </tr>
        {% endfor %}
    </table>
    """)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
