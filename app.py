#
#
# Database Phase 2
# app.py
#
#

from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector

app = Flask(__name__)

# The secret key is used to secure session information
app.secret_key = "phase2_secret_key"

db_config = {
    "host": "dbdev.cs.kent.edu",
    "port": "3306",
    "user": "...",
    "password": "...",
    "database": "..."
}

def get_db_connection():
    return mysql.connector.connect(**db_config)


# This handles user login for admins, instructors, and students
@app.route("/", methods = ["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary = True)

        # Checking each user table for matching login credentials
        tables = ["admin", "instructor", "student"]

        for table in tables:
            query = f"""
                SELECT ID, username, first_name, last_name, permLevel
                FROM {table}
                WHERE username = %s
                AND passwd = SHA2(%s, 256)
            """

            cursor.execute(query, (username, password))
            user = cursor.fetchone()

            # If the credentials match, store the user info in the session
            if user:
                session["user_id"]    = user["ID"]
                session["username"]   = user["username"]
                session["first_name"] = user["first_name"]
                session["last_name"]  = user["last_name"]
                session["permLevel"]  = user["permLevel"]

                # This sends the user to the appropriate dashboard based on their permLevel
                dashboards = {
                    1: "student_dashboard",
                    2: "instructor_dashboard",
                    3: "admin_dashboard"
                }

                dashboard = dashboards.get(user["permLevel"])

                cursor.close()
                connection.close()

                if dashboard:
                    return redirect(url_for(dashboard))
                
                session.clear()
                return render_template("login.html", error = "Invalid permission level")
        
        cursor.close()
        connection.close()

        return render_template("login.html", error = "Invalid username or password")

    return render_template("login.html")


# Admin dashboard; only users with permLevel 3 can access this page
@app.route("/admin/")
def admin_dashboard():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))
    
    return render_template("admin/dashboard.html")


# This route allows admins to add, update, delete, and view courses 
@app.route("/admin/courses/", methods=["GET", "POST"])
def manage_courses():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        action = request.form["action"]

        if action == "add_course":
            course_id = request.form["course_id"]
            title = request.form["title"]
            credits = request.form["credits"]
            dept_name = request.form["dept_name"]
            prereq_id = request.form["prereq_id"] or None

            cursor.execute("""
                INSERT INTO course (ID, title, credits, dept_name, prereq_id)
                VALUES (%s, %s, %s, %s, %s)
            """, (course_id, title, credits, dept_name, prereq_id))

            connection.commit()

        elif action == "update_course":
            course_id = request.form["course_id"]
            title = request.form["title"]
            credits = request.form["credits"]
            dept_name = request.form["dept_name"]
            prereq_id = request.form["prereq_id"] or None

            cursor.execute("""
                UPDATE course
                SET title = %s,
                    credits = %s,
                    dept_name = %s,
                    prereq_id = %s
                WHERE ID = %s
            """, (title, credits, dept_name, prereq_id, course_id))

            connection.commit()
        
        elif action == "delete_course":
            course_id = request.form["course_id"]
            cursor.execute("""
                DELETE FROM course
                WHERE ID = %s
            """, (course_id,))

            connection.commit()

    cursor.execute("""
        SELECT ID, title, credits, dept_name, prereq_id
        FROM course
        ORDER BY ID
    """)

    courses = cursor.fetchall()

    cursor.execute("""
        SELECT name
        FROM department
        ORDER BY name
    """)

    departments = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("admin/courses.html", courses = courses, departments = departments)


