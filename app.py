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
    "user": "bsmit283",
    "password": "password",
    "database": "database"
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

#### End of the Administrator Code ####
#### Start of Instructor code      ####

#Gets all sections assigned to instructor
def get_instructor_sections(cursor, instructor_id):
    cursor.execute("""SELECT s.course_id, c.title, s.sec_id, s.semester, s.academic_year, GROUP_CONCAT(DISTINCT s.day ORDER BY s.day SEPARATOR ', ') AS days
                        FROM section s
                        JOIN course c ON s.course_id = c.ID
                        WHERE s.instructor_id = %s
                        GROUP BY s.course_id, c.title, s.sec_id, s.semester, s.academic_year
                        ORDER BY s.academic_year, s.semester, s.course_id, s.sec_id""", (instructor_id,))
    return cursor.fetchall()

#checks that the logged-in instructor teaches the selected section.
def instructor_owns_section(cursor, instructor_id, section):
    cursor.execute("""SELECT 1
                        FROM section
                        WHERE course_id = %s AND sec_id = %s AND semester = %s AND academic_year = %s AND instructor_id = %s LIMIT 1""",
                        (section["course_id"], section["sec_id"], section["semester"], section["academic_year"], instructor_id))
    return cursor.fetchone() is not None

#Gets students who need a grade or already have a final grade
def get_grade_students(cursor, section, mode):
    if mode == "submit":
        status_condition = "AND COALESCE(t.grade_status, '') <> 'FINAL' "
    else:
        status_condition = "AND t.grade_status = 'FINAL'"

    query ="""SELECT t.stu_id, st.first_name, st.last_name, t.letter_grade, t.percent_grade,t.grade_status
                FROM takes t
                JOIN student st ON t.stu_id = st.ID
                WHERE t.course_id = %s AND t.sec_id = %s AND t.semester = %s AND t.academic_year = %s
                """ + status_condition + """ ORDER BY st.last_name, st.first_name"""

    cursor.execute(query, (section["course_id"], section["sec_id"], section["semester"], section["academic_year"]))

    return cursor.fetchall()

#shared logic for submitting and changing grades.
def instructor_grades_page(mode):
    if session.get("permLevel") != 2:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    instructor_id = session.get("user_id")
    sections = get_instructor_sections(cursor, instructor_id)

    selected_section = None
    students = []
    message = None

    if request.method == "POST":
        action = request.form.get("action")

        #instructor selects a section to view
        if action == "load_section":
            parts = request.form.get("section_key", "").split("|")

            if len(parts) == 4:
                try:
                    selected_section = {
                        "course_id": parts[0],
                        "sec_id": int(parts[1]),
                        "semester": parts[2],
                        "academic_year": int(parts[3])
                    }
                except ValueError:
                    message = "Invalid section selection."
                    selected_section = None
            else:
                message = "please select a valid section."
        #instructor submits or changes student's grade
        elif action == "save_grade":
            try:
                selected_section = {
                    "course_id": request.form["course_id"],
                    "sec_id": int(request.form["sec_id"]),
                    "semester": request.form["semester"],
                    "academic_year": int(request.form["academic_year"])
                }
                student_id = int(request.form["student_id"])
                letter_grade = request.form["letter_grade"].upper()
                percent_grade = int(request.form["percent_grade"])

                if letter_grade not in ["A", "B", "C", "D", "F"]:
                    message = "Please select a valid letter grade."
                elif percent_grade < 0 or percent_grade > 100:
                    message = "Please enter a valid percentage grade (0-100)."
                elif not instructor_owns_section(cursor, instructor_id, selected_section):
                    message = "You are not assigned to that section"
                else:
                    #check that student is enrolled and has the apprpriate grade status for the action
                    if mode == "submit":
                        status_condition = """AND (grade_status IS NULL OR grade_status <> 'FINAL') """
                    else:
                        status_condition = """AND grade_status = 'FINAL'"""
                    cursor.execute("""
                        UPDATE takes
                        SET letter_grade = %s,
                            percent_grade = %s,
                            grade_status = 'FINAL'
                        WHERE stu_id = %s
                        AND course_id = %s
                        AND sec_id = %s
                        AND semester = %s
                        AND academic_year = %s
                        """ + status_condition,
                        (
                            letter_grade,
                            percent_grade,
                            student_id,
                            selected_section["course_id"],
                            selected_section["sec_id"],
                            selected_section["semester"],
                            selected_section["academic_year"]
                        )
                    )
                    enrollment = cursor.fetchone()

                    if not enrollment:
                        message = ("The student is not eligible for this grade operation.")
                    else:
                        cursor.execute("""
                            UPDATE takes
                            SET letter_grade = %s, percent_grade = %s, grade_status = 'FINAL'
                            WHERE stu_id = %s AND course_id = %s AND sec_id = %s AND semester = %s AND academic_year = %s"""
                            + status_condition,
                            (letter_grade, percent_grade, student_id, selected_section["course_id"], selected_section["sec_id"], selected_section["semester"], selected_section["academic_year"]))
                        connection.commit()
                        if mode == "submit":
                            message = "Grade submitted successfully."
                        else:
                            message = "Grade changed successfully."
            except(ValueError, KeyError):
                message = "please enter valid grade information."
                selected_section = None
        #only display students if the instructor owns the section
        if selected_section:
            if instructor_owns_section(cursor, instructor_id, selected_section):
                students = get_grade_students(cursor, selected_section, mode)
            else:
                selected_section = None
                message = "you are not assigned to that section."
    cursor.close()
    connection.close()

    return render_template(
        "instructor/grades.html",
        mode = mode,
        sections = sections,
        selected_section = selected_section,
        students = students,
        message = message
    )

