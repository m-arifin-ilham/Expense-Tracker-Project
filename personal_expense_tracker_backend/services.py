# personal_expense_tracker_backend/services.py

# For now, we'll use dummy data. Later, this will load a real ML model.
import joblib
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import nltk
from datetime import (
    datetime,
    timezone,
    timedelta,
)  # For date validation and date calculation
import re  # For email regex validation (if re-using user service logic)
import numpy as np
import pandas as pd
import io  # For handling file streams

# Import repository ABCs
from repositories import CategoryRepository, ExpenseRepository, BudgetRepository

# Download NLTK stopwords if not already downloaded
try:
    stopwords.words("english")
except LookupError:
    nltk.download("punkt")
    nltk.download("stopwords")


class PredictionService:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.categories = [
            "Food",
            "Transport",
            "Utilities",
            "Entertainment",
            "Shopping",
            "Other",
        ]
        self._load_or_train_model()

    def _preprocess_text(self, text):
        """Basic text preprocessing: lowercase, remove stopwords."""
        text = text.lower()
        tokens = word_tokenize(text)
        stop_words = set(stopwords.words("english"))
        filtered_tokens = [
            word for word in tokens if word.isalnum() and word not in stop_words
        ]
        return " ".join(filtered_tokens)

    def _load_or_train_model(self):
        """
        Loads a pre-trained model or trains a dummy one if not found.
        In a real app, you'd train this with real data and save it.
        """
        model_path = "ml_model/category_model.joblib"
        vectorizer_path = "ml_model/vectorizer.joblib"

        if os.path.exists(model_path) and os.path.exists(vectorizer_path):
            print("Loading pre-trained ML model...")
            self.model = joblib.load(model_path)
            self.vectorizer = joblib.load(vectorizer_path)
        else:
            print("Training dummy ML model (for first run or if not found)...")
            # Create a dummy dataset for initial training
            descriptions = [
                "coffee shop",
                "restaurant bill",
                "groceries",
                "supermarket",
                "bus ticket",
                "gasoline",
                "taxi fare",
                "train ride",
                "electricity bill",
                "water bill",
                "internet subscription",
                "movie tickets",
                "concert",
                "video game",
                "netflix",
                "new clothes",
                "shoes",
                "electronics store",
                "book purchase",
                "misc item",
                "random expense",
                "cash withdrawal",
            ]
            categories_data = [
                "Food",
                "Food",
                "Food",
                "Food",
                "Transport",
                "Transport",
                "Transport",
                "Transport",
                "Utilities",
                "Utilities",
                "Utilities",
                "Entertainment",
                "Entertainment",
                "Entertainment",
                "Entertainment",
                "Shopping",
                "Shopping",
                "Shopping",
                "Shopping",
                "Other",
                "Other",
                "Other",
            ]

            processed_descriptions = [self._preprocess_text(d) for d in descriptions]

            self.vectorizer = TfidfVectorizer()
            X = self.vectorizer.fit_transform(processed_descriptions)

            self.model = LogisticRegression(max_iter=1000)  # Use Logistic Regression
            self.model.fit(X, categories_data)

            # Save the dummy model and vectorizer
            os.makedirs("ml_model", exist_ok=True)
            joblib.dump(self.model, model_path)
            joblib.dump(self.vectorizer, vectorizer_path)
            print("Dummy ML model trained and saved.")

    def predict_category(self, description: str) -> str:
        """
        Predicts the category of an expense description using the loaded ML model.
        """
        if not self.model or not self.vectorizer:
            raise RuntimeError("ML model not loaded or trained.")

        processed_description = self._preprocess_text(description)
        # Transform the new description using the *trained* vectorizer
        X_new = self.vectorizer.transform([processed_description])

        predicted = self.model.predict(X_new)[0]
        return predicted


