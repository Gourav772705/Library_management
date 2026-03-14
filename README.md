# 📚 Library Management System

A full-featured Library Management System built with **Flask (Python)** + **HTML/CSS** + **SQLite**.

---

## ✅ Features

| Feature | Details |
|---|---|
| 📖 Book Inventory | Add, edit, delete books with stock tracking |
| 👥 Member Management | Register and manage library members |
| 🔄 Issue & Return | Issue books (stock reduces), return (stock increases) |
| ⚠️ Fine System | Auto fine of ₹5/day for late returns |
| 📊 Reports | Overdue list, fine summary, most-issued books |
| 🔍 Search | Search books and members |

---

## 📁 Project Structure

```
library_management/
├── app.py                  ← Main Flask application
├── requirements.txt        ← Python dependencies
├── library.db              ← SQLite database (auto-created on first run)
└── templates/
    ├── base.html           ← Shared layout/sidebar
    ├── index.html          ← Dashboard
    ├── books.html          ← Book list
    ├── add_book.html       ← Add book form
    ├── edit_book.html      ← Edit book form
    ├── members.html        ← Member list
    ├── add_member.html     ← Register member form
    ├── issue_book.html     ← Issue book form
    ├── issued_books.html   ← All issued/returned records
    ├── return_book.html    ← Return + fine confirmation
    └── reports.html        ← Analytics & overdue report
```

---

## 🚀 How to Run (Step-by-Step)

### Step 1 — Install Python
Make sure Python 3.8+ is installed.
```
python --version
```
If not installed → Download from https://www.python.org/downloads/

---

### Step 2 — Open Terminal / Command Prompt
- **Windows**: Press `Win + R`, type `cmd`, hit Enter
- **Mac/Linux**: Open Terminal

---

### Step 3 — Navigate to Project Folder
```bash
cd path/to/library_management
```
Example:
```bash
cd C:\Users\YourName\Downloads\library_management
```

---

### Step 4 — Create a Virtual Environment (Recommended)
```bash
# Create venv
python -m venv venv

# Activate it:
# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate
```
You'll see `(venv)` prefix in your terminal.

---

### Step 5 — Install Dependencies
```bash
pip install -r requirements.txt
```

---

### Step 6 — Run the Application
```bash
python app.py
```

You should see:
```
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

---

### Step 7 — Open in Browser
Visit → **http://127.0.0.1:5000**

The database (`library.db`) is created automatically with 8 sample books pre-loaded.

---

## 🔧 How to Use

### Issue a Book
1. First add a **Member** (Members → Add Member)
2. Go to **Issue Book**
3. Select the book and member, set loan days
4. Click "Issue Book" — stock decreases automatically

### Return a Book
1. Go to **Issued Books**
2. Click **Return** on any active issue
3. Fine is auto-calculated if overdue (₹5/day)
4. Check "Fine collected" if payment received
5. Confirm return — stock increases automatically

### Change Fine Rate
Open `app.py` and edit line:
```python
FINE_PER_DAY = 5  # Change to any amount (in ₹)
```

---

## 🛑 To Stop the Server
Press `Ctrl + C` in the terminal.

---

## 💡 Troubleshooting

| Problem | Solution |
|---|---|
| `ModuleNotFoundError: flask` | Run `pip install flask` |
| `Port already in use` | Run `python app.py` after changing port: add `app.run(port=5001)` |
| Database issues | Delete `library.db` and restart — it will be recreated |
| `venv\Scripts\activate` fails on Windows | Run PowerShell as admin and type: `Set-ExecutionPolicy RemoteSigned` |
