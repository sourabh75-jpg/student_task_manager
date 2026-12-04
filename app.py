from flask import Flask, render_template, request, redirect, session
from db_config import get_database_connection

app = Flask(__name__)
app.secret_key = 'student_task_manager'


# ---------------- LOGIN ----------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        connection = None
        cursor = None

        try:
            connection = get_database_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT * FROM users
                WHERE username = %s AND password = %s
            """, (username, password))

            user = cursor.fetchone()

            if user:
                session['user_id'] = user['user_id']
                session['full_name'] = user['full_name']
                return redirect('/')

            return render_template(
                'login.html',
                error='Invalid username or password'
            )

        except Exception:
            app.logger.exception("Login error")
            return "Login error. Check database.", 500

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render_template('login.html', error=None)


# ---------------- LOGOUT ----------------

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ---------------- DASHBOARD ----------------

@app.route('/')
@app.route('/dashboard')
def home():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS total FROM students")
        total_students = cursor.fetchone()['total']

        cursor.execute("SELECT COUNT(*) AS total FROM tasks")
        total_tasks = cursor.fetchone()['total']

        cursor.execute("SELECT COUNT(*) AS total FROM attendance")
        total_attendance = cursor.fetchone()['total']

        cursor.execute("""
            SELECT COUNT(DISTINCT course_name) AS total
            FROM students
            WHERE course_name IS NOT NULL
            AND course_name != ''
        """)
        total_courses = cursor.fetchone()['total']

        total_records = (
            total_students + total_tasks + total_attendance
        )

        return render_template(
            'index.html',
            total_students=total_students,
            total_tasks=total_tasks,
            total_attendance=total_attendance,
            total_courses=total_courses,
            total_records=total_records
        )

    except Exception:
        app.logger.exception("Dashboard error")
        return "Dashboard error.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- ADD STUDENT ----------------

@app.route('/add_student', methods=['GET', 'POST'])
@app.route('/add_student/', methods=['GET', 'POST'])
def add_student():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        connection = None
        cursor = None

        try:
            connection = get_database_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO students
                (
                    first_name, last_name, gender,
                    mob_no, email, course_name, adm_date
                )
                VALUES (%s, %s, %s, %s, %s, %s, CURDATE())
            """, (
                request.form.get('first_name'),
                request.form.get('last_name'),
                request.form.get('gender'),
                request.form.get('mobile_number'),
                request.form.get('email'),
                request.form.get('course_name')
            ))

            connection.commit()
            return redirect('/students')

        except Exception:
            if connection:
                connection.rollback()
            app.logger.exception("Add student error")
            return "Unable to add student.", 500

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render_template('add_student.html')


# ---------------- VIEW STUDENTS ----------------