#allows instructors to submit grades for students in their sections
@app.route("/instructor/grades/submit/", methods=["GET", "POST"])
def submit_grades():
    return instructor_grades_page("submit")

#allows instructors to change grades that have already been finalized
@app.route("/instructor/grades/change/", methods=["GET", "POST"])
def change_grades():
    return instructor_grades_page("change")

#allows instructors to view their section rosters and remove students
@app.route("/instructor/roster/", methods =["GET", "POST"])
def instructor_roster():
    if session.get("permLevel") != 2:
        return redirect(url_for("login"))
    connection = get_db_connection()
    cursor = connection.cursor(dictionary = True)

    instructor_id = session.get("user_id")
    sections = get_instructor_sections(cursor, instructor_id)
    selected_section = None
    students = []
    message = None

    if request.method == "POST":
        action = request.form.get("action")
        #instructor selects a section
        if action == "load_section":
            parts = request.form.get("section_key", "").split("|")
            if len(parts) == 4:
                try:
                    selected_section = {
                        "course_id": parts[0],
                        "sec_id": int(parts[1]),
                        "semester": parts[2],
                        "academic_year": int(parts[3])
                    }
                except ValueError:
                    message = "Invalid section selection"
            else:
                message = "please select a section"

        #instructor removes a student from the selected section
        elif action == "remove_student":
            try:
                selected_section = {
                    "course_id": request.form["course_id"],
                    "sec_id": int(request.form["sec_id"]),
                    "semester": request.form["semester"],
                    "academic_year": int(request.form["academic_year"])
                }

                student_id = int(request.form["student_id"])

                if not instructor_owns_section(
                    cursor, instructor_id, selected_section
                ):
                    message = "you are not assigned to that section"
                    selected_section = None
                else:
                    cursor.execute("""
                        DELETE FROM takes
                        WHERE stu_id = %s AND course_id = %s AND sec_id = %s AND semester = %s AND academic_year = %s""",
                        (
                            student_id, selected_section["course_id"], selected_section["sec_id"], selected_section["semester"], selected_section["academic_year"]
                        ))
                    if cursor.rowcount > 0:
                        connection.commit()
                        message = "Student successfully removed from the section."
                    else:
                        message = "no matching enrollment was found"
            except(ValueError, KeyError):
                message = "invalid student or section information"
                selected_section = None
    #load the roster for the selected section
    if selected_section:
        if instructor_owns_section(cursor, instructor_id, selected_section):
            cursor.execute("""
                SELECT
                    t.stu_id,
                    st.first_name,
                    st.last_name,
                    t.letter_grade,
                    t.percent_grade,
                    t.grade_status
                FROM takes t
                JOIN student st ON t.stu_id = st.id
                WHERE t.course_id = %s AND t.sec_id = %s AND t.semester = %s AND t.academic_year = %s
                ORDER BY st.last_name, st.first_name""",
                (
                    selected_section["course_id"], selected_section["sec_id"], selected_section["semester"], selected_section["academic_year"]
                ))
            students = cursor.fetchall()
        else:
            selected_section = None
            message = "you are not assigned to that section"
    cursor.close()
    connection.close()

    return render_template(
        "instructor/roster.html",
        sections=sections,
        selected_section=selected_section,
        students=students,
        message=message
    )