class CategoryService:  # For admin and user (Not user-filtered already)
    def __init__(self, category_repo: CategoryRepository):
        self.category_repo = category_repo
        # Add some default global categories if they don't exist
        self._add_default_categories()

    def _add_default_categories(self):
        """
        Adds common categories that are not user-specific, but only if they don't already exist.
        """
        # Check if any global categories already exist
        existing_global_categories = self.category_repo.get_all_categories(user_id=None)
        if any(cat["user_id"] is None for cat in existing_global_categories):
            print("Default global categories already exist. Skipping creation.")
            return  # Exit if global categories are found

        print("Adding default global categories...")
        default_categories = [
            "Food",
            "Transport",
            "Utilities",
            "Entertainment",
            "Shopping",
            "Housing",
            "Health",
            "Education",
            "Salary",
            "Gift",
            "Other",
        ]
        for cat_name in default_categories:
            try:
                # user_id=None indicates a global category
                self.category_repo.add_category(user_id=None, name=cat_name)
            except ValueError:
                # Category already exists (ON CONFLICT IGNORE handles this at DB level)
                pass

    def create_category(self, user_id, name):
        if not name or not isinstance(name, str) or len(name.strip()) == 0:
            raise ValueError(
                "Category name is required and must be a non-empty string."
            )
        try:
            category_id = self.category_repo.add_category(user_id, name.strip())
            return {"message": "Category created successfully", "id": category_id}
        except ValueError as e:
            raise ValueError(str(e))  # Re-raise duplicate name error

    def get_all_categories(self, user_id):
        categories = self.category_repo.get_all_categories(user_id)
        return categories

    def get_category_by_id(self, category_id, user_id):
        category = self.category_repo.find_category_by_id(category_id, user_id)
        if not category:
            raise ValueError("Category not found or not authorized.")
        return category

    def update_category(self, category_id, user_id, new_name):
        if not new_name or not isinstance(new_name, str) or len(new_name.strip()) == 0:
            raise ValueError(
                "New category name is required and must be a non-empty string."
            )

        # Authorization check
        existing_category = self.category_repo.find_category_by_id(
            category_id
        )  # Find without user_id first
        if not existing_category:
            raise ValueError("Category not found.")

        # A user can only update their own categories (user_id matches).
        # For simplicity, we'll allow admin to update global, but not regular users.
        # This service method assumes user_id is the authenticated user.
        if (
            existing_category["user_id"] is not None
            and existing_category["user_id"] != user_id
        ):
            raise ValueError("Not authorized to update this category.")

        # If it's a global category (user_id is NULL), only an admin should update it.
        # This check should ideally be done in the API layer based on user role.
        if existing_category["user_id"] is None:  # It's a global category
            pass  # The repo's WHERE clause will effectively block this for non-admins

        try:
            updated_category = self.category_repo.update_category(
                category_id, user_id, new_name.strip()
            )
            return {
                "message": "Category updated successfully",
                "category": updated_category,
            }
        except ValueError as e:
            raise ValueError(
                str(e)
            )  # Re-raise duplicate name error or "not found/authorized"
        except Exception as e:
            raise RuntimeError(f"Failed to update category: {str(e)}")

    def delete_category(self, category_id, user_id):
        # Authorization check
        existing_category = self.category_repo.find_category_by_id(
            category_id
        )  # Find without user_id first
        if not existing_category:
            raise ValueError("Category not found.")

        if (
            existing_category["user_id"] is not None
            and existing_category["user_id"] != user_id
        ):
            raise ValueError("Not authorized to delete this category.")

        # If it's a global category, only an admin should delete it.
        if existing_category["user_id"] is None:
            # This check should ideally be done in the API layer based on user role.
            # For now, we'll let the repository handle the SQL WHERE clause which will prevent it.
            pass

        success = self.category_repo.delete_category(category_id, user_id)
        if not success:
            raise ValueError("Category not found or not authorized to delete.")
        return {"message": "Category deleted successfully"}


