from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.secret_key = 'library_secret_key_2024'

DB_PATH = 'library.db'
FINE_PER_DAY = 5  # ₹5 per day fine

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        isbn TEXT UNIQUE,
        genre TEXT,
        total_copies INTEGER DEFAULT 1,
        available_copies INTEGER DEFAULT 1,
        added_date TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT,
        join_date TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS issued_books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER,
        member_id INTEGER,
        issue_date TEXT NOT NULL,
        due_date TEXT NOT NULL,
        return_date TEXT,
        fine_amount REAL DEFAULT 0,
        fine_paid INTEGER DEFAULT 0,
        status TEXT DEFAULT 'issued',
        FOREIGN KEY(book_id) REFERENCES books(id),
        FOREIGN KEY(member_id) REFERENCES members(id)
    )''')

    # Seed sample books
    c.execute("SELECT COUNT(*) FROM books")
    if c.fetchone()[0] == 0:
        sample_books = [
            ("The Alchemist", "Paulo Coelho", "978-0062315007", "Fiction", 5, 5),
            ("Atomic Habits", "James Clear", "978-0735211292", "Self-Help", 4, 4),
            ("1984", "George Orwell", "978-0451524935", "Dystopian", 6, 6),
            ("To Kill a Mockingbird", "Harper Lee", "978-0061935466", "Classic", 3, 3),
            ("Rich Dad Poor Dad", "Robert Kiyosaki", "978-1612680194", "Finance", 4, 4),
            ("The Great Gatsby", "F. Scott Fitzgerald", "978-0743273565", "Classic", 5, 5),
            ("Sapiens", "Yuval Noah Harari", "978-0062316097", "History", 3, 3),
            ("Python Crash Course", "Eric Matthes", "978-1593279288", "Technology", 4, 4),
        ]
        c.executemany("INSERT INTO books (title, author, isbn, genre, total_copies, available_copies) VALUES (?,?,?,?,?,?)", sample_books)

    conn.commit()
    conn.close()

def calculate_fine(due_date_str, return_date_str=None):
    due_date = datetime.strptime(due_date_str, "%Y-%m-%d")
    check_date = datetime.strptime(return_date_str, "%Y-%m-%d") if return_date_str else datetime.now()
    if check_date > due_date:
        days_late = (check_date - due_date).days
        return days_late * FINE_PER_DAY
    return 0

# ─── ROUTES ───────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    conn = get_db()
    total_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    total_members = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
    active_issues = conn.execute("SELECT COUNT(*) FROM issued_books WHERE status='issued'").fetchone()[0]
    overdue = conn.execute(
        "SELECT COUNT(*) FROM issued_books WHERE status='issued' AND due_date < date('now')"
    ).fetchone()[0]
    recent_issues = conn.execute('''
        SELECT ib.id, b.title, m.name, ib.issue_date, ib.due_date, ib.status
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.id
        JOIN members m ON ib.member_id = m.id
        ORDER BY ib.issue_date DESC LIMIT 5
    ''').fetchall()
    conn.close()
    return render_template('index.html', total_books=total_books, total_members=total_members,
                           active_issues=active_issues, overdue=overdue, recent_issues=recent_issues)

# ── BOOKS ──────────────────────────────────────────────────────────────────────

@app.route('/books')
def books():
    search = request.args.get('search', '')
    conn = get_db()
    if search:
        rows = conn.execute(
            "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR genre LIKE ?",
            (f'%{search}%', f'%{search}%', f'%{search}%')
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM books ORDER BY title").fetchall()
    conn.close()
    return render_template('books.html', books=rows, search=search)

@app.route('/books/add', methods=['GET', 'POST'])
def add_book():
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        isbn = request.form.get('isbn', '')
        genre = request.form.get('genre', '')
        copies = int(request.form.get('copies', 1))
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO books (title, author, isbn, genre, total_copies, available_copies) VALUES (?,?,?,?,?,?)",
                (title, author, isbn, genre, copies, copies)
            )
            conn.commit()
            flash('Book added successfully!', 'success')
        except sqlite3.IntegrityError:
            flash('ISBN already exists!', 'error')
        finally:
            conn.close()
        return redirect(url_for('books'))
    return render_template('add_book.html')

@app.route('/books/edit/<int:book_id>', methods=['GET', 'POST'])
def edit_book(book_id):
    conn = get_db()
    book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        isbn = request.form.get('isbn', '')
        genre = request.form.get('genre', '')
        total = int(request.form.get('copies', 1))
        issued = conn.execute(
            "SELECT COUNT(*) FROM issued_books WHERE book_id=? AND status='issued'", (book_id,)
        ).fetchone()[0]
        available = total - issued
        conn.execute(
            "UPDATE books SET title=?, author=?, isbn=?, genre=?, total_copies=?, available_copies=? WHERE id=?",
            (title, author, isbn, genre, total, max(0, available), book_id)
        )
        conn.commit()
        conn.close()
        flash('Book updated!', 'success')
        return redirect(url_for('books'))
    conn.close()
    return render_template('edit_book.html', book=book)

@app.route('/books/delete/<int:book_id>')
def delete_book(book_id):
    conn = get_db()
    active = conn.execute(
        "SELECT COUNT(*) FROM issued_books WHERE book_id=? AND status='issued'", (book_id,)
    ).fetchone()[0]
    if active:
        flash('Cannot delete — book has active issues!', 'error')
    else:
        conn.execute("DELETE FROM books WHERE id=?", (book_id,))
        conn.commit()
        flash('Book deleted.', 'success')
    conn.close()
    return redirect(url_for('books'))

# ── MEMBERS ────────────────────────────────────────────────────────────────────

@app.route('/members')
def members():
    search = request.args.get('search', '')
    conn = get_db()
    if search:
        rows = conn.execute(
            "SELECT * FROM members WHERE name LIKE ? OR email LIKE ?",
            (f'%{search}%', f'%{search}%')
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM members ORDER BY name").fetchall()
    conn.close()
    return render_template('members.html', members=rows, search=search)

@app.route('/members/add', methods=['GET', 'POST'])
def add_member():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form.get('phone', '')
        conn = get_db()
        try:
            conn.execute("INSERT INTO members (name, email, phone) VALUES (?,?,?)", (name, email, phone))
            conn.commit()
            flash('Member registered successfully!', 'success')
        except sqlite3.IntegrityError:
            flash('Email already registered!', 'error')
        finally:
            conn.close()
        return redirect(url_for('members'))
    return render_template('add_member.html')

@app.route('/members/delete/<int:member_id>')
def delete_member(member_id):
    conn = get_db()
    active = conn.execute(
        "SELECT COUNT(*) FROM issued_books WHERE member_id=? AND status='issued'", (member_id,)
    ).fetchone()[0]
    if active:
        flash('Cannot delete — member has active issued books!', 'error')
    else:
        conn.execute("DELETE FROM members WHERE id=?", (member_id,))
        conn.commit()
        flash('Member removed.', 'success')
    conn.close()
    return redirect(url_for('members'))

# ── ISSUE / RETURN ─────────────────────────────────────────────────────────────

@app.route('/issue', methods=['GET', 'POST'])
def issue_book():
    conn = get_db()
    if request.method == 'POST':
        book_id = int(request.form['book_id'])
        member_id = int(request.form['member_id'])
        days = int(request.form.get('loan_days', 14))
        issue_date = datetime.now().strftime("%Y-%m-%d")
        due_date = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")

        book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        if book['available_copies'] < 1:
            flash('No copies available!', 'error')
        else:
            conn.execute(
                "INSERT INTO issued_books (book_id, member_id, issue_date, due_date) VALUES (?,?,?,?)",
                (book_id, member_id, issue_date, due_date)
            )
            conn.execute("UPDATE books SET available_copies = available_copies - 1 WHERE id=?", (book_id,))
            conn.commit()
            flash(f'Book issued successfully! Due date: {due_date}', 'success')
            conn.close()
            return redirect(url_for('issued_books'))

    books_list = conn.execute("SELECT * FROM books WHERE available_copies > 0 ORDER BY title").fetchall()
    members_list = conn.execute("SELECT * FROM members ORDER BY name").fetchall()
    conn.close()
    return render_template('issue_book.html', books=books_list, members=members_list)

@app.route('/issued')
def issued_books():
    conn = get_db()
    today = datetime.now().strftime("%Y-%m-%d")
    rows = conn.execute('''
        SELECT ib.id, b.title, b.author, m.name, m.email,
               ib.issue_date, ib.due_date, ib.return_date,
               ib.fine_amount, ib.fine_paid, ib.status
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.id
        JOIN members m ON ib.member_id = m.id
        ORDER BY ib.issue_date DESC
    ''').fetchall()

    records = []
    for r in rows:
        rec = dict(r)
        if rec['status'] == 'issued':
            rec['current_fine'] = calculate_fine(rec['due_date'])
            rec['is_overdue'] = rec['due_date'] < today
        else:
            rec['current_fine'] = rec['fine_amount']
            rec['is_overdue'] = False
        records.append(rec)

    conn.close()
    return render_template('issued_books.html', records=records, today=today)

@app.route('/return/<int:issue_id>', methods=['GET', 'POST'])
def return_book(issue_id):
    conn = get_db()
    record = conn.execute('''
        SELECT ib.*, b.title, m.name FROM issued_books ib
        JOIN books b ON ib.book_id = b.id
        JOIN members m ON ib.member_id = m.id
        WHERE ib.id=?
    ''', (issue_id,)).fetchone()

    return_date = datetime.now().strftime("%Y-%m-%d")
    fine = calculate_fine(record['due_date'], return_date)

    if request.method == 'POST':
        fine_paid = 1 if request.form.get('fine_paid') else 0
        conn.execute(
            "UPDATE issued_books SET return_date=?, fine_amount=?, fine_paid=?, status='returned' WHERE id=?",
            (return_date, fine, fine_paid, issue_id)
        )
        conn.execute("UPDATE books SET available_copies = available_copies + 1 WHERE id=?", (record['book_id'],))
        conn.commit()
        conn.close()
        flash(f'Book returned successfully! Fine: ₹{fine}', 'success')
        return redirect(url_for('issued_books'))

    conn.close()
    return render_template('return_book.html', record=record, fine=fine, return_date=return_date)

# ── REPORTS ────────────────────────────────────────────────────────────────────

@app.route('/reports')
def reports():
    conn = get_db()
    overdue_books = conn.execute('''
        SELECT ib.id, b.title, m.name, m.email, m.phone,
               ib.issue_date, ib.due_date,
               (julianday('now') - julianday(ib.due_date)) AS days_late
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.id
        JOIN members m ON ib.member_id = m.id
        WHERE ib.status='issued' AND ib.due_date < date('now')
        ORDER BY ib.due_date ASC
    ''').fetchall()

    total_fine = conn.execute(
        "SELECT SUM(fine_amount) FROM issued_books WHERE status='returned'"
    ).fetchone()[0] or 0
    unpaid_fine = conn.execute(
        "SELECT SUM(fine_amount) FROM issued_books WHERE status='returned' AND fine_paid=0"
    ).fetchone()[0] or 0

    top_books = conn.execute('''
        SELECT b.title, b.author, COUNT(ib.id) as issue_count
        FROM issued_books ib JOIN books b ON ib.book_id=b.id
        GROUP BY b.id ORDER BY issue_count DESC LIMIT 5
    ''').fetchall()

    conn.close()
    return render_template('reports.html', overdue_books=overdue_books,
                           total_fine=total_fine, unpaid_fine=unpaid_fine,
                           top_books=top_books, fine_per_day=FINE_PER_DAY)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