#allows instructors to add and remove their students
@app.route("/instructor/advising/", methods = ["GET", "POST"])
def instructor_advising():
    if session.get("permLevel") != 2:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    instructor_id = session.get("user_id")
    message = None

    if request.method == "POST":
        action = request.form.get("action")

        try:
            student_id = int(request.form.get("student_id", ""))
            #add stdnet as an advisee
            if action == "add_student":
                #make sure student exists
                cursor.execute("""
                    SELECT ID
                    FROM student
                    WHERE ID = %s""",
                    (student_id,))

                student = cursor.fetchone()

                if not student:
                    message = "No student was found with that ID."
                else:
                    #check whether this advising relationship already exists
                    cursor.execute("""
                    SELECT 1
                    FROM advisor
                    WHERE s_id = %s AND i_id = %s""", (student_id, instructor_id))

                    existing = cursor.fetchone()

                    if existing:
                        message = "this student is already your advisee"
                    else:
                        cursor.execute("""
                            INSERT INTO advisor (s_id, i_id)
                            VALUES (%s, %s)""",
                            (student_id, instructor_id))

                        connection.commit()
                        message = "student successfully added as an advisee"
            #remove a student from this instructors advisee list
            elif action == "remove_student":
                cursor.execute("""
                    DELETE FROM advisor
                    WHERE s_id = %s AND i_id = %s""",
                    (student_id, instructor_id))
                if cursor.rowcount > 0:
                    connection.commit()
                    message = "student successfully removed from your advisee list"
                else:
                    message = "this student is not currently your advisee"
        except ValueError:
            message = "please enter a valid student ID"
    #get this instructors current advisees
    cursor.execute("""
        SELECT s.ID, s.first_name, s.last_name, s.dept_name
        FROM advisor a
        JOIN student s ON a.s_id = s.ID
        WHERE a.i_id = %s
        ORDER BY s.last_name, s.first_name""",
        (instructor_id,))
    advisees = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "instructor/advising.html",
        advisees=advisees,
        message=message
    )

