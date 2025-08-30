# personal_expense_tracker_backend/app.py

from flask import Flask, request, jsonify, g
import os
from dotenv import load_dotenv
from flask_cors import CORS
import jwt  # For JWT verification
from datetime import datetime, timezone  # For JWT expiration check

# Import database initialization
from database import init_db, get_db_connection

# Import services and repositories
from services import (
    PredictionService,
    CategoryService,
    ExpenseService,
    BudgetService,
    FinancialInsightService,
    GamificationService,
)
from repositories import (
    SQLiteCategoryRepository,
    SQLiteExpenseRepository,
    SQLiteBudgetRepository,
)


# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend communication

# --- Configuration ---
FLASK_RUN_PORT = int(os.getenv("FLASK_RUN_PORT", 5002))
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
app.config["JWT_ALGORITHM"] = "HS256"  # Must match your User Management API

if not app.config["JWT_SECRET_KEY"]:
    raise RuntimeError("JWT_SECRET_KEY environment variable is not set in .env.")

# Initialize the database when the app starts
init_db()

# --- Initialize Repositories and Services (Dependency Injection) ---
# Repositories
category_repository = SQLiteCategoryRepository(get_db_connection)
expense_repository = SQLiteExpenseRepository(get_db_connection)
budget_repository = SQLiteBudgetRepository(get_db_connection)

# Services
prediction_service = PredictionService()  # No repo dependency for prediction
category_service = CategoryService(category_repository)
expense_service = ExpenseService(
    expense_repository, category_repository
)  # ExpenseService needs CategoryRepo
budget_service = BudgetService(
    budget_repository, category_repository, expense_repository
)
financial_insight_service = FinancialInsightService(expense_repository)
gamification_service = GamificationService(expense_repository, budget_repository)


# --- JWT Verification Decorator (Remains in app.py as it interacts with Flask context) ---
def jwt_required(f):
    def wrapper(*args, **kwargs):
        token = None
        if "Authorization" in request.headers:
            auth_header = request.headers["Authorization"]
            if auth_header.startswith("Bearer "):
                token = auth_header.split(" ")[1]

        if not token:
            return jsonify({"message": "Authorization Token is missing!"}), 401

        try:
            # Let PyJWT handle the expiration check automatically.
            # If the token is expired, it will automatically raise a jwt.ExpiredSignatureError.
            data = jwt.decode(
                token,
                app.config["JWT_SECRET_KEY"],
                algorithms=[app.config["JWT_ALGORITHM"]],
            )

            if data.get("type") != "access":
                return (
                    jsonify(
                        {"message": "Invalid token type. An Access Token is required."}
                    ),
                    401,
                )

            # If you want to manually check for expiration, uncomment the following lines
            # if datetime.now(timezone.utc).timestamp() > data['exp']:
            #     return jsonify({"message": "Token has expired!"}), 401

            g.user = data  # Store decoded user info in Flask's global 'g' object
        except jwt.ExpiredSignatureError:
            return jsonify({"message": "Token has expired!"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"message": "Token is invalid!"}), 401
        except Exception as e:
            return jsonify({"message": f"Token error: {str(e)}"}), 401

        return f(*args, **kwargs)

    wrapper.__name__ = f.__name__
    return wrapper


# Admin Required Decorator
def admin_required(f):
    @jwt_required
    def wrapper(*args, **kwargs):
        if not hasattr(g, "user") or g.user.get("role") != "admin":
            return jsonify({"message": "Admin privileges required!"}), 403
        return f(*args, **kwargs)

    wrapper.__name__ = f.__name__
    return wrapper


# --- API Endpoints ---


# Existing prediction endpoint
@app.route("/predict-category", methods=["POST"])
@jwt_required  # Requires authentication
def predict_category_endpoint():
    data = request.get_json()
    if not data or "description" not in data or not data["description"]:
        return jsonify({"message": "Description is required for prediction."}), 400
    description = data["description"]
    try:
        predicted_category = prediction_service.predict_category(description)
        return (
            jsonify(
                {"description": description, "predicted_category": predicted_category}
            ),
            200,
        )
    except Exception as e:
        return (
            jsonify({"message": "Error during category prediction", "error": str(e)}),
            500,
        )


