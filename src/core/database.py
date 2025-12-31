import sqlite3
import time
import os
from typing import Dict, Any, List, Optional

class DatabaseManager:
    def __init__(self, db_path: str = "data.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        """Initialize the database table."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        # Schema definition based on Data Dictionary
        # Timestamps are stored as INTEGER (Unix Timestamp) for simpler comparison, or REAL. 
        # Requirements suggest UTC Timestamp (Integer or String). I will use INTEGER (Unix time).
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT UNIQUE NOT NULL,
                name TEXT,
                
                -- Basic / High School
                member_file BOOLEAN DEFAULT 0,
                high_school_file BOOLEAN DEFAULT 0,
                party_file BOOLEAN DEFAULT 0,
                
                -- Bachelor
                b_register BOOLEAN DEFAULT 0,
                b_grade BOOLEAN DEFAULT 0,
                b_graduate BOOLEAN DEFAULT 0,
                b_diploma BOOLEAN DEFAULT 0,
                
                -- Master
                m_reality BOOLEAN DEFAULT 0,
                m_admission BOOLEAN DEFAULT 0,
                m_register BOOLEAN DEFAULT 0,
                m_grade BOOLEAN DEFAULT 0,
                m_application BOOLEAN DEFAULT 0,
                m_graduate BOOLEAN DEFAULT 0,
                m_diploma BOOLEAN DEFAULT 0,
                
                -- PhD
                d_letter BOOLEAN DEFAULT 0,
                d_sign BOOLEAN DEFAULT 0,
                d_reality BOOLEAN DEFAULT 0,
                d_admission BOOLEAN DEFAULT 0,
                d_register BOOLEAN DEFAULT 0,
                d_grade BOOLEAN DEFAULT 0,
                d_application BOOLEAN DEFAULT 0,
                d_graduate BOOLEAN DEFAULT 0,
                d_diploma BOOLEAN DEFAULT 0,
                
                -- Logistics
                file_location TEXT DEFAULT '',
                
                -- Mail Info
                mail_name TEXT DEFAULT '',
                mail_address TEXT DEFAULT '',
                mail_recipient TEXT DEFAULT '',
                mail_phone TEXT DEFAULT '',
                
                -- Notes
                notes TEXT DEFAULT '',
                
                -- Timestamps (Unix Timestamp, Integer)
                file_update_time INTEGER DEFAULT 0,
                location_update_time INTEGER DEFAULT 0,
                mail_update_time INTEGER DEFAULT 0
            )
        ''')
        
        # Migration: Check if 'notes' column exists
        try:
            cursor.execute("SELECT notes FROM students LIMIT 1")
        except sqlite3.OperationalError:
            # Column missing, add it
            cursor.execute("ALTER TABLE students ADD COLUMN notes TEXT DEFAULT ''")
            
        conn.commit()
        conn.close()

    def get_all_students(self) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_student(self, student_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students WHERE student_id = ?", (student_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def add_student(self, data: Dict[str, Any]):
        """
        Add a new student.
        Initializes timestamps to current time.
        """
        now = int(time.time())
        data['file_update_time'] = now
        data['location_update_time'] = now
        data['mail_update_time'] = now
        
        # Ensure booleans are 0 or 1
        for k, v in data.items():
            if isinstance(v, bool):
                data[k] = 1 if v else 0

        fields = ', '.join(data.keys())
        placeholders = ', '.join(['?'] * len(data))
        values = list(data.values())
        
        conn = self._get_conn()
        cursor = conn.cursor()
        try:
            cursor.execute(f"INSERT INTO students ({fields}) VALUES ({placeholders})", values)
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            raise ValueError(f"Student ID {data.get('student_id')} already exists.")
        conn.close()

    def update_student(self, student_id: str, new_data: Dict[str, Any]):
        """
        Update a student record.
        Automatically updates relevant timestamps based on changed fields.
        """
        current_data = self.get_student(student_id)
        if not current_data:
            raise ValueError(f"Student {student_id} not found.")

        # Define field groups
        file_fields = {
            'name', 'member_file', 'high_school_file', 'party_file',
            'b_register', 'b_grade', 'b_graduate', 'b_diploma',
            'm_reality', 'm_admission', 'm_register', 'm_grade', 'm_application', 'm_graduate', 'm_diploma',
            'd_letter', 'd_sign', 'd_reality', 'd_admission', 'd_register', 'd_grade', 'd_application', 'd_graduate', 'd_diploma',
            'notes'
        }
        location_fields = {'file_location'}
        mail_fields = {'mail_name', 'mail_address', 'mail_recipient', 'mail_phone'}
        
        # Determine timestamps to update
        now = int(time.time())
        updates = {}
        
        update_file_time = False
        update_loc_time = False
        update_mail_time = False
        
        for k, v in new_data.items():
            # Normalize booleans
            if isinstance(v, bool):
                v = 1 if v else 0
            
            # Skip if value is same (accounting for potential None vs '' vs 0 differences if necessary, but assuming strict types for now)
            # Actually, sqlite stores booleans as 0/1, so we should compare carefully.
            curr_val = current_data.get(k)
            
            if curr_val != v:
                updates[k] = v
                if k in file_fields:
                    update_file_time = True
                elif k in location_fields:
                    update_loc_time = True
                elif k in mail_fields:
                    update_mail_time = True
        
        if not updates:
            return # No changes

        if update_file_time:
            updates['file_update_time'] = now
        if update_loc_time:
            updates['location_update_time'] = now
        if update_mail_time:
            updates['mail_update_time'] = now
            
        # Perform Update
        set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values())
        values.append(student_id)
        
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(f"UPDATE students SET {set_clause} WHERE student_id = ?", values)
        conn.commit()
        conn.close()

    def raw_update(self, student_id: str, data: Dict[str, Any]):
        """
        Direct update without timestamp logic (for Sync).
        """
        if not data:
            return
            
        set_clause = ', '.join([f"{k} = ?" for k in data.keys()])
        values = list(data.values())
        values.append(student_id)
        
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(f"UPDATE students SET {set_clause} WHERE student_id = ?", values)
        conn.commit()
        conn.close()

    def raw_insert(self, data: Dict[str, Any]):
        """
        Direct insert without timestamp logic (for Sync).
        """
        fields = ', '.join(data.keys())
        placeholders = ', '.join(['?'] * len(data))
        values = list(data.values())
        
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(f"INSERT INTO students ({fields}) VALUES ({placeholders})", values)
        conn.commit()
        conn.close()

    def delete_student(self, student_id: str):
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
        conn.commit()
        conn.close()