@app.route("/instructor/prerequisites/", methods=["GET", "POST"])
def instructor_prerequisites():
    if session.get("permLevel") != 2:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    message = None

    if request.method == "POST":
        course_id = request.form.get("course_id")
        prereq_id = request.form.get("prereq_id")

        try:
            # Make sure the selected course exists.
            cursor.execute("""
                SELECT ID
                FROM course
                WHERE ID = %s
            """, (course_id,))
            course = cursor.fetchone()

            if not course:
                message = "The selected course does not exist."

            # An empty prerequisite selection removes the prerequisite.
            elif not prereq_id:
                cursor.execute("""
                    UPDATE course
                    SET prereq_id = NULL
                    WHERE ID = %s
                """, (course_id,))
                connection.commit()
                message = "Prerequisite successfully removed."

            elif course_id == prereq_id:
                message = "A course cannot be its own prerequisite."

            else:
                # Make sure the prerequisite course exists.
                cursor.execute("""
                    SELECT ID
                    FROM course
                    WHERE ID = %s
                """, (prereq_id,))
                prerequisite = cursor.fetchone()

                if not prerequisite:
                    message = "The selected prerequisite does not exist."
                else:
                    # Follow the prerequisite chain to prevent cycles.
                    current_id = prereq_id
                    creates_cycle = False
                    visited = set()

                    while current_id:
                        if current_id == course_id:
                            creates_cycle = True
                            break

                        if current_id in visited:
                            break

                        visited.add(current_id)

                        cursor.execute("""
                            SELECT prereq_id
                            FROM course
                            WHERE ID = %s
                        """, (current_id,))
                        result = cursor.fetchone()

                        if result:
                            current_id = result["prereq_id"]
                        else:
                            current_id = None

                    if creates_cycle:
                        message = "This prerequisite would create a circular prerequisite chain."
                    else:
                        cursor.execute("""
                            UPDATE course
                            SET prereq_id = %s
                            WHERE ID = %s
                        """, (prereq_id, course_id))

                        connection.commit()
                        message = "Prerequisite successfully updated."

        except Exception as error:
            connection.rollback()
            message = "An error occurred while updating the prerequisite."

    # Retrieve all courses and their current prerequisites.
    cursor.execute("""
        SELECT
            c.ID,
            c.title,
            c.prereq_id,
            p.title AS prereq_title
        FROM course c
        LEFT JOIN course p ON c.prereq_id = p.ID
        ORDER BY c.ID
    """)
    courses = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "instructor/prerequisites.html",
        courses=courses,
        message=message
    )

@app.route("/instructor/sections/", methods = ["GET", "POST"])
def instructor_sections():
    if session.get("permLevel") != 2:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    instructor_id = session.get("user_id")
    sections = []
    message = None
    semester = ""
    academic_year = ""

    if request.method == "POST":
        semester = request.form.get("semester", "")
        academic_year = request.form.get("academic_year", "")

        if semester not in ["Fall", "Spring", "Summer"]:
            message = "please select a valid semester"
        else:
            try:
                academic_year = int(academic_year)

                cursor.execute("""
                        SELECT
                            s.course_id,
                            c.title,
                            s.sec_id,
                            s.semester,
                            s.academic_year,
                            GROUP_CONCAT(
                                DISTINCT s.day
                                ORDER BY FIELD(s.day, 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
                                SEPARATOR ', '
                                )
                            AS meeting_days, s.start_time, s.end_time, s.building, s.room_number
                        FROM section s
                        JOIN course c ON s.course_id = c.ID
                        WHERE s.instructor_id = %s
                        AND s.semester = %s
                        AND s.academic_year = %s
                        GROUP BY
                            s.course_id, c.title, s.sec_id, s.semester, s.academic_year, s.start_time, s.end_time, s.building, s.room_number
                        ORDER BY s.course_id, s.sec_id""",
                        (instructor_id, semester, academic_year))
                sections = cursor.fetchall()

                if not sections:
                    message = "you are not teaching any sections during that semester"
            except ValueError:
                message = "please enter a valid academic year"

    cursor.close()
    connection.close()

    return render_template("instructor/sections.html", sections=sections, message=message, semester=semester, academic_year=academic_year)

@app.route("/instructor/personal-info/", methods = ["GET", "POST"])
def instructor_personal_info():
    if session.get("permLevel") != 2:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    instructor_id = session.get("user_id")
    message = None
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()

        if not first_name or not last_name:
            message = "please enter both your first and last name"
        else:
            try:
                cursor.callproc("changePIIinstructor", [instructor_id, first_name, last_name])
                connection.commit()

                session["first_name"] = first_name
                session["last_name"] = last_name

                message = "personal information upadted successfully"

            except Exception as e:
                connection.rollback()
                message = f"error updating personal information: {e}"

    cursor.execute("""
            SELECT ID, first_name, last_name
            FROM instructor WHERE ID = %s""",
            (instructor_id,))

    instructor = cursor.fetchone()

    cursor.close()
    connection.close()

    return render_template("instructor/personal_info.html", instructor=instructor, message=message)


#### End of the Instructor Code    ####
#### Start of Student code         ####


