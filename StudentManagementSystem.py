# Student Management System — Enhanced
# Single-file project with:
# - Themed ttk UI + programmatically generated icons
# - Sample data creation on first run
# - Unit tests generated into tests/ (and runnable via unittest)
# - All previous features (CRUD, photos, CSV, PDF, attendance, role-based auth)

import os
import sqlite3
import shutil
import sys
import subprocess
from datetime import datetime
from io import BytesIO

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from PIL import Image, ImageDraw, ImageFont, ImageTk

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

# ------------------- Paths & Directories -------------------
BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, 'data')
PHOTO_DIR = os.path.join(DATA_DIR, 'photos')
BACKUP_DIR = os.path.join(DATA_DIR, 'backups')
ASSETS_DIR = os.path.join(BASE_DIR, 'assets')
ICONS_DIR = os.path.join(ASSETS_DIR, 'icons')
TESTS_DIR = os.path.join(BASE_DIR, 'tests')
DB_PATH = os.path.join(DATA_DIR, 'students.db')

for d in (DATA_DIR, PHOTO_DIR, BACKUP_DIR, ASSETS_DIR, ICONS_DIR, TESTS_DIR):
    os.makedirs(d, exist_ok=True)

# ------------------- Database Helpers -------------------

def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_conn(); cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE,
            name TEXT,
            department TEXT,
            semester TEXT,
            gender TEXT,
            email TEXT,
            contact TEXT,
            marks INTEGER,
            grade TEXT,
            photo TEXT,
            date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT,
            date TEXT,
            status TEXT
        )
    ''')
    # default admin
    cur.execute('INSERT OR IGNORE INTO users (username,password,role) VALUES (?,?,?)', ('admin','admin','admin'))
    conn.commit(); conn.close()

# Exposed DB operations used by tests and GUI

def add_student_direct(student):
    conn = get_conn(); cur = conn.cursor()
    cur.execute('INSERT INTO students (roll_no,name,department,semester,gender,email,contact,marks,grade,photo) VALUES (?,?,?,?,?,?,?,?,?,?)',
                (student['roll_no'], student['name'], student.get('department'), student.get('semester'), student.get('gender'), student.get('email'), student.get('contact'), student.get('marks'), student.get('grade'), student.get('photo')))
    conn.commit(); conn.close()


def fetch_all_students():
    conn = get_conn(); cur = conn.cursor()
    cur.execute('SELECT roll_no,name,department,semester,gender,email,contact,marks,grade,photo FROM students ORDER BY name')
    rows = cur.fetchall(); conn.close(); return rows


def clear_db_for_tests():
    conn = get_conn(); cur = conn.cursor()
    cur.execute('DELETE FROM students')
    cur.execute('DELETE FROM attendance')
    conn.commit(); conn.close()

# ------------------- Utilities -------------------

def calculate_grade(marks):
    try:
        m = int(marks) 
    except Exception:
        return ''
    if m >= 90:
        return 'A+'
    if m >= 80:
        return 'A'
    if m >= 70:
        return 'B'
    if m >= 60:
        return 'C'
    if m >= 50:
        return 'D'
    return 'F'


def export_to_pdf(path, rows):
    # Minimal PDF export using reportlab if available
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except Exception:
        raise RuntimeError('reportlab required for PDF export (pip install reportlab)')
    c = canvas.Canvas(path, pagesize=letter); w, h = letter
    c.setFont('Helvetica-Bold', 14); c.drawString(40, h-50, 'Student Report')
    c.setFont('Helvetica', 10); y = h-80
    for r in rows:
        line = f"{r[0]} | {r[1]} | Marks: {r[7]} | Grade: {r[8]}"
        c.drawString(40, y, line); y -= 18
        if y < 60: c.showPage(); c.setFont('Helvetica', 10); y = h-50
    c.save()

# ------------------- Sample Data & Icons -------------------

def create_sample_data():
    conn = get_conn(); cur = conn.cursor()
    cur.execute('SELECT COUNT(*) FROM students')
    if cur.fetchone()[0] > 0:
        conn.close(); return False
    sample = [
        ('R001','Aman Kumar','MCA','3','Male','aman@example.com','9876543210',88),
        ('R002','Priya Singh','MCA','2','Female','priya@example.com','9876501234',76),
        ('R003','Rahul Verma','MCA','4','Male','rahul@example.com','9876512340',92),
        ('R004','Sneha Rao','MCA','1','Female','sneha@example.com','9876523451',59),
        ('R005','Karan Jain','MCA','2','Male','karan@example.com','9876534562',45)
    ]
    for r in sample:
        grade = calculate_grade(r[7]); cur.execute('INSERT INTO students (roll_no,name,department,semester,gender,email,contact,marks,grade) VALUES (?,?,?,?,?,?,?,?,?)',
                                                     (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], grade))
    # sample attendance
    for r in sample:
        cur.execute('INSERT INTO attendance (roll_no,date,status) VALUES (?,?,?)', (r[0], datetime.now().strftime('%Y-%m-%d'), 'Present'))
    conn.commit(); conn.close(); return True


def create_icons_programmatically():
    # create simple icons (add, edit, delete, csv, pdf, search) and save to ICONS_DIR
    def save_icon(draw_fn, fname):
        path = os.path.join(ICONS_DIR, fname)
        if os.path.exists(path):
            return
        img = Image.new('RGBA', (64,64), (0,0,0,0))
        draw = ImageDraw.Draw(img)
        draw_fn(draw)
        img.save(path)

    def add_icon(draw):
        draw.ellipse((6,6,58,58), fill=(46,125,50,255))
        draw.line((32,16,32,48), fill='white', width=6)
        draw.line((16,32,48,32), fill='white', width=6)

    def edit_icon(draw):
        draw.rectangle((6,40,58,56), fill=(66,133,244,255))
        draw.polygon([(44,8),(56,20),(20,56),(8,56)], fill=(244,180,0,255))

    def delete_icon(draw):
        draw.rectangle((10,16,54,52), outline=(229,57,53,255), width=6)
        draw.rectangle((20,8,44,16), fill=(229,57,53,255))

    def csv_icon(draw):
        draw.rectangle((6,10,58,54), fill=(3,155,229,255))
        draw.text((18,18), 'CSV', fill='white')

    def pdf_icon(draw):
        draw.rectangle((6,10,58,54), fill=(211,47,47,255))
        draw.text((18,18), 'PDF', fill='white')

    def search_icon(draw):
        draw.ellipse((6,6,40,40), outline=(0,0,0,255), width=6)
        draw.line((38,38,56,56), fill='black', width=6)

    icons = [('add.png', add_icon), ('edit.png', edit_icon), ('delete.png', delete_icon), ('csv.png', csv_icon), ('pdf.png', pdf_icon), ('search.png', search_icon)]
    for fname, fn in icons:
        save_icon(fn, fname)

# ------------------- Tests Generator -------------------

def write_unit_tests():
    # writes simple unittest files into tests/
    test_db = '''import unittest
