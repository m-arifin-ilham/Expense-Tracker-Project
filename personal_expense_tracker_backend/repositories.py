# personal_expense_tracker_backend/repositories.py

from abc import ABC, abstractmethod
import sqlite3
from datetime import datetime  # Needed for timestamp updates

# --- Abstract Base Classes (Interfaces) ---


class CategoryRepository(ABC):
    def __init__(self, db_connection_func):
        self.get_db_connection = db_connection_func

    @abstractmethod
    def add_category(self, user_id, name):
        pass

    @abstractmethod
    def get_all_categories(self, user_id):
        pass

    @abstractmethod
    def find_category_by_id(self, category_id, user_id=None):
        pass

    @abstractmethod
    def find_category_by_name(self, name, user_id=None):
        pass

    @abstractmethod
    def update_category(self, category_id, user_id, name):
        pass

    @abstractmethod
    def delete_category(self, category_id, user_id):
        pass


class ExpenseRepository(ABC):
    def __init__(self, db_connection_func):
        self.get_db_connection = db_connection_func

    @abstractmethod
    def add_expense(self, user_id, amount, category_id, description, expense_date):
        pass

    @abstractmethod
    def get_all_expenses(self, user_id):
        pass

    @abstractmethod
    def find_expense_by_id(self, expense_id, user_id):
        pass

    @abstractmethod
    def update_expense(self, expense_id, user_id, update_fields: dict):
        pass

    @abstractmethod
    def delete_expense(self, expense_id, user_id):
        pass


class BudgetRepository(ABC):
    def __init__(self, db_connection_func):
        self.get_db_connection = db_connection_func

    @abstractmethod
    def add_or_update_budget(
        self, user_id, category_id, amount, start_date, end_date, period
    ):
        pass

    @abstractmethod
    def get_all_budgets(self, user_id):
        pass

    @abstractmethod
    def get_budget_by_id(self, budget_id, user_id):
        pass

    @abstractmethod
    def get_active_budget_for_category(self, user_id, category_id, current_date):
        pass


# --- Concrete Implementations (SQLite) ---


