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