class ExpenseService:  # Already user-filtered (safe)
    def __init__(
        self, expense_repo: ExpenseRepository, category_repo: CategoryRepository
    ):
        self.expense_repo = expense_repo
        self.category_repo = category_repo

    def create_expense(self, user_id, amount, category_id, description, expense_date):
        # --- Validation ---
        if not user_id:
            raise ValueError("User ID is required for expense creation.")
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("Amount must be a positive number.")
        if not isinstance(category_id, int) or category_id <= 0:
            raise ValueError("Category ID must be a positive integer.")
        if expense_date:
            try:
                datetime.strptime(expense_date, "%Y-%m-%d")
            except ValueError:
                raise ValueError("Expense date must be in YYYY-MM-DD format.")
        else:
            expense_date = datetime.now(timezone.utc).strftime(
                "%Y-%m-%d"
            )  # Default to today

        # Check if category exists and belongs to user or is global
        category = self.category_repo.find_category_by_id(category_id, user_id)
        if not category:
            raise ValueError("Category not found or not authorized for this user.")

        try:
            expense_id = self.expense_repo.add_expense(
                user_id, amount, category_id, description, expense_date
            )
            return {"message": "Expense created successfully", "id": expense_id}
        except Exception as e:
            raise RuntimeError(f"Failed to create expense: {str(e)}")

    def get_all_expenses(self, user_id):
        if not user_id:
            raise ValueError("User ID is required to fetch expenses.")
        expenses = self.expense_repo.get_all_expenses(user_id)
        return expenses

    def get_expense_by_id(self, expense_id, user_id):
        if not expense_id or not isinstance(expense_id, int) or expense_id <= 0:
            raise ValueError("Expense ID must be a positive integer.")
        if not user_id:
            raise ValueError("User ID is required to fetch expense.")
        expense = self.expense_repo.find_expense_by_id(expense_id, user_id)
        if not expense:
            raise ValueError("Expense not found or not authorized.")
        return expense

    def update_expense(self, expense_id, user_id, update_data: dict):
        if not expense_id or not isinstance(expense_id, int) or expense_id <= 0:
            raise ValueError("Expense ID must be a positive integer.")
        if not user_id:
            raise ValueError("User ID is required for expense update.")
        if not update_data:
            raise ValueError("No update data provided.")

        # Fetch existing expense to merge data
        existing_expense = self.expense_repo.find_expense_by_id(expense_id, user_id)
        if not existing_expense:
            raise ValueError("Expense not found or not authorized.")

        # Merge update_data with existing data
        # Ensure only allowed fields are considered for update
        merged_data = {
            "amount": update_data.get("amount", existing_expense["amount"]),
            "category_id": update_data.get(
                "category_id", existing_expense["category_id"]
            ),
            "description": update_data.get(
                "description", existing_expense["description"]
            ),
            "expense_date": update_data.get(
                "expense_date", existing_expense["expense_date"]
            ),
        }

        # --- Validation for merged data ---
        if (
            not isinstance(merged_data["amount"], (int, float))
            or merged_data["amount"] <= 0
        ):
            raise ValueError("Amount must be a positive number.")
        if (
            not isinstance(merged_data["category_id"], int)
            or merged_data["category_id"] <= 0
        ):
            raise ValueError("Category ID must be a positive integer.")
        if merged_data["expense_date"]:
            try:
                datetime.strptime(merged_data["expense_date"], "%Y-%m-%d")
            except ValueError:
                raise ValueError("Expense date must be in YYYY-MM-DD format.")
        else:  # If date is updated to empty, default to today
            merged_data["expense_date"] = datetime.now(timezone.utc).strftime(
                "%Y-%m-%d"
            )

        # Check if category exists and belongs to user or is global (for the final category_id)
        category = self.category_repo.find_category_by_id(
            merged_data["category_id"], user_id
        )
        if not category:
            raise ValueError("Category not found or not authorized for this user.")

        try:
            # Pass the merged and validated fields to the repository
            self.expense_repo.update_expense(
                expense_id, user_id, update_fields=merged_data
            )
            # Return the updated expense data
            updated_expense = self.expense_repo.find_expense_by_id(expense_id, user_id)
            return {
                "message": "Expense updated successfully",
                "expense": updated_expense,
            }
        except ValueError as e:
            raise ValueError(str(e))
        except Exception as e:
            raise RuntimeError(f"Failed to update expense: {str(e)}")

    def delete_expense(self, expense_id, user_id):
        if not expense_id or not isinstance(expense_id, int) or expense_id <= 0:
            raise ValueError("Expense ID must be a positive integer.")
        if not user_id:
            raise ValueError("User ID is required to delete expense.")

        success = self.expense_repo.delete_expense(expense_id, user_id)
        if not success:
            raise ValueError("Expense not found or not authorized to delete.")
        return {"message": "Expense deleted successfully"}

    # Anomaly Detection Method
    def get_anomalous_expenses(self, user_id):
        if not user_id:
            raise ValueError("User ID is required for anomaly detection.")

        expenses = self.expense_repo.get_all_expenses(user_id)
        if (
            not expenses or len(expenses) < 5
        ):  # Need a minimum number of expenses to detect anomalies
            return []  # Not enough data for meaningful anomaly detection

        # Convert to DataFrame for easier numerical analysis
        df = pd.DataFrame(expenses)
        df["amount"] = pd.to_numeric(df["amount"])  # Ensure amount is numeric

        # Calculate IQR for anomaly detection
        Q1 = df["amount"].quantile(0.25)
        Q3 = df["amount"].quantile(0.75)
        IQR = Q3 - Q1

        # Define anomaly bounds
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR

        # Identify anomalies
        anomalies_df = df[(df["amount"] < lower_bound) | (df["amount"] > upper_bound)]

        # Return anomalies as a list of dictionaries
        return anomalies_df.to_dict(orient="records")

    # Receipt OCR Integration Method
    def process_receipt_image(self, user_id, image_file):
        """
        Processes an uploaded receipt image to conceptually extract expense details.
        For a demo, this will return mock data. In production, it would use a real OCR library/API.
        """
        if not user_id:
            raise ValueError("User ID is required for receipt processing.")
        if not image_file:
            raise ValueError("No image file provided.")

        # --- Conceptual OCR Logic ---
        # In a real scenario, you would:
        # 1. Save the image temporarily or upload to cloud storage.
        # 2. Use an OCR library (e.g., Tesseract via pytesseract which 30-100 MB engine needs to be installed) or a cloud OCR API (Google Vision, AWS Textract).
        # 3. Parse the OCR output to extract amount, description, date, etc.

        # For this portfolio project, we'll simulate the extraction.
        # We can read a small part of the file to confirm it's a file, but not process content.
        # image_content = image_file.read() # If you needed to read the content

        # Simulate extracted data
        # This mock data is designed to be plausible for a receipt
        extracted_text = (
            "Coffee Shop\nLatte $4.50\nTax $0.25\nTotal $4.75\nDate: 2025-08-25"
        )
        extracted_amount = 4.75
        extracted_date = "2025-08-25"
        extracted_description = "Coffee Shop Purchase"

        # You could also try to predict category based on the extracted text here
        # E.g., predicted_category = self.prediction_service.predict_category(extracted_description)

        return {
            "message": "Receipt processed successfully (conceptual OCR).",
            "extracted_text": extracted_text,
            "extracted_amount": extracted_amount,
            "extracted_date": extracted_date,
            "extracted_description": extracted_description,
        }


