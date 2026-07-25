from flask import Flask, render_template, request, redirect, flash
import sqlite3
import pandas as pd
import os

app = Flask(__name__)

app.secret_key = "studentcare_secret_key"

DATABASE = "students.db"


# ==================================================
# DATABASE CONNECTION
# ==================================================

def get_db_connection():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    return conn


# ==================================================
# CREATE DATABASE
# ==================================================

def create_database():

    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            attendance REAL NOT NULL,

            test1 REAL NOT NULL,

            test2 REAL NOT NULL,

            assignment REAL NOT NULL,

            participation REAL NOT NULL,

            previous_performance REAL NOT NULL,

            risk TEXT NOT NULL

        )
    """)

    conn.commit()

    conn.close()


# ==================================================
# CALCULATE RISK
# ==================================================

def calculate_risk(data):

    risk_score = 0


    # Attendance

    if data["Attendance"] < 60:

        risk_score += 2

    elif data["Attendance"] < 75:

        risk_score += 1


    # Test performance

    average_test = (

        data["Test1"] +

        data["Test2"]

    ) / 2


    if average_test < 50:

        risk_score += 2

    elif average_test < 65:

        risk_score += 1


    # Assignment performance

    if data["Assignment"] < 50:

        risk_score += 1


    # Participation

    if data["Participation"] < 50:

        risk_score += 1


    # Performance decline

    current_performance = (

        data["Test1"] +

        data["Test2"] +

        data["Assignment"]

    ) / 3


    if (

        data["Previous_Performance"]

        - current_performance

    ) >= 15:

        risk_score += 2


    # Final risk level

    if risk_score >= 5:

        return "High"

    elif risk_score >= 3:

        return "Medium"

    else:

        return "Low"


# ==================================================
# HOME PAGE
# ==================================================

@app.route("/")
def index():

    return render_template("index.html")


# ==================================================
# DASHBOARD
# ==================================================

@app.route("/dashboard")
def dashboard():

    conn = get_db_connection()

    students = conn.execute(

        "SELECT * FROM students"

    ).fetchall()


    total_students = len(students)


    high_risk = len([

        student

        for student in students

        if student["risk"] == "High"

    ])


    medium_risk = len([

        student

        for student in students

        if student["risk"] == "Medium"

    ])


    low_risk = len([

        student

        for student in students

        if student["risk"] == "Low"

    ])


    if total_students > 0:


        avg_attendance = round(

            sum(

                student["attendance"]

                for student in students

            )

            / total_students,

            1

        )


        avg_test_score = round(

            sum(

                (

                    student["test1"]

                    +

                    student["test2"]

                )

                / 2

                for student in students

            )

            / total_students,

            1

        )


    else:

        avg_attendance = 0

        avg_test_score = 0


    conn.close()


    return render_template(

        "dashboard.html",

        total_students=total_students,

        high_risk=high_risk,

        medium_risk=medium_risk,

        low_risk=low_risk,

        avg_attendance=avg_attendance,

        avg_test_score=avg_test_score

    )


# ==================================================
# STUDENTS PAGE
# ==================================================

@app.route("/students")
def students():

    conn = get_db_connection()


    students = conn.execute(

        "SELECT * FROM students ORDER BY id DESC"

    ).fetchall()


    conn.close()


    return render_template(

        "students.html",

        students=students

    )


# ==================================================
# PERFORMANCE PAGE
# ==================================================

@app.route("/performance")
def performance():

    conn = get_db_connection()


    students = conn.execute(

        "SELECT * FROM students"

    ).fetchall()


    conn.close()


    return render_template(

        "performance.html",

        students=students

    )


# ==================================================
# ALERTS PAGE
# ==================================================

@app.route("/alerts")
def alerts():

    conn = get_db_connection()


    students = conn.execute("""

        SELECT *

        FROM students

        WHERE risk = 'High'

        OR attendance < 60

        OR test1 < 50

        OR test2 < 50

        OR assignment < 50

        OR participation < 50

    """).fetchall()


    conn.close()


    return render_template(

        "alerts.html",

        students=students

    )


# ==================================================
# UPLOAD EXCEL PAGE
# ==================================================

@app.route("/upload")
def upload():

    return render_template("upload.html")


# ==================================================
# PROCESS EXCEL FILE
# ==================================================

@app.route(

    "/upload_excel",

    methods=["POST"]

)

def upload_excel():


    if "file" not in request.files:

        flash("No file selected.")

        return redirect("/upload")


    file = request.files["file"]


    if file.filename == "":

        flash("Please select an Excel file.")

        return redirect("/upload")


    if not file.filename.lower().endswith(

        (".xlsx", ".xls")

    ):

        flash(

            "Only Excel files are allowed."

        )

        return redirect("/upload")


    try:


        dataframe = pd.read_excel(file)


        required_columns = [

            "Name",

            "Attendance",

            "Test1",

            "Test2",

            "Assignment",

            "Participation",

            "Previous_Performance"

        ]


        # Check required columns

        for column in required_columns:


            if column not in dataframe.columns:


                flash(

                    f"Missing column: {column}"

                )

                return redirect("/upload")


        # Remove empty rows

        dataframe = dataframe.dropna()


        conn = get_db_connection()


        # Replace old dataset

        conn.execute(

            "DELETE FROM students"

        )


        # Insert new data

        for _, row in dataframe.iterrows():


            risk = calculate_risk(row)


            conn.execute("""

                INSERT INTO students (

                    name,

                    attendance,

                    test1,

                    test2,

                    assignment,

                    participation,

                    previous_performance,

                    risk

                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?)

            """, (

                row["Name"],

                float(row["Attendance"]),

                float(row["Test1"]),

                float(row["Test2"]),

                float(row["Assignment"]),

                float(row["Participation"]),

                float(row["Previous_Performance"]),

                risk

            ))


        conn.commit()

        conn.close()


        flash(

            "Excel file uploaded successfully!"

        )


        return redirect("/dashboard")


    except Exception as error:


        flash(

            f"Error processing Excel file: {error}"

        )


        return redirect("/upload")


# ==================================================
# ADD STUDENT PAGE
# ==================================================

@app.route(

    "/add_student",

    methods=["GET", "POST"]

)

def add_student():


    if request.method == "POST":


        try:


            name = request.form["name"]


            attendance = float(

                request.form["attendance"]

            )


            test1 = float(

                request.form["test1"]

            )


            test2 = float(

                request.form["test2"]

            )


            assignment = float(

                request.form["assignment"]

            )


            participation = float(

                request.form["participation"]

            )


            previous_performance = float(

                request.form["previous_performance"]

            )


            # Validate values

            values = [

                attendance,

                test1,

                test2,

                assignment,

                participation,

                previous_performance

            ]


            if any(

                value < 0 or value > 100

                for value in values

            ):


                flash(

                    "All scores must be between 0 and 100."

                )


                return redirect(

                    "/add_student"

                )


            # Prepare data for risk calculation

            student_data = {


                "Attendance": attendance,


                "Test1": test1,


                "Test2": test2,


                "Assignment": assignment,


                "Participation": participation,


                "Previous_Performance":

                    previous_performance

            }


            # Calculate risk

            risk = calculate_risk(

                student_data

            )


            # Save student

            conn = get_db_connection()


            conn.execute("""

                INSERT INTO students (

                    name,

                    attendance,

                    test1,

                    test2,

                    assignment,

                    participation,

                    previous_performance,

                    risk

                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?)

            """, (

                name,

                attendance,

                test1,

                test2,

                assignment,

                participation,

                previous_performance,

                risk

            ))


            conn.commit()

            conn.close()


            flash(

                "Student added successfully!"

            )


            return redirect(

                "/students"

            )


        except ValueError:


            flash(

                "Please enter valid numeric values."

            )


            return redirect(

                "/add_student"

            )


    return render_template(

        "add_student.html"

    )


# ==================================================
# RUN APPLICATION
# ==================================================

if __name__ == "__main__":


    create_database()


    app.run(

        debug=True

    )