DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS memberships;
DROP TABLE IF EXISTS books;
DROP TABLE IF EXISTS issues;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'user'))
);

CREATE TABLE memberships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    membership_no TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    type TEXT NOT NULL, -- e.g. Regular, Premium
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    status TEXT NOT NULL -- Active / Inactive
);

CREATE TABLE books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,        -- e.g. SC(B/M)000001
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    category TEXT NOT NULL,           -- Science, Fiction, etc.
    item_type TEXT NOT NULL CHECK (item_type IN ('book','movie')),
    status TEXT NOT NULL,             -- Available / Issued / Maintenance
    cost REAL,
    procurement_date TEXT
);

CREATE TABLE issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    membership_id INTEGER NOT NULL,
    issue_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    fine REAL DEFAULT 0,
    fine_paid INTEGER DEFAULT 0,
    FOREIGN KEY (book_id) REFERENCES books(id),
    FOREIGN KEY (membership_id) REFERENCES memberships(id)
);