# BudgetService
class BudgetService:
    def __init__(
        self,
        budget_repo: BudgetRepository,
        category_repo: CategoryRepository,
        expense_repo: ExpenseRepository,
    ):
        self.budget_repo = budget_repo
        self.category_repo = category_repo
        self.expense_repo = expense_repo  # Needed for budget summary

    def add_or_update_budget(
        self, user_id, category_id, amount, start_date_str, end_date_str, period
    ):
        if not user_id:
            raise ValueError("User ID is required for budget.")
        if not isinstance(category_id, int) or category_id <= 0:
            raise ValueError("Category ID must be a positive integer.")
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("Amount must be a positive number.")
        if not start_date_str or not end_date_str:
            raise ValueError("Start and End dates are required.")
        if period not in ["daily", "weekly", "monthly", "yearly"]:
            raise ValueError("Invalid budget period.")

        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Dates must be in YYYY-MM-DD format.")

        if start_date >= end_date:
            raise ValueError("Start date must be before end date.")

        # Verify category exists and is accessible by user
        category = self.category_repo.find_category_by_id(category_id, user_id)
        if not category:
            raise ValueError("Category not found or not authorized.")

        budget_id = self.budget_repo.add_or_update_budget(
            user_id, category_id, amount, start_date_str, end_date_str, period
        )
        return {"message": "Budget created/updated successfully", "id": budget_id}

    def get_all_budgets(self, user_id):
        if not user_id:
            raise ValueError("User ID is required to fetch budgets.")
        budgets = self.budget_repo.get_all_budgets(user_id)
        return budgets

    def get_budget_summary(self, user_id, current_date_str=None):
        if not user_id:
            raise ValueError("User ID is required for budget summary.")

        current_date = (
            datetime.strptime(current_date_str, "%Y-%m-%d")
            if current_date_str
            else datetime.now(timezone.utc)
        )
        current_date_str = current_date.strftime("%Y-%m-%d")

        all_budgets = self.budget_repo.get_all_budgets(user_id)
        all_expenses = self.expense_repo.get_all_expenses(user_id)

        summary = []
        for budget in all_budgets:
            if (
                budget["start_date"] <= current_date_str
                and budget["end_date"] >= current_date_str
            ):
                # Calculate actual spent for this budget's period and category
                actual_spent = sum(
                    exp["amount"]
                    for exp in all_expenses
                    if exp["category_id"] == budget["category_id"]
                    and exp["expense_date"] >= budget["start_date"]
                    and exp["expense_date"] <= budget["end_date"]
                )

                category = self.category_repo.find_category_by_id(
                    budget["category_id"], user_id
                )
                category_name = category["name"] if category else "Unknown Category"

                status = "Under Budget"
                if actual_spent > budget["amount"]:
                    status = "Over Budget"
                elif actual_spent == budget["amount"]:
                    status = "On Budget"

                summary.append(
                    {
                        "budget_id": budget["id"],
                        "category_id": budget["category_id"],
                        "category_name": category_name,
                        "budgeted_amount": budget["amount"],
                        "actual_spent": actual_spent,
                        "remaining_budget": budget["amount"] - actual_spent,
                        "status": status,
                        "period": budget["period"],
                        "start_date": budget["start_date"],
                        "end_date": budget["end_date"],
                    }
                )
        return summary