# Allows students to register for and drop course sections
@app.route("/student/manage-classes/", methods=["GET", "POST"])
def manage_classes():
    if session.get("permLevel") != 1:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    student_id = session.get("user_id")
    message = None

    if request.method == "POST":
        action = request.form.get("action")
        course_id = request.form.get("course_id")
        sec_id = request.form.get("sec_id")
        semester = request.form.get("semester")
        academic_year = request.form.get("academic_year")

        if action == "register":
            cursor.execute("""
                SELECT c.title
                FROM section s
                JOIN course c ON s.course_id = c.ID
                WHERE s.course_id = %s
                  AND s.sec_id = %s
                  AND s.semester = %s
                  AND s.academic_year = %s
                LIMIT 1
            """, (course_id, sec_id, semester, academic_year))

            course = cursor.fetchone()

            if not course:
                message = "The selected section does not exist."

            else:
                cursor.execute("""
                    SELECT *
                    FROM takes
                    WHERE stu_id = %s
                      AND course_id = %s
                      AND sec_id = %s
                      AND semester = %s
                      AND academic_year = %s
                    LIMIT 1
                """, (
                    student_id,
                    course_id,
                    sec_id,
                    semester,
                    academic_year
                ))

                existing = cursor.fetchone()

                if existing:
                    message = "You are already registered for this section."

                else:
                    cursor.callproc("stuEnrollClass", (
                        student_id,
                        course_id,
                        sec_id,
                        semester,
                        academic_year
                    ))

                    connection.commit()
                    message = f"Successfully registered for {course_id} - {course['title']} (Section {sec_id})!"

        elif action == "drop":
            cursor.execute(
                "SELECT title FROM course WHERE ID = %s",
                (course_id,)
            )
            course = cursor.fetchone()

            cursor.callproc("stuDropClass", (
                student_id,
                course_id,
                sec_id,
                semester,
                academic_year
            ))

            connection.commit()

            if course:
                message = f"Successfully dropped {course_id} - {course['title']} (Section {sec_id})!"
            else:
                message = "Successfully dropped the section."

    # Get all available sections
    cursor.execute("""
        SELECT
            s.course_id,
            c.title,
            s.sec_id,
            s.semester,
            s.academic_year,
            GROUP_CONCAT(DISTINCT s.day ORDER BY s.day SEPARATOR ', ') AS days
        FROM section s
        JOIN course c ON s.course_id = c.ID
        GROUP BY
            s.course_id,
            c.title,
            s.sec_id,
            s.semester,
            s.academic_year
        ORDER BY s.academic_year, s.semester, s.course_id, s.sec_id
    """)

    available_sections = cursor.fetchall()

    # Get the student's registered sections
    cursor.execute("""
        SELECT
            t.course_id,
            c.title,
            t.sec_id,
            t.semester,
            t.academic_year,
            GROUP_CONCAT(DISTINCT s.day ORDER BY s.day SEPARATOR ', ') AS days
        FROM takes t
        JOIN course c ON t.course_id = c.ID
        LEFT JOIN section s
            ON t.course_id = s.course_id
            AND t.sec_id = s.sec_id
            AND t.semester = s.semester
            AND t.academic_year = s.academic_year
        WHERE t.stu_id = %s
        GROUP BY
            t.course_id,
            c.title,
            t.sec_id,
            t.semester,
            t.academic_year
        ORDER BY t.academic_year, t.semester, t.course_id, t.sec_id
    """, (student_id,))

    registered_sections = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "student/manageClasses.html",
        available_sections=available_sections,
        registered_sections=registered_sections,
        message=message
    )


# Allows students to check their final grades
@app.route("/student/grades/", methods=["GET", "POST"])
def student_grades():
    if session.get("permLevel") != 1:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    student_id = session.get("user_id")
    grades = []
    semester = None
    academic_year = None

    if request.method == "POST":
        semester = request.form["semester"]
        academic_year = request.form["academic_year"]

        cursor.callproc("stuCheckCourses", (
            student_id,
            semester,
            academic_year
        ))

        for result in cursor.stored_results():
            grades = result.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "student/grades.html",
        grades=grades,
        semester=semester,
        academic_year=academic_year
    )