# Categories Endpoints
@app.route("/categories", methods=["POST"])
@jwt_required  # Requires authentication
def create_category_endpoint():
    data = request.get_json()
    try:
        user_id = g.user["user_id"]
        name = data.get("name")
        # If user_id is None, it's a global category. Only admin can create global.
        if data.get("is_global") and g.user.get("role") != "admin":
            return (
                jsonify({"message": "Only admins can create global categories."}),
                403,
            )

        # Pass user_id=None if it's a global category created by admin
        category_user_id = user_id if not data.get("is_global") else None

        response = category_service.create_category(category_user_id, name)
        return jsonify(response), 201
    except ValueError as e:
        return jsonify({"message": str(e)}), (
            400 if "required" in str(e) or "invalid" in str(e) else 409
        )  # 409 for duplicate
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/categories", methods=["GET"])
@jwt_required  # Requires authentication
def get_all_categories_endpoint():
    try:
        user_id = g.user["user_id"]
        categories = category_service.get_all_categories(user_id)
        return jsonify(categories), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/categories/<int:category_id>", methods=["GET"])
@jwt_required
def get_category_endpoint(category_id):
    try:
        user_id = g.user["user_id"]
        category = category_service.get_category_by_id(category_id, user_id)
        return jsonify(category), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 404  # Not found or not authorized
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/categories/<int:category_id>", methods=["PUT"])
@jwt_required
def update_category_endpoint(category_id):
    data = request.get_json()
    try:
        user_id = g.user["user_id"]
        new_name = data.get("name")

        # Check if it's a global category and if the user is not admin
        existing_category = category_service.get_category_by_id(
            category_id, user_id=None
        )  # Get category without user filter
        if (
            existing_category
            and existing_category["user_id"] is None
            and g.user.get("role") != "admin"
        ):
            return (
                jsonify({"message": "Only admins can update global categories."}),
                403,
            )

        response = category_service.update_category(category_id, user_id, new_name)
        return jsonify(response), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), (
            400
            if "required" in str(e) or "invalid" in str(e)
            else 404 if "not found" in str(e) else 409
        )
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/categories/<int:category_id>", methods=["DELETE"])
@jwt_required
def delete_category_endpoint(category_id):
    try:
        user_id = g.user["user_id"]

        # Check if it's a global category and if the user is not admin
        existing_category = category_service.get_category_by_id(
            category_id, user_id=None
        )  # Get category without user filter
        if (
            existing_category
            and existing_category["user_id"] is None
            and g.user.get("role") != "admin"
        ):
            return (
                jsonify({"message": "Only admins can delete global categories."}),
                403,
            )

        response = category_service.delete_category(category_id, user_id)
        return jsonify(response), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 404
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


# Expenses Endpoints
@app.route("/expenses", methods=["POST"])
@jwt_required  # Requires authentication
def create_expense_endpoint():
    data = request.get_json()
    try:
        user_id = g.user["user_id"]
        amount = data.get("amount")
        category_id = data.get("category_id")
        description = data.get("description")
        expense_date = data.get("expense_date")
        response = expense_service.create_expense(
            user_id, amount, category_id, description, expense_date
        )
        return jsonify(response), 201
    except ValueError as e:
        return jsonify({"message": str(e)}), 400  # Bad request for validation errors
    except RuntimeError as e:
        return (
            jsonify({"message": str(e)}),
            500,
        )  # Internal server error for service failures
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/expenses", methods=["GET"])
@jwt_required  # Requires authentication
def get_all_expenses_endpoint():
    try:
        user_id = g.user["user_id"]
        expenses = expense_service.get_all_expenses(user_id)
        return jsonify(expenses), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/expenses/<int:expense_id>", methods=["GET"])