@app.route('/students')
def students():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT * FROM students
            ORDER BY std_id DESC
        """)

        student_list = cursor.fetchall()

        return render_template(
            'students.html',
            students=student_list
        )

    except Exception:
        app.logger.exception("Students error")
        return "Unable to load students.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- EDIT STUDENT ----------------

@app.route('/edit_student/<int:std_id>', methods=['GET', 'POST'])
def edit_student(std_id):

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == 'POST':

            cursor.execute("""
                UPDATE students SET
                    first_name=%s,
                    last_name=%s,
                    gender=%s,
                    mob_no=%s,
                    email=%s,
                    course_name=%s
                WHERE std_id=%s
            """, (
                request.form.get('first_name'),
                request.form.get('last_name'),
                request.form.get('gender'),
                request.form.get('mobile_number'),
                request.form.get('email'),
                request.form.get('course_name'),
                std_id
            ))

            connection.commit()
            return redirect('/students')

        cursor.execute("""
            SELECT * FROM students
            WHERE std_id=%s
        """, (std_id,))

        student = cursor.fetchone()

        if not student:
            return "Student not found.", 404

        return render_template(
            'edit_student.html',
            student=student
        )

    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Edit student error")
        return "Unable to edit student.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- DELETE STUDENT ----------------

@app.route('/delete_student/<int:std_id>')
def delete_student(std_id):

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM students WHERE std_id=%s",
            (std_id,)
        )

        connection.commit()
        return redirect('/students')

    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Delete student error")
        return "Unable to delete student.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- ATTENDANCE ----------------

@app.route('/attendance', methods=['GET', 'POST'])
def attendance():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == 'POST':

            std_id = request.form.get('std_id')
            attendance_date = request.form.get('attendance_date')
            attendance_status = request.form.get('attendance_status')
            remarks = request.form.get('remarks', '')

            if not std_id or not attendance_date or not attendance_status:
                return "Please fill all required fields.", 400

            cursor.execute("""
                INSERT INTO attendance
                (std_id, attendance_date, attendance_status, remark)
                VALUES (%s, %s, %s, %s)
            """, (
                std_id,
                attendance_date,
                attendance_status,
                remarks
            ))

            connection.commit()
            return redirect('/attendance')

        cursor.execute("""
            SELECT std_id, first_name, last_name
            FROM students
            ORDER BY first_name ASC
        """)

        student_list = cursor.fetchall()

        return render_template(
            'attendance.html',
            students=student_list
        )

    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Attendance error")
        return "Attendance page error.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- ATTENDANCE REPORT ----------------

@app.route('/attendance_report')
def attendance_report():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                a.attendance_id,
                a.attendance_date,
                a.attendance_status,
                a.remark,
                s.std_id,
                s.first_name,
                s.last_name,
                s.course_name

            FROM attendance a

            INNER JOIN students s
                ON a.std_id = s.std_id

            ORDER BY a.attendance_id DESC
        """)

        attendance_list = cursor.fetchall()

        return render_template(
            'attendance_record.html',
            attendance_record=attendance_list
        )

    except Exception:
        app.logger.exception("Attendance report error")
        return "Unable to load attendance report.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- ADD TASK ----------------

@app.route('/add_task', methods=['GET', 'POST'])
def add_task():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        connection = None
        cursor = None

        try:
            connection = get_database_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO tasks
                (
                    task_name,
                    task_description,
                    due_date,
                    maximum_marks
                )
                VALUES (%s, %s, %s, %s)
            """, (
                request.form.get('task_name'),
                request.form.get('task_description'),
                request.form.get('due_date') or None,
                request.form.get('maximum_marks') or 100
            ))

            connection.commit()
            return redirect('/tasks')

        except Exception:
            if connection:
                connection.rollback()
            app.logger.exception("Add task error")
            return "Unable to add task.", 500

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render_template('add_task.html')


# ---------------- VIEW TASKS ----------------

@app.route('/tasks')
def tasks():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT * FROM tasks
            ORDER BY task_id DESC
        """)

        task_list = cursor.fetchall()

        return render_template(
            'tasks.html',
            tasks=task_list
        )

    except Exception:
        app.logger.exception("Tasks error")
        return "Unable to load tasks.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- ASSIGN TASK ----------------

@app.route('/assign_task', methods=['GET', 'POST'])
def assign_task():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == 'POST':

            std_id = request.form.get('std_id')
            task_id = request.form.get('task_id')
            status = request.form.get('submission_status')
            marks = request.form.get('marks_obtained') or 0
            remarks = request.form.get('remarks', '')

            if not std_id or not task_id or not status:
                return "Please fill all required fields.", 400

            cursor.execute("""
                INSERT INTO student_tasks
                (
                    student_id,
                    task_id,
                    submission_status,
                    marks_obtained,
                    remarks,
                    submission_date
                )
                VALUES (%s, %s, %s, %s, %s, CURDATE())
            """, (
                std_id,
                task_id,
                status,
                marks,
                remarks
            ))

            connection.commit()
            return redirect('/student_tasks')

        cursor.execute("""
            SELECT std_id, first_name, last_name
            FROM students
            ORDER BY first_name
        """)

        student_list = cursor.fetchall()

        cursor.execute("""
            SELECT task_id, task_name, maximum_marks
            FROM tasks
            ORDER BY task_id DESC
        """)

        task_list = cursor.fetchall()

        return render_template(
            'assign_task.html',
            students=student_list,
            tasks=task_list
        )

    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Assign task error")
        return "Unable to assign task.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- STUDENT TASK REPORT ----------------