# Allows students to check their courses by semester and status
@app.route("/student/courses/", methods=["GET", "POST"])
def student_courses():
    if session.get("permLevel") != 1:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    student_id = session.get("user_id")
    courses = []
    semester = None
    academic_year = None

    if request.method == "POST":
        semester = request.form["semester"]
        academic_year = request.form["academic_year"]

        cursor.execute("""
            SELECT
                t.course_id,
                c.title,
                t.sec_id,
                t.semester,
                t.academic_year,
                CASE
                    WHEN t.grade_status = 'FINAL' THEN 'Completed'
                    ELSE 'In Progress'
                END AS enrollment_status
            FROM takes t
            JOIN course c ON t.course_id = c.ID
            WHERE t.stu_id = %s
            AND t.semester = %s
            AND t.academic_year = %s
            ORDER BY t.course_id, t.sec_id
        """, (student_id, semester, academic_year))

        courses = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "student/courses.html",
        courses=courses,
        semester=semester,
        academic_year=academic_year
    )


# Allows students to check section information
@app.route("/student/section-info/", methods=["GET", "POST"])
def student_section_info():
    if session.get("permLevel") != 1:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    sections = []
    section_info = []
    instructor_name = None
    selected_section = None

    # Get all available sections
    cursor.execute("""
        SELECT
            s.course_id,
            c.title,
            s.sec_id,
            s.semester,
            s.academic_year
        FROM section s
        JOIN course c ON s.course_id = c.ID
        GROUP BY
            s.course_id,
            c.title,
            s.sec_id,
            s.semester,
            s.academic_year
        ORDER BY s.academic_year, s.semester, s.course_id, s.sec_id
    """)

    sections = cursor.fetchall()

    if request.method == "POST":
        course_id = request.form["course_id"]
        sec_id = request.form["sec_id"]
        semester = request.form["semester"]
        academic_year = request.form["academic_year"]

        selected_section = {
            "course_id": course_id,
            "sec_id": sec_id,
            "semester": semester,
            "academic_year": academic_year
        }

        cursor.callproc("getSecInfo", (
            course_id,
            sec_id,
            semester,
            academic_year
        ))

        for result in cursor.stored_results():
            section_info = result.fetchall()

        if section_info and section_info[0]["instructor_id"]:
            cursor.execute("""
                SELECT first_name, last_name
                FROM instructor
                WHERE ID = %s
            """, (section_info[0]["instructor_id"],))

            instructor = cursor.fetchone()

            if instructor:
                instructor_name = (
                    instructor["first_name"] + " " +
                    instructor["last_name"]
                )

    cursor.close()
    connection.close()

    return render_template(
        "student/sectionInfo.html",
        sections=sections,
        section_info=section_info,
        instructor_name=instructor_name,
        selected_section=selected_section
    )


# Allows students to check their advisor information
@app.route("/student/advisor/", methods=["GET"])
def student_advisor():
    if session.get("permLevel") != 1:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    student_id = session.get("user_id")
    advisors = []

    cursor.callproc("checkMyAdvisorInfo", (student_id,))

    for result in cursor.stored_results():
        advisors = result.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "student/advisor.html",
        advisors=advisors
    )


# Allows students to modify their personal information
@app.route("/student/personal-info/", methods=["GET", "POST"])
def student_personal_info():
    if session.get("permLevel") != 1:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    student_id = session.get("user_id")
    message = None

    if request.method == "POST":
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]

        cursor.callproc("changePIIstudent", (
            student_id,
            first_name,
            last_name
        ))

        connection.commit()

        session["first_name"] = first_name
        session["last_name"] = last_name

        message = "Personal information updated successfully."

    cursor.execute("""
        SELECT ID, first_name, last_name
        FROM student
        WHERE ID = %s
    """, (student_id,))

    student = cursor.fetchone()

    cursor.close()
    connection.close()

    return render_template(
        "student/personalInfo.html",
        student=student,
        message=message
    )


