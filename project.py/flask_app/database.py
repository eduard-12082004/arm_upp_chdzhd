import sqlite3
from flask import session
from datetime import datetime
import hashlib
import os
from ._config import DATABASE_DIR, DATABASE_NAME

class Database:
    def __init__(self, db_path = DATABASE_DIR + DATABASE_NAME):
        db_dir = os.path.dirname(db_path)
        if not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
            print(f"Создана директория: {db_dir}")

        if not os.path.exists(db_path):
            connection = sqlite3.connect(db_path)
            connection.close()  
            print(f"Создан файл базы данных: {db_path}")

        self.db_path = db_path


        # Пользователи
        if not self.table_exists("users"):
            self.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_ID             INTEGER     PRIMARY KEY AUTOINCREMENT,
                    telegram_ID         INT     DEFAULT NULL UNIQUE,
                    login               TEXT    NOT NULL UNIQUE,
                    password            TEXT    NOT NULL,
                    full_name           TEXT    NOT NULL,
                    position            TEXT    NOT NULL,
                    phone               TEXT    NOT NULL,
                    email               TEXT    NOT NULL,
                    verified_profile    CHECK(verified_profile IN ('Да', 'Нет')) NOT NULL DEFAULT 'Нет',
                    is_admin            CHECK(is_admin IN ('admin', 'not_admin')) NOT NULL DEFAULT 'not_admin',
                    forgot_password     CHECK(forgot_password IN ('Да', 'Нет')) NOT NULL DEFAULT 'Нет',
                    restored_password   CHECK(restored_password IN ('Да', 'Нет')) NOT NULL DEFAULT 'Нет', 
                    registration_date   TIMESTAMP NOT NULL,
                    last_login_date     TIMESTAMP DEFAULT NULL,
                    token               TEXT    DEFAULT NULL UNIQUE
                );
                """    
            )
            print("Создана таблица 'users'")

        # Курсы 
        if not self.table_exists("courses"):
            self.execute(
                """
                CREATE TABLE IF NOT EXISTS courses (
                    course_ID   INTEGER     PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL,
                    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by  INT     NOT NULL,
                    FOREIGN KEY (created_by) REFERENCES users(user_ID) ON DELETE RESTRICT
                );
                """
            )
            print("Создана таблица 'courses'")

        # Смены
        if not self.table_exists("shifts"):
            self.execute( 
                """
                CREATE TABLE IF NOT EXISTS shifts (
                    shift_ID    INTEGER     PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL,
                    start_date  TIMESTAMP NOT NULL,
                    end_date    TIMESTAMP NOT NULL,
                    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by  INT     NOT NULL,
                    FOREIGN KEY (created_by) REFERENCES users(user_ID) ON DELETE RESTRICT
                );
                """
            )
            print("Создана таблица 'shifts'")

        # Должности
        if not self.table_exists("positions"):
            self.execute( 
                """
                CREATE TABLE IF NOT EXISTS positions (
                    position_ID             INTEGER     PRIMARY KEY AUTOINCREMENT,
                    name                    TEXT    NOT NULL,
                    description             TEXT    DEFAULT NULL,
                    course_ID               INT     NOT NULL,
                    min_number_of_students  INT     NOT NULL,
                    max_number_of_students  INT     NOT NULL,
                    priority                CHECK(priority IN ('Да', 'Нет')) NOT NULL,
                    created_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by              INT     NOT NULL,
                    FOREIGN KEY (course_ID) REFERENCES courses(course_ID) ON DELETE RESTRICT,
                    FOREIGN KEY (created_by) REFERENCES users(user_ID) ON DELETE RESTRICT
                );
                """
            )
            print("Создана таблица 'positions'")

        # Студенты
        if not self.table_exists("students"):
            self.execute( 
                """
                CREATE TABLE IF NOT EXISTS students (
                    student_ID      INTEGER     PRIMARY KEY AUTOINCREMENT,
                    telegram_ID     INT     DEFAULT NULL,
                    personal_number INT     NOT NULL,
                    full_name       TEXT    NOT NULL,
                    gender          CHECK(gender IN ('М', 'Ж')) NOT NULL,
                    course_ID       INT     NOT NULL,
                    shift_ID        INT     NOT NULL,
                    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by      INT     NOT NULL,
                    FOREIGN KEY (course_ID) REFERENCES courses(course_ID) ON DELETE RESTRICT,
                    FOREIGN KEY (shift_ID) REFERENCES shifts(shift_ID) ON DELETE RESTRICT,
                    FOREIGN KEY (created_by) REFERENCES users(user_ID) ON DELETE RESTRICT
                );
                """
            )
            print("Создана таблица 'students'")

        # Журнал
        if not self.table_exists("journal"):
            self.execute( 
                """
                CREATE TABLE IF NOT EXISTS journal (
                    record_ID   INTEGER     PRIMARY KEY AUTOINCREMENT,
                    date        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    shift_ID    INT     NOT NULL,
                    student_ID  INT     NOT NULL,
                    presence    CHECK(presence IN ('Да', 'Нет')) NOT NULL,
                    position_ID INT     DEFAULT NULL,
                    grade       INT     DEFAULT NULL,                
                    comment     TEXT    DEFAULT NULL,   
                    FOREIGN KEY (shift_ID) REFERENCES shifts(shift_ID) ON DELETE CASCADE,
                    FOREIGN KEY (student_ID) REFERENCES students(student_ID) ON DELETE CASCADE,
                    FOREIGN KEY (position_ID) REFERENCES positions(position_ID) ON DELETE SET NULL
                );
                """
            )
            print("Создана таблица 'journal'")


        admin_exists = self.query("SELECT 1 FROM users WHERE is_admin = 'admin';")
        if not admin_exists:
            self.create_user(
                login = "admin",
                password = hashlib.sha256("admin".encode()).hexdigest(),
                full_name = "Администратор",
                position = "Администратор",
                phone = "89147777777",
                email = "admin@example.ru",
                verified_profile = "Да",
                is_admin = "admin"
            )
            print("=====================")
            print("Администратор создан:")
            print("    Логин: admin")
            print("    Пароль: admin")
            print("=====================")

        
    def query(self, query, params=()):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            cursor = connection.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            connection.close()

    def query_one(self, query, params=()):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            cursor = connection.cursor()
            cursor.execute(query, params)
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            connection.close()

    def execute(self, query, params=()):
        connection = sqlite3.connect(self.db_path)
        try:
            cursor = connection.cursor()
            cursor.execute(query, params)
            connection.commit()
        finally:
            connection.close()

    def table_exists(self, table_name):
        query = "SELECT name FROM sqlite_master WHERE type='table' AND name=?"
        return len(self.query(query, (table_name,))) > 0


    def is_authenticated(self):
        if 'token' in session:
            user = self.query(
                "SELECT * FROM users WHERE token = ?", 
                (session['token'],))
            return len(user) > 0
        return False

    def is_verified(self):
        user = self.query(
            "SELECT verified_profile FROM users WHERE token = ?", 
            (session['token'],))[0]
        return user['verified_profile'] == "Да"

    def is_admin(self):
        user = self.query(
            "SELECT is_admin FROM users WHERE token = ?", 
            (session['token'],))[0]
        return user['is_admin'] == 'admin'

    def restored_password(self):
        user = self.query(
            "SELECT restored_password FROM users WHERE token = ?", 
            (session['token'],))[0]
        return user['restored_password'] == 'Да'


    # Пользователи
    def create_user(self, login, password, full_name, position, phone, email, verified_profile, is_admin):
        telegram_ID = None
        forgot_password = "Нет"
        restored_password = "Нет"
        registration_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.execute(
            """
            INSERT INTO users (
                telegram_ID,
                login, 
                password, 
                full_name, 
                position, 
                phone, 
                email, 
                verified_profile, 
                is_admin, 
                forgot_password,
                restored_password,
                registration_date
            ) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (telegram_ID, login, password, full_name, position, phone, email, verified_profile, is_admin, forgot_password, restored_password, registration_date)
        )
    
    def get_user_by_ID(self, user_ID):
        result = self.query_one(
            "SELECT * FROM users WHERE user_ID = ?;", 
            (user_ID,)
        )
        return result
    
    def get_user_by_login(self, login):
        result = self.query_one(
            "SELECT * FROM users WHERE login = ?;", 
            (login,)
        )
        return result
    
    def get_user_by_token(self, token):
        result = self.query_one(
            "SELECT * FROM users WHERE token = ?;", 
            (token,)
        )
        return result
    
    def update_user(self, user_ID, **kwargs):
        allowed_fields = {
            "telegram_ID", 
            "login", 
            "password", 
            "full_name", 
            "position", 
            "phone", 
            "email", 
            "verified_profile", 
            "is_admin", 
            "forgot_password", 
            "restored_password",
            "last_login_date",
            "token"
        }

        update_data = {
            k: v for k, v in kwargs.items() if k in allowed_fields
        }

        if not update_data:
            return
        
        set_clause = ", ".join([f"{field} = ?" for field in update_data.keys()])
        values = list(update_data.values())
        values.append(user_ID)

        self.execute(
            f"""
            UPDATE users 
            SET {set_clause}
            WHERE user_ID = ?;
            """,     
            tuple(values)
        )

    def delete_user(self, user_ID):
        self.execute(
            "DELETE FROM users WHERE user_ID = ?;",
            (user_ID,)
        )

    
    # Курсы
    def create_course(self, name, created_by): 
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.execute(
            """
            INSERT INTO courses (
                name,
                created_at,
                created_by
            ) 
            VALUES (?, ?, ?);
            """,
            (name, created_at, created_by)
        )

    def get_course_ID_by_name(self, name):
        result = self.query_one(
            "SELECT course_ID FROM courses WHERE name = ?", 
            (name,)
        )
        return result['course_ID'] if result else None

    def update_course(self, course_ID, **kwargs):
        allowed_fields = {
            "name"
        }

        update_data = {
            k: v for k, v in kwargs.items() if k in allowed_fields
        }

        if not update_data:
            return
        
        set_clause = ", ".join([f"{field} = ?" for field in update_data.keys()])
        values = list(update_data.values())
        values.append(course_ID)

        self.execute(
            f"""
            UPDATE courses 
            SET {set_clause}
            WHERE course_ID = ?;
            """,     
            tuple(values)
        )

    def delete_course(self, course_ID):
        self.execute(
            "DELETE FROM courses WHERE course_ID = ?;",
            (course_ID,)
        )


    # Смены
    def create_shift(self, name, start_date, end_date, created_by): 
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.execute(
            """
            INSERT INTO shifts (
                name,
                start_date, 
                end_date,
                created_at,
                created_by
            ) 
            VALUES (?, ?, ?, ?, ?);
            """,
            (name, start_date, end_date, created_at, created_by)
        )

    def get_shift_ID_by_name(self, name):
        result = self.query_one(
            "SELECT shift_ID FROM shifts WHERE name = ?", 
            (name,)
        )
        return result['shift_ID'] if result else None

    def update_shift(self, shift_ID, **kwargs):
        allowed_fields = {
            "name",
            "start_date",
            "end_date"
        }

        update_data = {
            k: v for k, v in kwargs.items() if k in allowed_fields
        }

        if not update_data:
            return
        
        set_clause = ", ".join([f"{field} = ?" for field in update_data.keys()])
        values = list(update_data.values())
        values.append(shift_ID)

        self.execute(
            f"""
            UPDATE shifts 
            SET {set_clause}
            WHERE shift_ID = ?;
            """,     
            tuple(values)
        )

    def delete_shift(self, shift_ID):
        self.execute(
            "DELETE FROM shifts WHERE shift_ID = ?;",
            (shift_ID,)
        )


    # Должности
    def create_position(self, name, description, course_ID, min_number_of_students, max_number_of_students, priority, created_by): 
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.execute(
            """
            INSERT INTO positions (
                name,
                description, 
                course_ID, 
                min_number_of_students, 
                max_number_of_students, 
                priority, 
                created_at,
                created_by
            ) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (name, description, course_ID, min_number_of_students, max_number_of_students, priority, created_at, created_by)
        )

    def update_position(self, position_ID, **kwargs):
        allowed_fields = {
            "name",
            "description", 
            "course_ID", 
            "min_number_of_students", 
            "max_number_of_students", 
            "priority" 
        }

        update_data = {
            k: v for k, v in kwargs.items() if k in allowed_fields
        }

        if not update_data:
            return
        
        set_clause = ", ".join([f"{field} = ?" for field in update_data.keys()])
        values = list(update_data.values())
        values.append(position_ID)

        self.execute(
            f"""
            UPDATE positions 
            SET {set_clause}
            WHERE position_ID = ?;
            """,     
            tuple(values)
        )

    def delete_position(self, position_ID):
        self.execute(
            "DELETE FROM positions WHERE position_ID = ?;",
            (position_ID,)
        )


    # Студенты
    def create_student(self, personal_number, full_name, gender, course_ID, shift_ID, created_by): 
        telegram_ID = None
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.execute(
            """
            INSERT INTO students (
                telegram_ID,
                personal_number, 
                full_name, 
                gender, 
                course_ID, 
                shift_ID, 
                created_at,
                created_by
            ) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (telegram_ID, personal_number, full_name, gender, course_ID, shift_ID, created_at, created_by)
        )

    def get_students_with_details(self, course_ID=None, shift_ID=None):
        query = """
            SELECT s.*, c.name as course_name, sh.name as shift_name
            FROM students s
            JOIN courses c ON s.course_ID = c.course_ID
            JOIN shifts sh ON s.shift_ID = sh.shift_ID
            WHERE 1=1
        """
        params = []
        if course_ID:
            query += " AND s.course_ID = ?"
            params.append(course_ID)
        if shift_ID:
            query += " AND s.shift_ID = ?"
            params.append(shift_ID)
        query += " ORDER BY s.student_ID"
        return self.query(query, params)
    
    def get_students_with_details_paginated(self, course_id=None, shift_id=None, limit=None, offset=None, sort_by='s.student_ID', sort_order='ASC'):
        query = """
            SELECT s.*, c.name as course_name, sh.name as shift_name
            FROM students s
            JOIN courses c ON s.course_ID = c.course_ID
            JOIN shifts sh ON s.shift_ID = sh.shift_ID
            WHERE 1=1
        """
        params = []
        if course_id:
            query += " AND s.course_ID = ?"
            params.append(course_id)
        if shift_id:
            query += " AND s.shift_ID = ?"
            params.append(shift_id)
        query += f" ORDER BY {sort_by} {sort_order}"
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)
        if offset is not None:
            query += " OFFSET ?"
            params.append(offset)
        return self.query(query, params)
    
    def get_all_students_for_export(self, course_id=None, shift_id=None):
        query = """
            SELECT 
                s.personal_number, 
                s.full_name, 
                s.gender,
                c.name as course_name, 
                sh.name as shift_name,
                s.telegram_ID, 
                s.created_at
            FROM students s
            JOIN courses c ON s.course_ID = c.course_ID
            JOIN shifts sh ON s.shift_ID = sh.shift_ID
            WHERE 1=1
        """
        params = []
        if course_id:
            query += " AND s.course_ID = ?"
            params.append(course_id)
        if shift_id:
            query += " AND s.shift_ID = ?"
            params.append(shift_id)
        query += " ORDER BY s.student_ID"
        return self.query(query, params)
    
    def update_student(self, student_ID, **kwargs):
        allowed_fields = {
            "telegram_ID",
            "personal_number", 
            "full_name", 
            "gender", 
            "course_ID", 
            "shift_ID",
        }

        update_data = {
            k: v for k, v in kwargs.items() if k in allowed_fields
        }

        if not update_data:
            return
        
        set_clause = ", ".join([f"{field} = ?" for field in update_data.keys()])
        values = list(update_data.values())
        values.append(student_ID)

        self.execute(
            f"""
            UPDATE students 
            SET {set_clause}
            WHERE student_ID = ?;
            """,     
            tuple(values)
        )

    def delete_student(self, student_ID):
        self.execute(
            "DELETE FROM students WHERE student_ID = ?;",
            (student_ID,)
        )

    def personal_number_exists(self, personal_number, exclude_student_id=None):
        query = "SELECT 1 FROM students WHERE personal_number = ?"
        params = [personal_number]
        if exclude_student_id:
            query += " AND student_ID != ?"
            params.append(exclude_student_id)
        result = self.query(query, params)
        return len(result) > 0

    def get_students_count(self, course_id=None, shift_id=None):
        query = "SELECT COUNT(*) as cnt FROM students s WHERE 1=1"
        params = []
        if course_id:
            query += " AND s.course_ID = ?"
            params.append(course_id)
        if shift_id:
            query += " AND s.shift_ID = ?"
            params.append(shift_id)
        result = self.query_one(query, params)
        return result['cnt'] if result else 0
    
    
    
    
    # Журнал