@app.route('/student_tasks')
def student_tasks():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                st.student_task_id,
                st.student_id,
                st.task_id,
                st.submission_status,
                st.marks_obtained,
                st.submission_date,
                st.remarks,

                s.std_id,
                s.first_name,
                s.last_name,
                s.course_name,

                t.task_name,
                t.maximum_marks,
                t.due_date

            FROM student_tasks st

            INNER JOIN students s
                ON st.student_id = s.std_id

            INNER JOIN tasks t
                ON st.task_id = t.task_id

            ORDER BY st.student_task_id DESC
        """)

        task_records = cursor.fetchall()

        return render_template(
            'student_tasks.html',
            task_records=task_records
        )

    except Exception:
        app.logger.exception("Student tasks error")
        return "Unable to load student task report.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- ATTENDANCE SUMMARY ----------------

@app.route('/attendance_summary')
@app.route('/attendance_summart')
def attendance_summary():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                attendance_date,
                COUNT(attendance_id) AS total_records,

                SUM(
                    CASE
                        WHEN attendance_status = 'Present'
                        THEN 1 ELSE 0
                    END
                ) AS total_present,

                SUM(
                    CASE
                        WHEN attendance_status = 'Absent'
                        THEN 1 ELSE 0
                    END
                ) AS total_absent,

                SUM(
                    CASE
                        WHEN attendance_status = 'Leave'
                        THEN 1 ELSE 0
                    END
                ) AS total_leave

            FROM attendance

            GROUP BY attendance_date
            ORDER BY attendance_date DESC
        """)

        records = cursor.fetchall()

        return render_template(
            'attendance_summary.html',
            attendance_summary_records=records
        )

    except Exception:
        app.logger.exception("Attendance summary error")
        return "Unable to load attendance summary.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- PERFORMANCE REPORT ----------------

@app.route('/performance_report')
def performance_report():

    if 'user_id' not in session:
        return redirect('/login')

    connection = None
    cursor = None

    try:
        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                s.std_id,
                s.first_name,
                s.last_name,
                s.course_name,

                COUNT(st.student_task_id) AS total_tasks,

                COALESCE(
                    SUM(
                        CASE
                            WHEN LOWER(TRIM(
                                COALESCE(st.submission_status, '')
                            )) IN (
                                'submitted',
                                'completed',
                                'complete',
                                'done'
                            )
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS completed_tasks,

                COUNT(st.student_task_id) -
                COALESCE(
                    SUM(
                        CASE
                            WHEN LOWER(TRIM(
                                COALESCE(st.submission_status, '')
                            )) IN (
                                'submitted',
                                'completed',
                                'complete',
                                'done'
                            )
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS pending_tasks,

                COALESCE(
                    SUM(st.marks_obtained), 0
                ) AS total_marks,

                COALESCE(
                    SUM(t.maximum_marks), 0
                ) AS maximum_total_marks,

                CASE
                    WHEN COALESCE(SUM(t.maximum_marks), 0) = 0
                    THEN 0

                    ELSE ROUND(
                        COALESCE(SUM(st.marks_obtained), 0)
                        * 100.0 /
                        SUM(t.maximum_marks),
                        2
                    )
                END AS percentage

            FROM students s

            LEFT JOIN student_tasks st
                ON s.std_id = st.student_id

            LEFT JOIN tasks t
                ON st.task_id = t.task_id

            GROUP BY
                s.std_id,
                s.first_name,
                s.last_name,
                s.course_name

            ORDER BY s.std_id DESC
        """)

        performance_records = cursor.fetchall()

        return render_template(
            'performance_report.html',
            performance_records=performance_records
        )

    except Exception:
        app.logger.exception("Performance report error")
        return "Unable to load performance report.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------- RUN APPLICATION ----------------

if __name__ == '__main__':
    app.run(debug=True)