# Displays the five additional database queries
@app.route("/additional-queries/", methods=["GET", "POST"])
def additional_queries():
    if session.get("permLevel") != 3:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT ID, name
        FROM department
        ORDER BY name
    """)
    departments = cursor.fetchall()

    cursor.execute("""
        SELECT ID, title
        FROM course
        ORDER BY ID
    """)
    courses = cursor.fetchall()

    results = {}
    selected_query = None

    if request.method == "POST":
        selected_query = request.form.get("query")

        if selected_query == "avg_all_depts":
            cursor.callproc("avgGradeForEachDept")

            for result in cursor.stored_results():
                results["avg_all_depts"] = result.fetchall()

        elif selected_query == "avg_one_dept":
            department = request.form["department"]
            cursor.callproc("avgGradeForOneDept", (department,))

            for result in cursor.stored_results():
                results["avg_one_dept"] = result.fetchall()

        elif selected_query == "count_all_depts":
            cursor.callproc("countForAllDepts")

            for result in cursor.stored_results():
                results["count_all_depts"] = result.fetchall()

        elif selected_query == "count_one_dept":
            department = request.form["department"]
            cursor.callproc("countForOneDept", (department,))

            for result in cursor.stored_results():
                results["count_one_dept"] = result.fetchall()

        elif selected_query == "best_worst":
            semester = request.form["semester"]
            year = request.form["year"]

            cursor.callproc("bestAndWorstGrade", (semester, year))

            for result in cursor.stored_results():
                results["best_worst"] = result.fetchall()

        elif selected_query == "current_students":
            cursor.execute("""
                SELECT
                    student.dept_name as Department,
                    COUNT(DISTINCT student.ID) AS `Currently Enrolled`
                FROM takes
                JOIN student ON student.ID = takes.stu_id
                WHERE takes.academic_year = YEAR(CURRENT_DATE)
                GROUP BY student.dept_name
                ORDER BY student.dept_name
            """)

            results["current_students"] = cursor.fetchall()

        elif selected_query == "current_students_one_dept":
            department = request.form["department"]
            cursor.execute("""
                SELECT
                    student.dept_name AS Department,
                    COUNT(DISTINCT student.ID) AS `Currently Enrolled`
                FROM takes
                JOIN student ON student.ID = takes.stu_id
                WHERE takes.academic_year = YEAR(CURRENT_DATE)
                    AND student.dept_name = %s
                GROUP BY student.dept_name
            """, (department,))

            results["current_students_one_dept"] = cursor.fetchall()

        elif selected_query == "avg_class_semesters":
            course_id = request.form["course_id"]

            start_semester = request.form["start_semester"]
            start_year = int(request.form["start_year"])

            end_semester = request.form["end_semester"]
            end_year = int(request.form["end_year"])

            semesters = ["Spring", "Summer", "Fall"]

            semester_averages = []

            current_year = start_year
            current_semester = start_semester

            while (current_year, semesters.index(current_semester)) <= (end_year, semesters.index(end_semester)):
                cursor.callproc(
                    "avgGradeBySem",
                    (course_id, current_semester, current_year)
                )

                for result in cursor.stored_results():
                    average = result.fetchone()

                    if average:
                        grade = list(average.values())[0]

                        if grade is not None:
                            semester_averages.append(float(grade))
                
                semester_index = semesters.index(current_semester) + 1

                if semester_index == len(semesters):
                    current_semester = semesters[0]
                    current_year += 1
                else:
                    current_semester = semesters[semester_index]

            if semester_averages:
                results["avg_class_semesters"] = {
                    "course_id": course_id,
                    "average_grade": sum(semester_averages) / len(semester_averages),
                    "semesters_counted": len(semester_averages)  
                } 
            else:
                results["avg_class_semesters"] = None

    cursor.close()
    connection.close()

    return render_template(
        "admin/additional_queries.html",
        departments=departments,
        courses=courses,
        results=results,
        selected_query=selected_query
    )

if __name__ == "__main__":
    app.run(port = 5000, debug = True)
