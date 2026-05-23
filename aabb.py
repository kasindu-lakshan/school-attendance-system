from flask import Flask, request, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)
DB_FILE = 'school_attendance.db'

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

# Database Tables නිර්මාණය කිරීම
def init_db():
    conn = get_db_connection()
    
    # 1. Grades Table (e.g., Grade 10-A, Grade 11-B)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            grade_name TEXT NOT NULL UNIQUE
        )
    ''')
    
    # 2. Teachers Table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT
        )
    ''')
    
    # 3. Subjects Table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_name TEXT NOT NULL UNIQUE
        )
    ''')
    
    # 4. Students Table (Grade එකට සම්බන්ධ කර ඇත)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_no TEXT NOT NULL UNIQUE,
            grade_id INTEGER NOT NULL,
            FOREIGN KEY (grade_id) REFERENCES grades (id)
        )
    ''')
    
    # 5. Attendance Table (Student, Subject, Teacher සහ Grade ඔක්කොම සම්බන්ධයි)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            grade_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL, -- Present or Absent
            FOREIGN KEY (student_id) REFERENCES students (id),
            FOREIGN KEY (grade_id) REFERENCES grades (id),
            FOREIGN KEY (subject_id) REFERENCES subjects (id),
            FOREIGN KEY (teacher_id) REFERENCES teachers (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# ----------------- 1. GRADE APIs -----------------
@app.route('/api/grades', methods=['POST'])
def add_grade():
    data = request.get_json()
    grade_name = data.get('grade_name') # e.g., "Grade 10-A"
    if not grade_name:
        return jsonify({"error": "Grade name is required!"}), 400
    try:
        conn = get_db_connection()
        conn.execute('INSERT INTO grades (grade_name) VALUES (?)', (grade_name,))
        conn.commit()
        conn.close()
        return jsonify({"message": "Grade added successfully!"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Grade already exists!"}), 400

@app.route('/api/grades', methods=['GET'])
def get_grades():
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM grades').fetchall()
    conn.close()
    return jsonify([{"id": r['id'], "grade_name": r['grade_name']} for r in rows]), 200


# ----------------- 2. TEACHER APIs -----------------
@app.route('/api/teachers', methods=['POST'])
def add_teacher():
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    phone = data.get('phone', '')
    if not name or not email:
        return jsonify({"error": "Teacher name and email are required!"}), 400
    try:
        conn = get_db_connection()
        conn.execute('INSERT INTO teachers (name, email, phone) VALUES (?, ?, ?)', (name, email, phone))
        conn.commit()
        conn.close()
        return jsonify({"message": "Teacher added successfully!"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Teacher with this email already exists!"}), 400

@app.route('/api/teachers', methods=['GET'])
def get_teachers():
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM teachers').fetchall()
    conn.close()
    return jsonify([{"id": r['id'], "name": r['name'], "email": r['email'], "phone": r['phone']} for r in rows]), 200


# ----------------- 3. SUBJECT APIs -----------------
@app.route('/api/subjects', methods=['POST'])
def add_subject():
    data = request.get_json()
    subject_name = data.get('subject_name') # e.g., "Mathematics"
    if not subject_name:
        return jsonify({"error": "Subject name is required!"}), 400
    try:
        conn = get_db_connection()
        conn.execute('INSERT INTO subjects (subject_name) VALUES (?)', (subject_name,))
        conn.commit()
        conn.close()
        return jsonify({"message": "Subject added successfully!"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Subject already exists!"}), 400

@app.route('/api/subjects', methods=['GET'])
def get_subjects():
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM subjects').fetchall()
    conn.close()
    return jsonify([{"id": r['id'], "subject_name": r['subject_name']} for r in rows]), 200


# ----------------- 4. STUDENT APIs -----------------
@app.route('/api/students', methods=['POST'])
def add_student():
    data = request.get_json()
    name = data.get('name')
    roll_no = data.get('roll_no')
    grade_id = data.get('grade_id') # Must provide an existing Grade ID
    
    if not all([name, roll_no, grade_id]):
        return jsonify({"error": "Name, Roll Number, and Grade ID are required!"}), 400
        
    try:
        conn = get_db_connection()
        conn.execute('INSERT INTO students (name, roll_no, grade_id) VALUES (?, ?, ?)', (name, roll_no, grade_id))
        conn.commit()
        conn.close()
        return jsonify({"message": "Student registered successfully!"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Roll Number already exists!"}), 400


# ----------------- 5. ADVANCED ATTENDANCE API -----------------
@app.route('/api/attendance', methods=['POST'])
def mark_attendance():
    data = request.get_json()
    # බලාපොරොත්තු වන ආකෘතිය:
    # {
    #   "grade_id": 1, "subject_id": 1, "teacher_id": 1,
    #   "records": [{"student_id": 1, "status": "Present"}, {"student_id": 2, "status": "Absent"}]
    # }
    
    grade_id = data.get('grade_id')
    subject_id = data.get('subject_id')
    teacher_id = data.get('teacher_id')
    records = data.get('records')
    today = datetime.now().strftime('%Y-%m-%d')
    
    if not all([grade_id, subject_id, teacher_id, records]) or not isinstance(records, list):
        return jsonify({"error": "Invalid data format! All IDs and records list are required."}), 400
        
    conn = get_db_connection()
    # ඩුප්ලිකේට් නොවෙන්න අද දිනට අදාළ පන්තියේ, විෂයයේ පැමිණීම් විතරක් මකා දමන්න
    conn.execute('''
        DELETE FROM attendance 
        WHERE date = ? AND grade_id = ? AND subject_id = ?
    ''', (today, grade_id, subject_id))
    
    for rec in records:
        student_id = rec.get('student_id')
        status = rec.get('status')
        
        if student_id and status:
            conn.execute('''
                INSERT INTO attendance (student_id, grade_id, subject_id, teacher_id, date, status)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (student_id, grade_id, subject_id, teacher_id, today, status))
            
    conn.commit()
    conn.close()
    return jsonify({"message": f"Attendance for {today} saved successfully!"}), 200


if __name__ == '__main__':
    init_db()
    app.run(debug=True)