import os
import sqlite3
from StudentManagementSystem import get_conn, init_db, add_student_direct, fetch_all_students, clear_db_for_tests

class TestDB(unittest.TestCase):
    def setUp(self):
        init_db()
        clear_db_for_tests()

    def test_add_and_fetch(self):
        student = {'roll_no':'T001','name':'Test Student','marks':75,'grade':'B'}
        add_student_direct(student)
        rows = fetch_all_students()
        self.assertTrue(any(r[0]=='T001' for r in rows))

    def tearDown(self):
        clear_db_for_tests()

if __name__=='__main__':
    unittest.main()
'''
    path = os.path.join(TESTS_DIR, 'test_db.py')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(test_db)

    test_crud = '''import unittest
from StudentManagementSystem import init_db, clear_db_for_tests, add_student_direct, get_conn

class TestCRUD(unittest.TestCase):
    def setUp(self):
        init_db(); clear_db_for_tests()
    def test_crud_ops(self):
        s = {'roll_no':'T002','name':'CRUD Student','marks':66,'grade':'C'}
        add_student_direct(s)
        conn = get_conn(); cur = conn.cursor(); cur.execute("SELECT name FROM students WHERE roll_no='T002'"); row = cur.fetchone(); conn.close()
        self.assertIsNotNone(row)
    def tearDown(self):
        clear_db_for_tests()

if __name__=='__main__':
    unittest.main()