@jwt_required
def get_expense_endpoint(expense_id):
    try:
        user_id = g.user["user_id"]
        expense = expense_service.get_expense_by_id(expense_id, user_id)
        return jsonify(expense), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 404  # Not found or not authorized
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/expenses/<int:expense_id>", methods=["PUT", "PATCH"])
@jwt_required
def update_expense_endpoint(expense_id):
    data = request.get_json()
    try:
        user_id = g.user["user_id"]
        # The service layer will handle merging for PATCH, or full replacement for PUT
        response = expense_service.update_expense(expense_id, user_id, data)
        return jsonify(response), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), (
            400
            if "required" in str(e) or "invalid" in str(e)
            else 404 if "not found" in str(e) else 409
        )
    except RuntimeError as e:
        return jsonify({"message": str(e)}), 500
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/expenses/<int:expense_id>", methods=["DELETE"])
@jwt_required
def delete_expense_endpoint(expense_id):
    try:
        user_id = g.user["user_id"]
        response = expense_service.delete_expense(expense_id, user_id)
        return jsonify(response), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 404  # Not found or not authorized
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


# Anomaly Detection Endpoint
@app.route("/expenses/anomalies", methods=["GET"])
@jwt_required  # Protect this endpoint
def get_anomalies_endpoint():
    try:
        user_id = g.user["user_id"]
        anomalies = expense_service.get_anomalous_expenses(user_id)
        return jsonify(anomalies), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"message": str(e)}), 500
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


# Receipt OCR Integration Endpoint
@app.route("/upload-receipt", methods=["POST"])
@jwt_required  # Protect this endpoint
def upload_receipt_endpoint():
    try:
        user_id = g.user["user_id"]
        if not request.files:
            return jsonify({"message": "No file part in the request"}), 400

        if "receipt_image" not in request.files:
            return jsonify({"message": "No 'receipt_image' file provided"}), 400

        file = request.files["receipt_image"]
        if file.filename == "":
            return jsonify({"message": "No selected file"}), 400

        if file:
            # Pass the file storage object directly to the service
            response = expense_service.process_receipt_image(user_id, file)
            return jsonify(response), 200

        return (
            jsonify({"message": "No 'receipt_image' file provided"}),
            400,
        )  # Should be caught by earlier checks

    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"message": str(e)}), 500
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


# Budgets Endpoints
@app.route("/budgets", methods=["POST"])
@jwt_required
def create_or_update_budget_endpoint():
    data = request.get_json()
    try:
        user_id = g.user["user_id"]
        category_id = data.get("category_id")
        amount = data.get("amount")
        start_date = data.get("start_date")
        end_date = data.get("end_date")
        period = data.get("period")

        response = budget_service.add_or_update_budget(
            user_id, category_id, amount, start_date, end_date, period
        )
        return jsonify(response), 201  # 201 Created/Updated
    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/budgets", methods=["GET"])
@jwt_required
def get_all_budgets_endpoint():
    try:
        user_id = g.user["user_id"]
        budgets = budget_service.get_all_budgets(user_id)
        return jsonify(budgets), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/budgets/<int:budget_id>", methods=["GET"])
@jwt_required
def get_budget_endpoint(budget_id):
    try:
        user_id = g.user["user_id"]
        budget = budget_service.get_budget_by_id(budget_id, user_id)
        return jsonify(budget), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 404
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


# Budget Summary Endpoint
@app.route("/budgets/summary", methods=["GET"])
@jwt_required
def get_budget_summary_endpoint():
    try:
        user_id = g.user["user_id"]
        current_date_str = request.args.get(
            "date", datetime.now(timezone.utc).strftime("%Y-%m-%d")
        )
        summary = budget_service.get_budget_summary(user_id, current_date_str)
        return jsonify(summary), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


# Spending Forecast Endpoint
@app.route("/expenses/forecast", methods=["GET"])
@jwt_required
def get_spending_forecast_endpoint():
    try:
        user_id = g.user["user_id"]
        forecast = financial_insight_service.get_spending_forecast(user_id)
        return jsonify(forecast), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"message": str(e)}), 500
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


# Achievements Endpoint
@app.route("/achievements", methods=["GET"])
@jwt_required  # Protect this endpoint
def get_achievements_endpoint():
    try:
        user_id = g.user["user_id"]
        achievements = gamification_service.get_user_achievements(user_id)
        return jsonify(achievements), 200
    except ValueError as e:
        return jsonify({"message": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"message": str(e)}), 500
    except Exception as e:
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500


if __name__ == "__main__":
    # Initialize the database when app.py is run directly
    init_db()  # Ensure DB is initialized
    app.run(debug=True, port=FLASK_RUN_PORT)
