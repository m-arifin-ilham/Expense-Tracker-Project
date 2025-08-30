# personal_expense_tracker_backend/database.py

import sqlite3
from datetime import datetime

DATABASE_NAME = "expenses.db"


def get_db_connection():
    """Establishes a connection to the SQLite database for expenses."""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row  # Allows accessing rows as dictionaries
    return conn


def init_db():
    """Initializes the database schema for expense records and categories."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Categories table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, -- Nullable for global categories, or NOT NULL for user-specific
            name TEXT NOT NULL,
            UNIQUE(user_id, name) ON CONFLICT IGNORE -- User-specific unique category name
        )
    """
    )

    # Expenses table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, -- User who recorded the expense (from auth)
            amount REAL NOT NULL,
            category_id INTEGER NOT NULL, -- Foreign key to categories table
            description TEXT,
            expense_date TEXT NOT NULL, -- Stored as YYYY-MM-DD
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE CASCADE
        )
    """
    )

    # Budgets table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            period TEXT NOT NULL, -- e.g., 'monthly', 'weekly'
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, category_id, start_date, end_date) ON CONFLICT REPLACE, -- Only one budget per user/category/period
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE CASCADE
        )
    """
    )
    conn.commit()
    conn.close()
    print("Expense Tracker database initialized or already exists.")


if __name__ == "__main__":
    # This block runs only when database.py is executed directly
    init_db()
    print("Database setup complete.")