'''
    with open(os.path.join(TESTS_DIR, 'test_crud.py'), 'w', encoding='utf-8') as f:
        f.write(test_crud)

# ------------------- Custom Password Dialog -------------------
class PasswordDialog(tk.Toplevel):
    def __init__(self, parent, title, prompt):
        super().__init__(parent)
        self.title(title)
        self.geometry('300x150')
        self.resizable(False, False)
        self.configure(bg='#2C3E50')
        self.result = None
        
        # Make dialog modal
        self.transient(parent)
        self.grab_set()
        
        # Center on parent
        self.geometry(f"+{parent.winfo_rootx()+50}+{parent.winfo_rooty()+50}")
        
        # Create UI
        main_frame = tk.Frame(self, bg='#2C3E50', padx=20, pady=20)
        main_frame.pack(fill='both', expand=True)
        
        tk.Label(main_frame, text=prompt, font=('Segoe UI', 10), 
                fg='white', bg='#2C3E50').pack(anchor='w', pady=(0, 10))
        
        self.entry = ttk.Entry(main_frame, font=('Segoe UI', 10), show='*', width=25)
        self.entry.pack(fill='x', pady=(0, 20))
        self.entry.focus()
        
        btn_frame = tk.Frame(main_frame, bg='#2C3E50')
        btn_frame.pack(fill='x')
        
        ttk.Button(btn_frame, text='OK', 
                  command=self.ok_clicked, style='Primary.TButton').pack(side='right', padx=(10, 0))
        ttk.Button(btn_frame, text='Cancel', 
                  command=self.cancel_clicked).pack(side='right')
        
        # Bind Enter and Escape keys
        self.entry.bind('<Return>', lambda e: self.ok_clicked())
        self.bind('<Escape>', lambda e: self.cancel_clicked())
        
    def ok_clicked(self):
        self.result = self.entry.get()
        self.destroy()
        
    def cancel_clicked(self):
        self.result = None
        self.destroy()

# ------------------- Themed UI App -------------------
class App(tk.Tk):
    def __init__(self, username, role):
        super().__init__()
        self.username = username; self.role = role
        self.title(f"Student Management — {username} ({role})")
        self.geometry('1200x750')
        self.minsize(1150,700)
        self.conn = get_conn(); self.cur = self.conn.cursor()
        self.selected_photo = None
        self._build_style()
        self._build_ui()
        self.refresh_all()

    def _build_style(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        
        # Modern color scheme
        style.configure('TButton', padding=(12, 6), font=('Segoe UI', 10), relief='flat')
        style.configure('Primary.TButton', background='#4CAF50', foreground='white')
        style.configure('Secondary.TButton', background='#2196F3', foreground='white')
        style.configure('Danger.TButton', background='#f44336', foreground='white')
        style.configure('TLabel', font=('Segoe UI', 10))
        style.configure('Header.TLabel', font=('Segoe UI', 18, 'bold'), foreground='#2C3E50')
        style.configure('Subheader.TLabel', font=('Segoe UI', 12, 'bold'), foreground='#34495E')
        style.configure('Card.TFrame', background='white', relief='raised', borderwidth=1)
        style.configure('Stats.TLabel', font=('Segoe UI', 11, 'bold'), foreground='#2C3E50')
        style.configure('StatsValue.TLabel', font=('Segoe UI', 14, 'bold'), foreground='#27AE60')
        
        # Configure notebook
        style.configure('TNotebook', background='#ECF0F1')
        style.configure('TNotebook.Tab', font=('Segoe UI', 10, 'bold'), padding=(15, 8))

    def _build_ui(self):
        # Configure main window background
        self.configure(background='#ECF0F1')
        
        # Header with gradient effect simulation
        header = tk.Frame(self, bg='#2C3E50', height=80)
        header.pack(fill='x', padx=0, pady=0)
        header.pack_propagate(False)
        
        header_content = tk.Frame(header, bg='#2C3E50')
        header_content.pack(fill='both', expand=True, padx=20, pady=10)
        
        title = tk.Label(header_content, text='Student Management System', 
                        font=('Segoe UI', 20, 'bold'), fg='white', bg='#2C3E50')
        title.pack(side='left')
        
        user_info = tk.Frame(header_content, bg='#2C3E50')
        user_info.pack(side='right')
        
        tk.Label(user_info, text=f'Welcome, {self.username}', 
                font=('Segoe UI', 11), fg='#BDC3C7', bg='#2C3E50').pack(anchor='e')
        role_label = tk.Label(user_info, text=f'Role: {self.role.title()}', 
                font=('Segoe UI', 10), fg='#7F8C8D', bg='#2C3E50')
        role_label.pack(anchor='e')
        
        # Main content area
        main_content = tk.Frame(self, bg='#ECF0F1')
        main_content.pack(fill='both', expand=True, padx=15, pady=15)

        # Notebook with modern styling
        nb = ttk.Notebook(main_content)
        nb.pack(fill='both', expand=True)
        
        self.tab_dashboard = ttk.Frame(nb, style='Card.TFrame')
        self.tab_manage = ttk.Frame(nb, style='Card.TFrame')
        self.tab_att = ttk.Frame(nb, style='Card.TFrame')
        
        nb.add(self.tab_dashboard, text='📊 Dashboard')
        nb.add(self.tab_manage, text='👥 Student Management')
        nb.add(self.tab_att, text='📅 Attendance')

        self._build_dashboard(self.tab_dashboard)
        self._build_manage(self.tab_manage)
        self._build_attendance(self.tab_att)

    def _build_dashboard(self, parent):
        # Stats cards at top
        stats_frame = tk.Frame(parent, bg='#ECF0F1')
        stats_frame.pack(fill='x', pady=(0, 15))
        
        stats_data = [
            ("Total Students", "0", "#3498DB"),
            ("Average Marks", "0", "#2ECC71"), 
            ("Pass Percentage", "0%", "#E74C3C"),
            ("Attendance Today", "0%", "#9B59B6")
        ]
        
        self.stats_labels = {}
        for i, (title, value, color) in enumerate(stats_data):
            card = tk.Frame(stats_frame, bg='white', relief='raised', borderwidth=1)
            card.pack(side='left', fill='x', expand=True, padx=(0, 10))
            card.pack_propagate(False)
            card.configure(height=100, width=200)
            
            inner = tk.Frame(card, bg='white')
            inner.pack(fill='both', expand=True, padx=15, pady=10)
            
            tk.Label(inner, text=title, font=('Segoe UI', 11), 
                    fg='#7F8C8D', bg='white').pack(anchor='w')
            value_label = tk.Label(inner, text=value, font=('Segoe UI', 18, 'bold'), 
                                 fg=color, bg='white')
            value_label.pack(anchor='w', pady=(5, 0))
            
            self.stats_labels[title] = value_label

        # Export buttons
        export_frame = tk.Frame(parent, bg='#ECF0F1')
        export_frame.pack(fill='x', pady=10)
        
        ttk.Button(export_frame, text='📊 Export CSV', 
                  command=self.export_csv, style='Secondary.TButton').pack(side='left', padx=(0, 10))
        ttk.Button(export_frame, text='📄 Export PDF', 
                  command=self.export_pdf, style='Secondary.TButton').pack(side='left', padx=(0, 10))
        ttk.Button(export_frame, text='🧪 Run Tests', 
                  command=self.run_tests).pack(side='left')

        # Charts area
        chart_container = tk.Frame(parent, bg='white', relief='sunken', borderwidth=1)
        chart_container.pack(fill='both', expand=True, pady=(10, 0))
        
        self.chart_holder = tk.Frame(chart_container, bg='white')
        self.chart_holder.pack(fill='both', expand=True, padx=10, pady=10)

    def _build_manage(self, parent):
        main_frame = tk.Frame(parent, bg='#ECF0F1')
        main_frame.pack(fill='both', expand=True)
        
        # Left panel - Form
        left = tk.Frame(main_frame, bg='white', relief='raised', borderwidth=1)
        left.pack(side='left', fill='y', padx=(0, 10), pady=10)
        left.pack_propagate(False)
        left.configure(width=350)
        
        form_header = tk.Frame(left, bg='#34495E', height=40)
        form_header.pack(fill='x', padx=0, pady=0)
        form_header.pack_propagate(False)
        tk.Label(form_header, text='Student Information', font=('Segoe UI', 12, 'bold'), 
                fg='white', bg='#34495E').pack(expand=True)
        
        form_content = tk.Frame(left, bg='white')
        form_content.pack(fill='both', expand=True, padx=15, pady=15)
        
        fields = [
            ('Roll No', 'roll_no', True),
            ('Name', 'name', True),
            ('Department', 'department', False),
            ('Semester', 'semester', False),
            ('Gender', 'gender', False),
            ('Email', 'email', False),
            ('Contact', 'contact', False),
            ('Marks', 'marks', False)
        ]
        
        self.entries = {}
        for i, (label, key, required) in enumerate(fields):
            row = tk.Frame(form_content, bg='white')
            row.pack(fill='x', pady=6)
            
            star = "*" if required else ""
            lbl = tk.Label(row, text=f"{label}{star}", font=('Segoe UI', 9), 
                          fg='#2C3E50' if required else '#7F8C8D', bg='white', width=12, anchor='w')
            lbl.pack(side='left')
            
            if key == 'gender':
                ent = ttk.Combobox(row, values=['Male', 'Female', 'Other'], state='readonly', width=20)
            else:
                ent = ttk.Entry(row, width=23, font=('Segoe UI', 9))
            ent.pack(side='left', fill='x', expand=True)
            self.entries[key] = ent

        # Photo upload
        photo_frame = tk.Frame(form_content, bg='white')
        photo_frame.pack(fill='x', pady=10)
        
        ttk.Button(photo_frame, text='📷 Upload Photo', 
                  command=self.upload_photo, width=20).pack(pady=5)
        
        self.photo_label = tk.Label(photo_frame, text='No photo selected', 
                                   bg='white', fg='#7F8C8D', font=('Segoe UI', 9))
        self.photo_label.pack()
        
        # Action buttons
        btn_frame = tk.Frame(form_content, bg='white')
        btn_frame.pack(fill='x', pady=15)
        
        self.btn_add = ttk.Button(btn_frame, text='➕ Add Student', 
                                 command=self.add_student, style='Primary.TButton')
        self.btn_add.pack(fill='x', pady=3)
        
        self.btn_update = ttk.Button(btn_frame, text='✏️ Update Student', 
                                    command=self.update_student, style='Secondary.TButton')
        self.btn_update.pack(fill='x', pady=3)
        
        self.btn_delete = ttk.Button(btn_frame, text='🗑️ Delete Student', 
                                    command=self.delete_student, style='Danger.TButton')
        self.btn_delete.pack(fill='x', pady=3)
        
        ttk.Button(btn_frame, text='🔄 Clear Form', 
                  command=self.clear_form).pack(fill='x', pady=3)
        
        if self.role != 'admin':
            self.btn_add.config(state='disabled')
            self.btn_update.config(state='disabled')
            self.btn_delete.config(state='disabled')

        # Right panel - Student list
        right = tk.Frame(main_frame, bg='white', relief='raised', borderwidth=1)
        right.pack(side='right', fill='both', expand=True, pady=10)
        
        list_header = tk.Frame(right, bg='#34495E', height=40)
        list_header.pack(fill='x', padx=0, pady=0)
        list_header.pack_propagate(False)
        tk.Label(list_header, text='Student Records', font=('Segoe UI', 12, 'bold'), 
                fg='white', bg='#34495E').pack(expand=True)
        
        # Search frame
        search_frame = tk.Frame(right, bg='white')
        search_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Label(search_frame, text='Search:', background='white').pack(side='left')
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side='left', padx=5)
        search_entry.bind('<KeyRelease>', self.on_search)
        
        ttk.Button(search_frame, text='🔍', width=3, 
                  command=self.on_search).pack(side='left', padx=2)

        # Treeview with scrollbar
        tree_frame = tk.Frame(right, bg='white')
        tree_frame.pack(fill='both', expand=True, padx=10, pady=(0, 10))
        
        cols = ('roll_no','name','department','semester','gender','email','contact','marks','grade')
        self.tree = ttk.Treeview(tree_frame, columns=cols, show='headings', height=15)
        
        # Configure columns
        columns_config = {
            'roll_no': ('Roll No', 80),
            'name': ('Name', 150),
            'department': ('Department', 120),
            'semester': ('Semester', 80),
            'gender': ('Gender', 80),
            'email': ('Email', 150),
            'contact': ('Contact', 120),
            'marks': ('Marks', 80),
            'grade': ('Grade', 80)
        }
        
        for col, (heading, width) in columns_config.items():
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor='center')
        
        vsb = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscroll=vsb.set, xscroll=hsb.set)
        
        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        self.tree.bind('<<TreeviewSelect>>', self.on_tree_select)

    def _build_attendance(self, parent):
        main_frame = tk.Frame(parent, bg='#ECF0F1')
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Input frame
        input_frame = tk.Frame(main_frame, bg='white', relief='raised', borderwidth=1)
        input_frame.pack(fill='x', pady=(0, 10))
        
        header = tk.Frame(input_frame, bg='#34495E', height=40)
        header.pack(fill='x')
        header.pack_propagate(False)
        tk.Label(header, text='Mark Attendance', font=('Segoe UI', 12, 'bold'), 
                fg='white', bg='#34495E').pack(expand=True)
        
        form_frame = tk.Frame(input_frame, bg='white')
        form_frame.pack(fill='x', padx=15, pady=15)
        
        ttk.Label(form_frame, text='Roll No:', background='white').grid(row=0, column=0, sticky='w', pady=5)
        self.att_roll = ttk.Entry(form_frame, width=15)
        self.att_roll.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(form_frame, text='Date:', background='white').grid(row=0, column=2, sticky='w', padx=(20,0), pady=5)
        self.att_date = ttk.Entry(form_frame, width=15)
        self.att_date.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.att_date.grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Label(form_frame, text='Status:', background='white').grid(row=0, column=4, sticky='w', padx=(20,0), pady=5)
        self.att_status = ttk.Combobox(form_frame, values=['Present', 'Absent'], 
                                      state='readonly', width=12)
        self.att_status.set('Present')
        self.att_status.grid(row=0, column=5, padx=5, pady=5)
        
        ttk.Button(form_frame, text='✅ Mark Attendance', 
                  command=self.mark_att, style='Primary.TButton').grid(row=0, column=6, padx=15, pady=5)
        
        # Attendance records
        records_frame = tk.Frame(main_frame, bg='white', relief='raised', borderwidth=1)
        records_frame.pack(fill='both', expand=True)
        
        records_header = tk.Frame(records_frame, bg='#34495E', height=40)
        records_header.pack(fill='x')
        records_header.pack_propagate(False)
        tk.Label(records_header, text='Attendance Records', font=('Segoe UI', 12, 'bold'), 
                fg='white', bg='#34495E').pack(expand=True)
        
        tree_frame = tk.Frame(records_frame, bg='white')
        tree_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.tree_att = ttk.Treeview(tree_frame, columns=('roll','date','status'), show='headings', height=15)
        self.tree_att.heading('roll', text='Roll No')
        self.tree_att.heading('date', text='Date')
        self.tree_att.heading('status', text='Status')
        self.tree_att.column('roll', width=100, anchor='center')
        self.tree_att.column('date', width=120, anchor='center')
        self.tree_att.column('status', width=100, anchor='center')
        
        vsb = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree_att.yview)
        hsb = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.tree_att.xview)
        self.tree_att.configure(yscroll=vsb.set, xscroll=hsb.set)
        
        self.tree_att.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

    # ------------------- Search Functionality -------------------
    def on_search(self, event=None):
        query = self.search_var.get().lower()
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        rows = fetch_all_students()
        for row in rows:
            if any(query in str(cell).lower() for cell in row):
                self.tree.insert('', tk.END, values=row)

    # ------------------- Actions -------------------
    def run_tests(self):
        if not os.listdir(TESTS_DIR):
            write_unit_tests()
        proc = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', TESTS_DIR], capture_output=True, text=True)
        out = proc.stdout + '\n' + proc.stderr
        messagebox.showinfo('Tests Output', out[:10000])

    def upload_photo(self):
        p = filedialog.askopenfilename(filetypes=[('Image','*.png;*.jpg;*.jpeg;*.bmp')])
        if not p: return
        ext = os.path.splitext(p)[1]; dest = os.path.join(PHOTO_DIR, f"{datetime.now().strftime('%Y%m%d%H%M%S')}{ext}")
        shutil.copy(p, dest); self.selected_photo = dest; self._show_thumb(dest)

    def _show_thumb(self, path, size=(90,90)):
        try:
            img = Image.open(path); img.thumbnail(size); photo = ImageTk.PhotoImage(img); self.photo_label.config(image=photo); self.photo_label.image = photo
            self.photo_label.config(text='')
        except Exception:
            self.photo_label.config(image='', text='(no preview)')

    def add_student(self):
        if self.role != 'admin': messagebox.showwarning('Access','Admin only'); return
        data = {k: v.get().strip() for k,v in self.entries.items()}
        if not data['roll_no'] or not data['name']: messagebox.showwarning('Validation','Roll and Name required'); return
        marks = data['marks'] if data['marks'].isdigit() else None
        grade = calculate_grade(marks) if marks else ''
        try:
            conn = get_conn(); cur = conn.cursor(); cur.execute('INSERT INTO students (roll_no,name,department,semester,gender,email,contact,marks,grade,photo) VALUES (?,?,?,?,?,?,?,?,?,?)',
                                               (data['roll_no'], data['name'], data['department'], data['semester'], data['gender'], data['email'], data['contact'], marks, grade, self.selected_photo))
            conn.commit(); conn.close(); messagebox.showinfo('Success','Student added successfully!'); self.refresh_all(); self.clear_form()
        except sqlite3.IntegrityError:
            messagebox.showerror('Error','Roll number must be unique')
        except Exception as e:
            messagebox.showerror('Error', str(e))

    def update_student(self):
        if self.role != 'admin': messagebox.showwarning('Access','Admin only'); return
        sel = self.tree.selection();
        if not sel: messagebox.showwarning('Select','Select a student to update'); return
        old = self.tree.item(sel[0])['values'][0]
        data = {k: v.get().strip() for k,v in self.entries.items()}
        marks = data['marks'] if data['marks'].isdigit() else None; grade = calculate_grade(marks) if marks else ''
        conn = get_conn(); cur = conn.cursor(); cur.execute('UPDATE students SET roll_no=?,name=?,department=?,semester=?,gender=?,email=?,contact=?,marks=?,grade=?,photo=? WHERE roll_no=?',
                                                            (data['roll_no'], data['name'], data['department'], data['semester'], data['gender'], data['email'], data['contact'], marks, grade, self.selected_photo or self.tree.item(sel[0])['values'][9], old))
        conn.commit(); conn.close(); messagebox.showinfo('Success','Student updated successfully!'); self.refresh_all(); self.clear_form()

    def delete_student(self):
        if self.role != 'admin': messagebox.showwarning('Access','Admin only'); return
        sel = self.tree.selection();
        if not sel: messagebox.showwarning('Select','Select a student to delete'); return
        roll = self.tree.item(sel[0])['values'][0]
        if messagebox.askyesno('Confirm Deletion',f'Are you sure you want to delete student {roll}?'):
            conn = get_conn(); cur = conn.cursor(); cur.execute('SELECT photo FROM students WHERE roll_no=?', (roll,)); row = cur.fetchone()
            if row and row[0] and os.path.exists(row[0]):
                try: os.remove(row[0])
                except Exception: pass
            cur.execute('DELETE FROM students WHERE roll_no=?', (roll,)); conn.commit(); conn.close(); messagebox.showinfo('Success','Student deleted successfully!'); self.refresh_all(); self.clear_form()

    def on_tree_select(self, event):
        sel = self.tree.selection();
        if not sel: return
        vals = self.tree.item(sel[0])['values']
        keys = ['roll_no','name','department','semester','gender','email','contact','marks']
        for i,k in enumerate(keys): 
            self.entries[k].delete(0,tk.END); 
            self.entries[k].insert(0, vals[i] if i < len(vals) else '')
        if len(vals) > 9 and vals[9] and os.path.exists(vals[9]): 
            self._show_thumb(vals[9])
        else:
            self.photo_label.config(image='', text='No photo')
            self.selected_photo = None

    def clear_form(self):
        for v in self.entries.values(): 
            if isinstance(v, ttk.Combobox):
                v.set('')
            else:
                v.delete(0,tk.END)
        self.selected_photo = None
        self.photo_label.config(image='', text='No photo selected')
        self.photo_label.image = None

    def mark_att(self):
        if self.role != 'admin': messagebox.showwarning('Access','Admin only'); return
        roll = self.att_roll.get().strip(); date = self.att_date.get().strip(); status = self.att_status.get().strip()
        if not roll or not date or not status: messagebox.showwarning('Validation','Please fill all fields'); return
        conn = get_conn(); cur = conn.cursor(); cur.execute('INSERT INTO attendance (roll_no,date,status) VALUES (?,?,?)', (roll,date,status)); conn.commit(); conn.close(); messagebox.showinfo('Success','Attendance marked!'); self.load_attendance()

    def load_attendance(self):
        for i in self.tree_att.get_children(): self.tree_att.delete(i)
        conn = get_conn(); cur = conn.cursor(); rows = cur.execute('SELECT roll_no,date,status FROM attendance ORDER BY date DESC').fetchall(); conn.close()
        for r in rows: self.tree_att.insert('', tk.END, values=r)

    def refresh_all(self):
        self.refresh_tree(); self.update_dashboard(); self.load_attendance()

    def refresh_tree(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        rows = fetch_all_students()
        for r in rows: self.tree.insert('', tk.END, values=r)

    def update_dashboard(self):
        conn = get_conn(); cur = conn.cursor()
        
        # Student stats
        cur.execute('SELECT COUNT(*), AVG(marks) FROM students')
        tot, avg = cur.fetchone()
        tot = tot or 0
        avg = avg or 0
        
        cur.execute('SELECT COUNT(*) FROM students WHERE marks>=50')
        passed = cur.fetchone()[0] or 0
        pct = (passed/tot*100) if tot else 0
        
        # Attendance stats
        cur.execute('SELECT COUNT(DISTINCT roll_no) FROM attendance WHERE date = ?', 
                   (datetime.now().strftime('%Y-%m-%d'),))
        today_att = cur.fetchone()[0] or 0
        att_pct = (today_att/tot*100) if tot else 0
        
        conn.close()
        
        # Update stats cards
        self.stats_labels["Total Students"].config(text=str(tot))
        self.stats_labels["Average Marks"].config(text=f"{avg:.1f}")
        self.stats_labels["Pass Percentage"].config(text=f"{pct:.1f}%")
        self.stats_labels["Attendance Today"].config(text=f"{att_pct:.1f}%")
        
        # Update chart
        for w in self.chart_holder.winfo_children(): w.destroy()
        
        conn = get_conn(); cur = conn.cursor()
        cur.execute('SELECT grade, COUNT(*) FROM students WHERE grade IS NOT NULL GROUP BY grade')
        rows = cur.fetchall()
        conn.close()
        
        if rows:
            labels = [r[0] for r in rows]
            sizes = [r[1] for r in rows]
            colors = ['#4CAF50', '#2196F3', '#FF9800', '#F44336', '#9C27B0', '#607D8B']
            
            fig, ax = plt.subplots(figsize=(6, 4), facecolor='white')
            ax.pie(sizes, labels=labels, autopct='%1.1f%%', colors=colors[:len(labels)], 
                   startangle=90, textprops={'fontsize': 9})
            ax.axis('equal')
            ax.set_title('Grade Distribution', fontsize=12, fontweight='bold', pad=20)
            
            canvas = FigureCanvasTkAgg(fig, master=self.chart_holder)
            canvas.draw()
            canvas.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
            plt.close(fig)
        else:
            ttk.Label(self.chart_holder, text='No data available for chart', 
                     font=('Segoe UI', 11), background='white').pack(expand=True)

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV files', '*.csv')])
        if not path: return
        df = pd.read_sql_query('SELECT * FROM students', get_conn())
        df.to_csv(path, index=False)
        messagebox.showinfo('Success', f'Data exported to {path}')

    def export_pdf(self):
        path = filedialog.asksaveasfilename(defaultextension='.pdf', filetypes=[('PDF files', '*.pdf')])
        if not path: return
        rows = self.cur.execute('SELECT roll_no,name,department,semester,gender,email,contact,marks,grade FROM students').fetchall()
        export_to_pdf(path, rows)
        messagebox.showinfo('Success', f'PDF report saved to {path}')

# ------------------- Test & Setup Helpers -------------------

def write_unit_tests():
    # create test files if not exist
    t1 = os.path.join(TESTS_DIR, 'test_db.py')
    if not os.path.exists(t1):
        with open(t1, 'w', encoding='utf-8') as f:
            f.write("""import unittest
from StudentManagementSystem import init_db, clear_db_for_tests, add_student_direct, fetch_all_students

class TestDB(unittest.TestCase):
    def setUp(self):
        init_db(); clear_db_for_tests()
    def test_add(self):
        add_student_direct({'roll_no':'UT1','name':'UT Student','marks':80,'grade':'A'})
        rows = fetch_all_students()
        self.assertTrue(any(r[0]=='UT1' for r in rows))
    def tearDown(self):
        clear_db_for_tests()

if __name__=='__main__':
    unittest.main()
""")
    t2 = os.path.join(TESTS_DIR, 'test_crud.py')
    if not os.path.exists(t2):
        with open(t2, 'w', encoding='utf-8') as f:
            f.write("""import unittest
from StudentManagementSystem import init_db, clear_db_for_tests, add_student_direct, get_conn

class TestCRUD(unittest.TestCase):
    def setUp(self):
        init_db(); clear_db_for_tests()
    def test_crud(self):
        add_student_direct({'roll_no':'UT2','name':'CRUD','marks':65,'grade':'C'})
        conn = get_conn(); cur = conn.cursor(); cur.execute("SELECT name FROM students WHERE roll_no='UT2'"); self.assertIsNotNone(cur.fetchone()); conn.close()
    def tearDown(self):
        clear_db_for_tests()

if __name__=='__main__':
    unittest.main()
""")

# ------------------- Modern Login -------------------
class LoginDlg(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Student Management System - Login')
        self.geometry('800x600')
        self.resizable(False, False)
        self.configure(bg='#2C3E50')
        
        self._build_ui()
        
    def _build_ui(self):
        # Main container
        main_frame = tk.Frame(self, bg='#2C3E50')
        main_frame.pack(fill='both', expand=True, padx=30, pady=40)
        
        # Title
        title = tk.Label(main_frame, text='Student Management', 
                        font=('Segoe UI', 20, 'bold'), fg='white', bg='#2C3E50')
        title.pack(pady=(0, 10))
        
        subtitle = tk.Label(main_frame, text='Login to continue', 
                           font=('Segoe UI', 11), fg='#BDC3C7', bg='#2C3E50')
        subtitle.pack(pady=(0, 30))
        
        # Login form
        form_frame = tk.Frame(main_frame, bg='#2C3E50')
        form_frame.pack(fill='x', pady=10)
        
        # Username
        tk.Label(form_frame, text='Username', font=('Segoe UI', 10), 
                fg='white', bg='#2C3E50').pack(anchor='w', pady=(5, 2))
        self.u = ttk.Entry(form_frame, font=('Segoe UI', 10), width=25)
        self.u.pack(fill='x', pady=(0, 15))
        self.u.focus()
        
        # Password
        tk.Label(form_frame, text='Password', font=('Segoe UI', 10), 
                fg='white', bg='#2C3E50').pack(anchor='w', pady=(5, 2))
        self.p = ttk.Entry(form_frame, font=('Segoe UI', 10), show='*', width=25)
        self.p.pack(fill='x', pady=(0, 20))
        
        # Buttons
        btn_frame = tk.Frame(form_frame, bg='#2C3E50')
        btn_frame.pack(fill='x', pady=10)
        
        ttk.Button(btn_frame, text='🔐 Login', 
                  command=self.do_login, style='Primary.TButton', width=20).pack(pady=5)
        
        ttk.Button(btn_frame, text='👥 Create Viewer Account', 
                  command=self.create_viewer, width=20).pack(pady=5)
        
        # Bind Enter key to login
        self.u.bind('<Return>', lambda e: self.p.focus())
        self.p.bind('<Return>', lambda e: self.do_login())
        
    def do_login(self):
        user = self.u.get().strip()
        pwd = self.p.get().strip()
        
        if not user or not pwd: 
            messagebox.showwarning('Validation', 'Please enter both username and password')
            return
            
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('SELECT role FROM users WHERE username=? AND password=?', (user, pwd))
        row = cur.fetchone()
        conn.close()
        
        if row:
            role = row[0]
            self.destroy()
            app = App(user, role)
            app.mainloop()
        else:
            messagebox.showerror('Login Failed', 'Invalid username or password')
            
    def create_viewer(self):
        user = simpledialog.askstring('Create Viewer', 'Enter username:', parent=self)
        if not user: 
            return
        
        # Use custom password dialog instead of simpledialog
        pwd_dialog = PasswordDialog(self, 'Create Viewer', 'Enter password:')
        self.wait_window(pwd_dialog)
        pwd = pwd_dialog.result
        
        if not pwd: 
            return
        
        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute('INSERT INTO users (username,password,role) VALUES (?,?,?)', 
                       (user, pwd, 'viewer'))
            conn.commit()
            messagebox.showinfo('Success', 'Viewer account created successfully!')
        except sqlite3.IntegrityError:
            messagebox.showerror('Error', 'Username already exists')
        finally:
            conn.close()

# ------------------- Main Entry -------------------
if __name__ == '__main__':
    # Initialize DB & assets
    init_db()
    create_sample_data()
    create_icons_programmatically()
    write_unit_tests()

    # Configure ttk styles for login window
    style = ttk.Style()
    style.configure('Primary.TButton', background='#3498DB', foreground='white')
    
    # Launch login window
    login = LoginDlg()
    login.mainloop()

# ------------------- End of File -------------------