📚 Library Management System

A role-based Library Management Web Application built using Flask (Python) and SQLite.
This system allows administrators and users to manage books, memberships, and transactions efficiently with a clean, responsive Bootstrap UI.

🚀 Features
👩‍💼 Admin Panel

Add, Update, Search, and View Books

Add and Update Memberships

Issue and Return Books

Track Active Issues and Overdue Returns

Manage User Accounts (Admin/User roles)

👤 User Panel

Search for available books

Issue and Return Books

Simple, user-friendly dashboard


🛠️ Tech Stack
| Component       | Technology                 |
| --------------- | -------------------------- |
| **Frontend**    | HTML5, CSS3, Bootstrap 5   |
| **Backend**     | Python (Flask Framework)   |
| **Database**    | SQLite                     |
| **Environment** | Virtual Environment (venv) |


Library-Management-System/
│
├── app.py
├── schema.sql
├── requirements.txt
├── library.db
├── README.md
└── templates/
    ├── base.html
    ├── login.html
    ├── admin_home.html
    ├── user_home.html
    ├── add_book.html
    ├── update_book.html
    ├── add_membership.html
    ├── book_search.html
    ├── book_issue.html
    ├── book_return.html
    ├── master_books.html
    ├── active_issues.html
    └── overdue_returns.html