# FinancialInsightService for Forecasting
class FinancialInsightService:
    def __init__(self, expense_repo: ExpenseRepository):
        self.expense_repo = expense_repo

    def get_spending_forecast(self, user_id, days_to_forecast=30):
        if not user_id:
            raise ValueError("User ID is required for forecast.")

        expenses = self.expense_repo.get_all_expenses(user_id)
        if (
            not expenses or len(expenses) < 10
        ):  # Need sufficient data for a meaningful forecast
            return {
                "message": "Not enough expense data for a reliable forecast.",
                "forecast_amount_next_30_days": 0.0,
                "average_daily_spend": 0.0,
            }

        df = pd.DataFrame(expenses)
        df["amount"] = pd.to_numeric(df["amount"])
        df["expense_date"] = pd.to_datetime(df["expense_date"])

        # Calculate average daily spend over the last 30 days (or all data if less)
        recent_expenses_df = df[
            df["expense_date"] >= (datetime.now() - timedelta(days=30))
        ]

        if recent_expenses_df.empty:
            average_daily_spend = df["amount"].mean()  # Fallback to overall average
        else:
            # Group by date and calculate daily total
            daily_spend = recent_expenses_df.groupby(
                recent_expenses_df["expense_date"].dt.date
            )["amount"].sum()
            average_daily_spend = daily_spend.mean()

        forecast_amount_next_x_days = average_daily_spend * days_to_forecast

        return {
            "average_daily_spend": round(average_daily_spend, 2),
            "forecast_amount_next_30_days": round(forecast_amount_next_x_days, 2),
            "forecast_period_days": days_to_forecast,
            "message": "Forecast based on average daily spend.",
        }


# GamificationService
class GamificationService:
    def __init__(self, expense_repo: ExpenseRepository, budget_repo: BudgetRepository):
        self.expense_repo = expense_repo
        self.budget_repo = budget_repo

    def get_user_achievements(self, user_id):
        if not user_id:
            raise ValueError("User ID is required to fetch achievements.")

        all_expenses = self.expense_repo.get_all_expenses(user_id)
        all_budgets = self.budget_repo.get_all_budgets(user_id)

        achievements = []

        # Achievement 1: First Expense Logged
        if len(all_expenses) >= 1:
            achievements.append(
                {
                    "name": "First Expense Logged",
                    "description": "You recorded your very first expense!",
                }
            )

        # Achievement 2: Logged 10 Expenses
        if len(all_expenses) >= 10:
            achievements.append(
                {
                    "name": "Logged 10 Expenses",
                    "description": "You've consistently tracked your spending!",
                }
            )

        # Achievement 3: Logged 50 Expenses
        if len(all_expenses) >= 50:
            achievements.append(
                {
                    "name": "Logged 50 Expenses",
                    "description": "You're a seasoned expense tracker!",
                }
            )

        # Achievement 4: Stayed Under Budget for a Month (Conceptual/Simple Check)
        # This is a simplified check. A real implementation would need more robust budget tracking.
        if all_budgets:
            for budget in all_budgets:
                if budget["period"] == "monthly":
                    # Check if actual spent for that month is <= budgeted amount
                    # This requires more complex logic to get actual_spent for *that specific budget period*
                    # For now, let's assume a simple check if any budget exists and user has expenses
                    # A more accurate check would involve:
                    # 1. Getting summary for that budget's period
                    # 2. Checking if status is "Under Budget"
                    # For the test, we'll rely on the budget summary test's logic.
                    # For now, if a budget exists and user has expenses, we can conceptually award.
                    # Let's make it simpler for this demo achievement:
                    if (
                        len(all_expenses) > 0 and budget["amount"] > 0
                    ):  # User has expenses and a budget
                        # This is a placeholder. A real check would compare actual vs budget.
                        # For now, we'll just award if a budget exists and some expenses are logged.
                        achievements.append(
                            {
                                "name": "Budget Conscious",
                                "description": "You've set a budget (and hopefully stuck to it!)",
                            }
                        )
                        break  # Only need to award once

        # Achievement 5: Identified First Anomaly (Conceptual)
        # This would require calling the anomaly detection service and checking if it returned any.
        # For now, we'll assume if anomaly detection is implemented, this is achievable.
        # if self.expense_service.get_anomalous_expenses(user_id): # Would need ExpenseService injected
        #     achievements.append({"name": "Anomaly Spotter", "description": "You've identified an unusual expense!"})

        return achievements
