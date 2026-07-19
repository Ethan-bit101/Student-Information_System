from flask import Flask, render_template, request, redirect, session, flash
import gspread
import os
import json
from google.oauth2.service_account import Credentials
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "student_information_system"
)
# ===========================
# GOOGLE SHEETS AUTHENTICATION
# ===========================




SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets"
]

credentials_info = json.loads(os.environ["GOOGLE_CREDENTIALS"])

creds = Credentials.from_service_account_info(credentials_info, scopes=SCOPES)

client = gspread.authorize(creds)

SHEET_ID = "1e4NKZEQFhRuaGreBZ8lIa1J2ywmopjaW57DEoBz9NlM"
spreadsheet = client.open_by_key(SHEET_ID)

student_sheet = spreadsheet.worksheet("Students")

user_sheet = spreadsheet.worksheet("Users")

# ===========================
# LOGIN REQUIRED DECORATOR
# ===========================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if "username" not in session:
            return redirect("/login")

        return f(*args, **kwargs)

    return decorated_function


# ===========================
# ADMIN REQUIRED DECORATOR
# ===========================
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if session.get("role") != "admin":
            flash("You do not have permission to perform this action.", "danger")
            return redirect("/index")

        return f(*args, **kwargs)

    return decorated_function
# ===========================
# HOME PAGE
# ===========================
@app.route("/")
def root():
    return redirect("/index")


# ===========================
# READ / SEARCH
# ===========================
@app.route("/index")
@login_required
def home():



    records = student_sheet.get_all_records()

    keyword = request.args.get("search", "").lower()

    if keyword:
        filtered = []

        for student in records:

            if (
                keyword in str(student["Full Name"]).lower()
                or keyword in str(student["Course"]).lower()
                or keyword in str(student["Phone Number"]).lower()
                or keyword in str(student["Address"]).lower()
            ):
                filtered.append(student)

        records = filtered

    return render_template(
    "index.html",
    records=records,
    role=session["role"]
)


# ===========================
# LOGIN PAGE
# ===========================
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        users = user_sheet.get_all_records()

        for user in users:

            if (
                str(user["Username"]) == username
                and str(user["Password"]) == password
            ):

                session["username"] = username
                session["role"] = user["Role"]

                return redirect("/index")

        flash("Invalid username or password.", "danger")
        return redirect("/login")

    return render_template("login.html")
# ===========================
# SIGNUP PAGE
# ===========================
@app.route("/signup")
def signup():
    return render_template("signup.html")

#LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")
# ===========================
# CREATE
# ===========================
@app.route("/add", methods=["POST"])
@login_required
@admin_required
def add():

    records = student_sheet.get_all_records()

    student_id = len(records) + 1

    fullname = request.form["fullname"]
    course = request.form["course"]
    phone = request.form["phone"]
    address = request.form["address"]

    stamp_date = datetime.now().strftime("%Y-%m-%d")

    student_sheet.append_row([
        student_id,
        stamp_date,
        fullname,
        course,
        phone,
        address
    ])
    flash("Student added successfully!", "success")
    return redirect("/index")

# ===========================
# DELETE
@app.route("/delete/<int:row>")
@login_required
@admin_required
def delete(row):

    student_sheet.delete_rows(row + 2)
    flash("Student deleted successfully!", "success")
    return redirect("/index")
    # ===========================
# ===========================

@app.route("/edit/<int:row>")
@login_required
@admin_required
def edit(row):

    student = student_sheet.row_values(row + 2)

    return render_template(
        "edit.html",
        student=student,
        row=row
    )# ===========================

# ============================




# ===========================
# UPDATE STUDENT
@app.route("/update/<int:row>", methods=["POST"])
@login_required
@admin_required
def update(row):

    fullname = request.form["fullname"]
    course = request.form["course"]
    phone = request.form["phone"]
    address = request.form["address"]

    old = student_sheet.row_values(row + 2)

    student_sheet.update(
        range_name=f"A{row+2}:F{row+2}",
        values=[[
            old[0],
            old[1],
            fullname,
            course,
            phone,
            address
        ]]
    )
    flash("Student updated successfully!", "success")
    return redirect("/index")
    # ===========================
# ===========================


# ===========================
# RUN APP
# ===========================
if __name__ == "__main__":
    app.run(debug=True)