class SQLiteCategoryRepository(CategoryRepository):
    def add_category(self, user_id, name):
        conn = self.get_db_connection()
        try:
            cursor = conn.cursor()
            # The ON CONFLICT IGNORE means SQLite won't raise an error,
            # so we check rowcount to see if an insert actually happened.
            cursor.execute(
                "INSERT INTO categories (user_id, name) VALUES (?, ?)", (user_id, name)
            )
            conn.commit()

            if (
                cursor.rowcount == 0
            ):  # If no row was inserted, it means it was ignored due to conflict
                raise ValueError("Category name already exists for this user.")

            return cursor.lastrowid
        except (
            sqlite3.IntegrityError
        ):  # This might still catch other integrity errors, but not the IGNORE one
            conn.rollback()
            raise ValueError("Database integrity error (e.g., unexpected duplicate).")
        finally:
            conn.close()

    def get_all_categories(self, user_id):
        conn = self.get_db_connection()
        # Fetch global categories (user_id IS NULL) and user-specific categories
        categories = conn.execute(
            "SELECT * FROM categories WHERE user_id IS NULL OR user_id = ?", (user_id,)
        ).fetchall()
        conn.close()
        return [dict(c) for c in categories]

    def find_category_by_id(
        self, category_id, user_id=None
    ):  # Rev: In else, get only global-categories; Separate the admin get-all categories function from this one
        conn = self.get_db_connection()
        if user_id:
            # User can access their own categories or global ones
            category = conn.execute(
                "SELECT * FROM categories WHERE id = ? AND (user_id IS NULL OR user_id = ?)",
                (category_id, user_id),
            ).fetchone()
        else:
            # For internal use where user_id might not be passed (e.g., admin context)
            category = conn.execute(
                "SELECT * FROM categories WHERE id = ?", (category_id,)
            ).fetchone()
        conn.close()
        return dict(category) if category else None

    def find_category_by_name(
        self, name, user_id=None
    ):  # Rev: In else, get only global-categories; Separate the admin get-all categories function from this one
        conn = self.get_db_connection()
        if user_id:
            category = conn.execute(
                "SELECT * FROM categories WHERE name = ? AND (user_id IS NULL OR user_id = ?)",
                (name, user_id),
            ).fetchone()
        else:
            category = conn.execute(
                "SELECT * FROM categories WHERE name = ?", (name,)
            ).fetchone()
        conn.close()
        return dict(category) if category else None

    def update_category(
        self, category_id, user_id, name
    ):  # Rev: Only update user-generated category
        conn = self.get_db_connection()
        try:
            cursor = conn.cursor()
            # Only update if it's a global category or owned by the user
            cursor.execute(
                "UPDATE categories SET name = ? WHERE id = ? AND (user_id IS NULL OR user_id = ?)",
                (name, category_id, user_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise ValueError("Category not found or not authorized to update.")
            return self.find_category_by_id(category_id, user_id)
        except sqlite3.IntegrityError:
            conn.rollback()
            raise ValueError("Category name already exists for this user.")
        finally:
            conn.close()

    def delete_category(
        self, category_id, user_id
    ):  # Rev: Only delete user-generated category
        conn = self.get_db_connection()
        try:
            cursor = conn.cursor()
            # Only delete if it's a global category or owned by the user
            cursor.execute(
                "DELETE FROM categories WHERE id = ? AND (user_id IS NULL OR user_id = ?)",
                (category_id, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()


class SQLiteExpenseRepository(ExpenseRepository):
    def add_expense(self, user_id, amount, category_id, description, expense_date):
        conn = self.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO expenses (user_id, amount, category_id, description, expense_date) VALUES (?, ?, ?, ?, ?)",
                (user_id, amount, category_id, description, expense_date),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_all_expenses(self, user_id):
        conn = self.get_db_connection()
        # Fetch expenses only for the given user
        expenses = conn.execute(
            "SELECT * FROM expenses WHERE user_id = ? ORDER BY expense_date DESC, created_at DESC",
            (user_id,),
        ).fetchall()
        conn.close()
        return [dict(e) for e in expenses]

    def find_expense_by_id(self, expense_id, user_id):
        conn = self.get_db_connection()
        # Fetch expense only if it belongs to the given user
        expense = conn.execute(
            "SELECT * FROM expenses WHERE id = ? AND user_id = ?", (expense_id, user_id)
        ).fetchone()
        conn.close()
        return dict(expense) if expense else None

    def update_expense(self, expense_id, user_id, update_fields: dict):
        conn = self.get_db_connection()
        try:
            cursor = conn.cursor()

            # Dynamically build the SET clause for the SQL query
            set_clauses = []
            params = []

            for field, value in update_fields.items():
                # Ensure only allowed fields are updated to prevent SQL injection
                # and to match your table schema
                if field in ["amount", "category_id", "description", "expense_date"]:
                    set_clauses.append(f"{field} = ?")
                    params.append(value)

            if not set_clauses:  # No valid fields to update
                return False  # Or raise an error

            set_clauses.append(
                "created_at = CURRENT_TIMESTAMP"
            )  # Also update timestamp

            sql_query = f"UPDATE expenses SET {', '.join(set_clauses)} WHERE id = ? AND user_id = ?"
            params.extend([expense_id, user_id])

            cursor.execute(sql_query, params)
            conn.commit()

            if cursor.rowcount == 0:
                raise ValueError("Expense not found or not authorized to update.")
            return True  # Indicate success
        except sqlite3.IntegrityError:
            conn.rollback()
            raise ValueError("Database integrity error during update.")
        finally:
            conn.close()

    def delete_expense(self, expense_id, user_id):
        conn = self.get_db_connection()
        try:
            cursor = conn.cursor()
            # Only delete if it belongs to the given user
            cursor.execute(
                "DELETE FROM expenses WHERE id = ? AND user_id = ?",
                (expense_id, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()


class SQLiteBudgetRepository(BudgetRepository):
    def add_or_update_budget(
        self, user_id, category_id, amount, start_date, end_date, period
    ):
        conn = self.get_db_connection()
        try:
            cursor = conn.cursor()
            # ON CONFLICT REPLACE ensures that if a budget for the same user/category/period/dates exists, it's updated.
            cursor.execute(
                """
                INSERT INTO budgets (user_id, category_id, amount, start_date, end_date, period, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, category_id, start_date, end_date) DO UPDATE SET
                    amount = EXCLUDED.amount,
                    period = EXCLUDED.period,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, category_id, amount, start_date, end_date, period),
            )
            conn.commit()
            # Return the ID of the inserted/updated budget. This is tricky with ON CONFLICT REPLACE.
            # For simplicity, we'll just return True or fetch the budget again.
            # A more robust way would be to fetch the existing one if rowcount is 0.
            if cursor.rowcount == 0:  # Means it was an update, not an insert
                # Try to fetch the existing one
                budget = conn.execute(
                    "SELECT * FROM budgets WHERE user_id = ? AND category_id = ? AND start_date = ? AND end_date = ?",
                    (user_id, category_id, start_date, end_date),
                ).fetchone()
                return dict(budget)["id"] if budget else None
            return cursor.lastrowid
        finally:
            conn.close()

    def get_all_budgets(self, user_id):
        conn = self.get_db_connection()
        budgets = conn.execute(
            "SELECT * FROM budgets WHERE user_id = ? ORDER BY start_date DESC",
            (user_id,),
        ).fetchall()
        conn.close()
        return [dict(b) for b in budgets]

    def get_budget_by_id(self, budget_id, user_id):
        conn = self.get_db_connection()
        budget = conn.execute(
            "SELECT * FROM budgets WHERE id = ? AND user_id = ?", (budget_id, user_id)
        ).fetchone()
        conn.close()
        return dict(budget) if budget else None

    def get_active_budget_for_category(self, user_id, category_id, current_date):
        conn = self.get_db_connection()
        budget = conn.execute(
            """
            SELECT * FROM budgets
            WHERE user_id = ? AND category_id = ? AND start_date <= ? AND end_date >= ?
            ORDER BY created_at DESC LIMIT 1
            """,
            (user_id, category_id, current_date, current_date),
        ).fetchone()
        conn.close()
        return dict(budget) if budget else None