# Allows admins to add, update, delete, and view sections
@app.route("/admin/sections/", methods = ["GET", "POST"])
def manage_sections():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary = True)

    if request.method == "POST":
        action = request.form.get("action")

        if action == "delete_section":
            course_id = request.form["course_id"]
            sec_id = request.form["sec_id"]
            semester = request.form["semester"]
            academic_year = request.form["academic_year"]
            day = request.form["day"]

            cursor.execute("""
                DELETE FROM section
                WHERE course_id = %s
                  AND sec_id = %s
                  AND semester = %s
                  AND academic_year = %s
                  AND day = %s
            """, (
                course_id, sec_id, semester, academic_year, day
            ))

        elif action == "add_section" or action == "update_section":

            course_id = request.form["course_id"]
            sec_id = request.form["sec_id"]
            semester = request.form["semester"]
            academic_year = request.form["academic_year"]
            day = request.form["day"]
            start_time = request.form["start_time"]
            end_time = request.form["end_time"]
            building = request.form.get("building") or None
            instructor_id = request.form.get("instructor_id") or None

            if action == "add_section":
                cursor.execute("""
                    INSERT INTO section (
                        course_id, sec_id, semester, academic_year,
                        day, start_time, end_time, building, instructor_id
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    course_id, sec_id, semester, academic_year,
                    day, start_time, end_time, building, instructor_id
                ))

            elif action == "update_section":
                old_semester = request.form["old_semester"]
                old_year = request.form["old_year"]
                old_day = request.form["old_day"]

                cursor.execute("""
                    UPDATE section
                    SET semester = %s,
                        academic_year = %s,
                        day = %s,
                        start_time = %s,
                        end_time = %s,
                        building = %s,
                        instructor_id = %s
                    WHERE course_id = %s
                      AND sec_id = %s
                      AND semester = %s
                      AND academic_year = %s
                      AND day = %s
                """, (
                    semester, academic_year, day,
                    start_time, end_time, building, instructor_id,
                    course_id, sec_id, old_semester, old_year, old_day
                ))

        connection.commit()

    cursor.execute("""
        SELECT course_id, sec_id, semester, academic_year,
               day, start_time, end_time, building, instructor_id
        FROM section
        ORDER BY academic_year, semester, course_id, sec_id, day
    """)
    sections = cursor.fetchall()

    cursor.execute("""
        SELECT ID, title
        FROM course
        ORDER BY ID
    """)
    courses = cursor.fetchall()

    cursor.execute("""
        SELECT ID, first_name, last_name
        FROM instructor
        ORDER BY ID
    """)
    instructors = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("admin/sections.html", sections = sections, courses = courses, instructors = instructors)


# Allows admins to add, update, delete, and view classroom assignments
@app.route("/admin/classrooms/", methods=["GET", "POST"])
def manage_classrooms():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        action = request.form.get("action")

        course_id = request.form["course_id"]
        sec_id = request.form["sec_id"]
        semester = request.form["semester"]
        academic_year = request.form["academic_year"]

        if action == "add_classroom":
            building = request.form["building"]
            room_number = request.form["room_number"]

            cursor.callproc("createClassroom", (
                course_id,
                sec_id,
                semester,
                academic_year,
                building,
                room_number
            ))

        elif action == "update_classroom":
            building = request.form["building"]
            room_number = request.form["room_number"]

            cursor.callproc("updateClassroom", (
                course_id,
                sec_id,
                semester,
                academic_year,
                building,
                room_number
            ))

        elif action == "delete_classroom":
            cursor.callproc("deleteClassroom", (
                course_id,
                sec_id,
                semester,
                academic_year
            ))

        connection.commit()

    cursor.execute("""
        SELECT DISTINCT course_id, sec_id, semester,
               academic_year, building, room_number
        FROM section
        WHERE building IS NOT NULL OR room_number IS NOT NULL
        ORDER BY course_id, sec_id
    """)

    classrooms = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin/classrooms.html",
        classrooms=classrooms
    )


# Allows admins to add, update, delete, and view departments
@app.route("/admin/departments/", methods = ["GET", "POST"])
def manage_departments():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary = True)

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add_department":
            department_id = request.form["department_id"]
            name = request.form["name"]
            building = request.form.get("building") or None
            budget = request.form["budget"]

            cursor.execute("""
                INSERT INTO department (ID, name, building, budget)
                VALUES (%s, %s, %s, %s)
            """, (department_id, name, building, budget))

        elif action == "update_department":
            department_id = request.form["department_id"]
            name = request.form["name"]
            building = request.form.get("building") or None
            budget = request.form["budget"]

            cursor.execute("""
                UPDATE department
                SET name = %s,
                    building = %s,
                    budget = %s
                WHERE ID = %s
            """, (name, building, budget, department_id))

        elif action == "delete_department":
            department_id = request.form["department_id"]

            cursor.execute("""
                DELETE FROM department
                WHERE ID = %s
            """, (department_id,))

        connection.commit()

    cursor.execute("""
        SELECT ID, name, building, budget
        FROM department
        ORDER BY ID
    """)

    departments = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("admin/departments.html", departments = departments)


# Allows admins to assign, update, and delete section time slots
@app.route("/admin/time-slots/", methods = ["GET", "POST"])
def manage_time_slots():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary = True)

    if request.method == "POST":
        action = request.form.get("action")

        course_id = request.form["course_id"]
        sec_id = request.form["sec_id"]
        semester = request.form["semester"]
        academic_year = request.form["academic_year"]

        if action == "assign_time_slot":
            cursor.callproc("assignTimeSlot", (
                course_id,
                sec_id,
                semester,
                academic_year,
                request.form["day"],
                request.form["start_time"],
                request.form["end_time"]
            ))

        elif action == "update_time_slot":
            cursor.execute("""
                CALL `create/ModifyTimeSlot` (%s, %s, %s, %s, %s, %s, %s)
            """,(
                course_id,
                sec_id,
                semester,
                academic_year,
                request.form["start_time"],
                request.form["end_time"],
                request.form["day"]
            ))

        elif action == "delete_time_slot":
            cursor.callproc("deleteTimeSlot", (
                course_id,
                sec_id,
                semester,
                academic_year
            ))

        connection.commit()

    cursor.execute("""
        SELECT course_id, sec_id, semester, academic_year,
               day, start_time, end_time
        FROM section
        ORDER BY academic_year, semester, course_id, sec_id, day
    """)

    time_slots = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("admin/time_slots.html", time_slots = time_slots)


# Allows admins to add, update, delete, and view instructors
@app.route("/admin/instructors/", methods = ["GET", "POST"])
def manage_instructors():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary = True)

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add_instructor":
            first_name = request.form["first_name"]
            last_name = request.form["last_name"]
            department = request.form["department"]
            salary = request.form["salary"]
            password = request.form["password"]

            cursor.callproc("createInstructor", (
                first_name,
                last_name,
                department,
                salary,
                password
            ))

        elif action == "update_instructor":
            instructor_id = request.form["instructor_id"]
            first_name = request.form["first_name"]
            last_name = request.form["last_name"]
            department = request.form["department"]
            salary = request.form["salary"]

            cursor.callproc("updateInstructor", (
                instructor_id,
                first_name,
                last_name,
                department,
                salary
            ))

        elif action == "delete_instructor":
            instructor_id = request.form["instructor_id"]

            cursor.callproc("deleteInstructorByID", (
                instructor_id,
            ))

        connection.commit()

    cursor.callproc("readAllInstructors")

    instructors = []

    for result in cursor.stored_results():
        instructors = result.fetchall()

    cursor.execute("""
        SELECT name
        FROM department
        ORDER BY name
    """)

    departments = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("admin/instructors.html", instructors = instructors, departments = departments)


# Allows admins to add, update, delete, and view students
@app.route("/admin/students/", methods = ["GET", "POST"])
def manage_students():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary = True)

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add_student":
            first_name = request.form["first_name"]
            last_name = request.form["last_name"]
            department = request.form["department"]
            password = request.form["password"]

            cursor.callproc("createStudent", (
                first_name,
                last_name,
                department,
                password
            ))

        elif action == "update_student":
            student_id = request.form["student_id"]
            first_name = request.form["first_name"]
            last_name = request.form["last_name"]
            department = request.form["department"]

            cursor.callproc("updateStudent", (
                student_id,
                first_name,
                last_name,
                department
            ))

        elif action == "delete_student":
            student_id = request.form["student_id"]

            cursor.callproc("deleteStudentByID", (
                student_id,
            ))

        connection.commit()

    cursor.callproc("readAllStudents")

    students = []

    for result in cursor.stored_results():
        students = result.fetchall()

    cursor.execute("""
        SELECT name
        FROM department
        ORDER BY name
    """)

    departments = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("admin/students.html", students = students, departments = departments)


# Allows admins to assign, modify, and remove instructors from sections
@app.route("/admin/assign-instructors/", methods=["GET", "POST"])
def assign_instructors():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        action = request.form.get("action")

        course_id = request.form["course_id"]
        sec_id = request.form["sec_id"]
        semester = request.form["semester"]
        academic_year = request.form["academic_year"]

        if action == "assign_instructor":
            instructor_id = request.form["instructor_id"]

            cursor.callproc("assignInsSection", (
                instructor_id,
                course_id,
                sec_id,
                semester,
                academic_year
            ))

        elif action == "remove_instructor":
            cursor.callproc("delInsSection", (
                course_id,
                sec_id,
                academic_year,
                semester
            ))

        connection.commit()

    cursor.execute("""
        SELECT DISTINCT course_id, sec_id, semester,
               academic_year, instructor_id
        FROM section
        ORDER BY course_id, sec_id
    """)

    sections = cursor.fetchall()

    cursor.execute("""
        SELECT ID, first_name, last_name
        FROM instructor
        ORDER BY last_name, first_name
    """)

    instructors = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin/assign_instructors.html",
        sections=sections,
        instructors=instructors
    )


# Allows admins to update their own personal information
@app.route("/admin/personal-info/", methods=["GET", "POST"])
def admin_personal_info():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    admin_id = session.get("user_id")

    if request.method == "POST":
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]

        cursor.callproc("changePIIadmin", (
            admin_id,
            first_name,
            last_name
        ))

        connection.commit()

        session["first_name"] = first_name
        session["last_name"] = last_name

    cursor.execute("""
        SELECT ID, first_name, last_name
        FROM admin
        WHERE ID = %s
    """, (admin_id,))

    admin = cursor.fetchone()

    cursor.close()
    connection.close()

    return render_template("admin/personal_info.html", admin = admin)


# Instructor dashboard; only users with permLevel 2 can access this page
@app.route("/instructor/")
def instructor_dashboard():
    if session.get("permLevel") != 2:
        return redirect(url_for("login"))
    
    return render_template("instructor/dashboard.html")


# Student dashboard; only users with permLevel 1 can access this page
@app.route("/student/")
def student_dashboard():
    if session.get("permLevel") != 1:
        return redirect(url_for("login"))
    
    return render_template("student/dashboard.html")


# This handles logging out the current user and clearing their session
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(port = 5000, debug = True)