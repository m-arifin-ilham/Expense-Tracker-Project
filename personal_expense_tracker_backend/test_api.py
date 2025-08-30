# personal_expense_tracker_backend/test_api.py

import requests
import json
import os
from dotenv import load_dotenv
import time  # For testing token expiration (optional)
from datetime import datetime, timezone, timedelta  # for generating test dates

# Load environment variables
load_dotenv()

# --- Configuration ---
# Use the port defined in your .env file for the Expense Tracker API
EXPENSE_TRACKER_API_BASE_URL = f"http://127.0.0.1:{os.getenv('FLASK_RUN_PORT', 5002)}"
# User Management API runs on a different port (usually 5000)
USER_MANAGEMENT_API_URL = "http://127.0.0.1:5000"
DATABASE_NAME = "expenses.db"

# Test User Credentials (from your User Management API)
TEST_REGULAR_USER_CREDENTIALS = {
    "username_or_email": "regularuser",  # Put in your regular user account from your User Management API
    "password": "regular_password_123",
}
TEST_ADMIN_USER_CREDENTIALS = {
    "username_or_email": "admin",  # Put in your admin user account from your User Management API
    "password": "admin_password_123",
}

# --- Global Variables for Tokens and User IDs ---
regular_access_token = ""
regular_refresh_token = ""
regular_user_id = 0

admin_access_token = ""
admin_refresh_token = ""
admin_user_id = 0


# --- Helper Functions ---
def print_status(message, response):
    """Prints the status code and response for an API call."""
    print(f"\n--- {message} ---")
    print(f"Status Code: {response.status_code}")
    try:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except json.JSONDecodeError:
        print(f"Response: {response.text}")


def make_request(method, base_url, endpoint, data=None, files=None, token=None):
    """A helper function to make API requests with optional authentication and file uploads."""
    # If files are being sent, requests library will set Content-Type automatically for multipart/form-data
    # Otherwise, ensure it's application/json for data payloads
    headers = {}
    if not files:
        headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    url = f"{base_url}{endpoint}"

    if method == "POST":
        return requests.post(url, json=data, files=files, headers=headers)
    elif method == "GET":
        return requests.get(url, params=data, headers=headers)
    elif method == "PUT":
        return requests.put(url, json=data, headers=headers)
    elif method == "DELETE":
        return requests.delete(url, headers=headers)
    elif method == "PATCH":
        return requests.patch(url, json=data, headers=headers)


# --- Authentication Flow ---
def login_user_and_get_tokens(credentials, is_admin=False):
    """Logs into the User Management API and stores tokens."""
    global regular_access_token, regular_refresh_token, regular_user_id
    global admin_access_token, admin_refresh_token, admin_user_id

    print(
        f"\n--- Logging into User Management API as {'Admin' if is_admin else 'Regular User'} ---"
    )
    response = make_request("POST", USER_MANAGEMENT_API_URL, "/login", credentials)
    print_status("User Management Login", response)
    if response.status_code == 200:
        if is_admin:
            admin_access_token = response.json()["access_token"]
            admin_refresh_token = response.json()["refresh_token"]
            admin_user_id = response.json()["user_id"]
        else:
            regular_access_token = response.json()["access_token"]
            regular_refresh_token = response.json()["refresh_token"]
            regular_user_id = response.json()["user_id"]
        print("Tokens obtained successfully.")
        return True
    else:
        print(
            f"Failed to log in as {'Admin' if is_admin else 'Regular User'}. Please check credentials and ensure User Management API is running."
        )
        return False


def logout_user(token_to_revoke, is_admin=False):
    """Logs out of the User Management API by revoking the refresh token."""
    global regular_access_token, regular_refresh_token, admin_access_token, admin_refresh_token

    current_access_token = admin_access_token if is_admin else regular_access_token
    current_refresh_token = admin_refresh_token if is_admin else regular_refresh_token

    if not current_access_token or not current_refresh_token:
        print(
            f"\n--- Skipping Logout: No tokens for {'Admin' if is_admin else 'Regular User'} to revoke ---"
        )
        return

    print(
        f"\n--- Logging out of User Management API as {'Admin' if is_admin else 'Regular User'} ---"
    )
    response = make_request(
        "POST",
        USER_MANAGEMENT_API_URL,
        "/logout",
        {"refresh_token": token_to_revoke},
        token=current_access_token,
    )
    print_status("User Management Logout", response)
    if response.status_code == 200:
        print("Logout successful. Tokens revoked.")
    else:
        print("Logout failed or tokens already invalid/revoked.")

    if is_admin:
        admin_access_token = ""
        admin_refresh_token = ""
    else:
        regular_access_token = ""
        regular_refresh_token = ""


# --- Main Test Execution ---
def run_tests():
    global regular_access_token, regular_refresh_token, regular_user_id
    global admin_access_token, admin_refresh_token, admin_user_id

    print("--- Starting Personal Expense Tracker API Tests ---")
    print(f"API Base URL: {EXPENSE_TRACKER_API_BASE_URL}")

    try:
        # 1. Log in to User Management API to get tokens for both regular and admin users
        if not login_user_and_get_tokens(TEST_REGULAR_USER_CREDENTIALS, is_admin=False):
            return
        if not login_user_and_get_tokens(TEST_ADMIN_USER_CREDENTIALS, is_admin=True):
            return

        # 2. Test ML Prediction (Authenticated)
        print("\n\n#################################################")
        print("#  TESTS FOR ML PREDICTION (AUTHENTICATED)  #")
        print("#################################################")

        print(
            "\nTest 1.1: Requesting category prediction for 'coffee shop' (authenticated)..."
        )
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/predict-category",
            {"description": "coffee shop"},
            token=regular_access_token,
        )
        print_status("Predict Category (Valid & Authenticated)", response)
        assert response.status_code == 200
        assert "predicted_category" in response.json()
        assert response.json()["predicted_category"] is not None

        print(
            "\nTest 1.2: Requesting category prediction for empty description (authenticated)..."
        )
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/predict-category",
            {"description": ""},
            token=regular_access_token,
        )
        print_status("Predict Category (Empty Description & Authenticated)", response)
        assert response.status_code == 400
        assert "message" in response.json()
        assert "Description is required" in response.json()["message"]

        # 3. Test Category CRUD (Authenticated)
        print("\n\n#########################################")
        print("#  TESTS FOR CATEGORY CRUD (AUTHENTICATED)  #")
        print("#########################################")

        # Test 2.1: Create a new category by regular user
        print("\nTest 2.1: Creating a new category 'My Custom Food' by regular user...")
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/categories",
            {"name": "My Custom Food"},
            token=regular_access_token,
        )
        print_status("Create Category (My Custom Food)", response)
        assert response.status_code == 201
        assert "id" in response.json()
        my_custom_food_category_id = response.json()["id"]

        print(
            "\nTest 2.2: Creating another category 'My Custom Transport' by regular user..."
        )
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/categories",
            {"name": "My Custom Transport"},
            token=regular_access_token,
        )
        print_status("Create Category (My Custom Transport)", response)
        assert response.status_code == 201
        my_custom_transport_category_id = response.json()["id"]

        print(
            "\nTest 2.3: Creating another category 'My Custom Utilities' (authenticated)..."
        )
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/categories",
            {"name": "My Custom Utilities"},
            token=regular_access_token,
        )
        print_status("Create Category (My Custom Utilities)", response)
        assert response.status_code == 201
        my_custom_utilities_category_id = response.json()["id"]

        print(
            "\nTest 2.4: Attempt to create duplicate category 'My Custom Food' by regular user (should fail)..."
        )
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/categories",
            {"name": "My Custom Food"},
            token=regular_access_token,
        )
        print_status("Create Category (Duplicate)", response)
        assert response.status_code == 409  # Conflict

        print(
            "\nTest 2.5: Get all categories by regular user (should include global and user-specific)..."
        )
        response = make_request(
            "GET",
            EXPENSE_TRACKER_API_BASE_URL,
            "/categories",
            token=regular_access_token,
        )
        print_status("Get All Categories (Regular User)", response)
        assert response.status_code == 200
        # Expected: 11 global default categories + 3 user-specific categories = 14
        assert len(response.json()) == 14

        # Test 2.6: Update a user-specific category by regular user
        print("\nTest 2.6: Updating 'My Custom Food' to 'Groceries' by regular user...")
        update_payload = {"name": "Groceries"}
        response = make_request(
            "PUT",
            EXPENSE_TRACKER_API_BASE_URL,
            f"/categories/{my_custom_food_category_id}",
            update_payload,
            token=regular_access_token,
        )
        print_status("Update Category (User-specific)", response)
        assert response.status_code == 200
        assert response.json()["category"]["name"] == "Groceries"

        # Test 2.7: Delete a user-specific category by regular user
        print("\nTest 2.7: Deleting 'My Custom Utilities' by regular user...")
        response = make_request(
            "DELETE",
            EXPENSE_TRACKER_API_BASE_URL,
            f"/categories/{my_custom_utilities_category_id}",
            token=regular_access_token,
        )
        print_status("Delete Category (User-specific)", response)
        assert response.status_code == 200
        assert response.json()["message"] == "Category deleted successfully"

        print(
            "\nTest 2.8: Get all categories by regular user after deletion (should be 13 left)..."
        )
        response = make_request(
            "GET",
            EXPENSE_TRACKER_API_BASE_URL,
            "/categories",
            token=regular_access_token,
        )
        print_status("Get All Categories After Deletion (Regular User)", response)
        assert response.status_code == 200
        assert len(response.json()) == 13  # 11 default + 2 user-specific (Groceries)

        # --- PERMISSION TESTS FOR CATEGORIES ---

        # Test 2.9: Attempt to update a GLOBAL category by regular user (should fail)
        print(
            "\nTest 2.9: Attempting to update a GLOBAL category by regular user (should fail)..."
        )
        global_category_id = None
        all_cats = make_request(
            "GET",
            EXPENSE_TRACKER_API_BASE_URL,
            "/categories",
            token=regular_access_token,
        ).json()
        for cat in all_cats:
            if (
                cat["name"] == "Utilities"
            ):  # Assuming 'Utilities' is a default global category
                global_category_id = cat["id"]
                break
        assert global_category_id is not None  # Ensure we found it

        response = make_request(
            "PUT",
            EXPENSE_TRACKER_API_BASE_URL,
            f"/categories/{global_category_id}",
            {"name": "New Global Name"},
            token=regular_access_token,
        )
        print_status("Update GLOBAL Category (Regular User)", response)
        assert response.status_code == 403  # Forbidden
        assert (
            "only admins can update global categories"
            in response.json()["message"].lower()
        )

        # Test 2.10: Attempt to delete a GLOBAL category by regular user (should fail)
        print(
            "\nTest 2.10: Attempting to delete a GLOBAL category by regular user (should fail)..."
        )
        response = make_request(
            "DELETE",
            EXPENSE_TRACKER_API_BASE_URL,
            f"/categories/{global_category_id}",
            token=regular_access_token,
        )
        print_status("Delete GLOBAL Category (Regular User)", response)
        assert response.status_code == 403  # Forbidden
        assert (
            "only admins can delete global categories"
            in response.json()["message"].lower()
        )

        # Test 2.11: Attempt to update another user's category (if we had another user) - conceptual for now
        # This would require creating a second regular user and then trying to update their category
        # For now, we'll skip this or assume it's covered by the general authorization logic.

        # 4. Test Expense CRUD (Authenticated)
        print("\n\n########################################")
        print("#  TESTS FOR EXPENSE CRUD (AUTHENTICATED)  #")
        print("########################################")

        # Test 3.1: Create a new expense
        print("\nTest 3.1: Creating a new expense 'Coffee' (authenticated)...")
        expense_payload = {
            "amount": 3.50,
            "category_id": my_custom_food_category_id,  # Use the updated Food category ID
            "description": "Morning coffee",
            "expense_date": "2025-08-01",
        }
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/expenses",
            expense_payload,
            token=regular_access_token,
        )
        print_status("Create Expense (Coffee)", response)
        assert response.status_code == 201
        assert "id" in response.json()
        expense_id = response.json()["id"]

        print("\nTest 3.2: Create another expense 'Bus fare' (authenticated)...")
        expense_payload_2 = {
            "amount": 12.00,
            "category_id": my_custom_transport_category_id,
            "description": "Bus fare to work",
            "expense_date": "2025-08-01",
        }
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/expenses",
            expense_payload_2,
            token=regular_access_token,
        )
        print_status("Create Expense (Bus Fare)", response)
        assert response.status_code == 201

        print("\nTest 3.3: Get all expenses (authenticated)...")
        response = make_request(
            "GET", EXPENSE_TRACKER_API_BASE_URL, "/expenses", token=regular_access_token
        )
        print_status("Get All Expenses", response)
        assert response.status_code == 200
        assert len(response.json()) == 2  # Should have 2 expenses

        print("\nTest 3.4: Get a single expense by ID (authenticated)...")
        response = make_request(
            "GET",
            EXPENSE_TRACKER_API_BASE_URL,
            f"/expenses/{expense_id}",
            token=regular_access_token,
        )
        print_status("Get Single Expense", response)
        assert response.status_code == 200
        assert response.json()["id"] == expense_id
        assert response.json()["description"] == "Morning coffee"

        # Test 3.5: Update an expense (PUT - full replacement)
        print("\nTest 3.5: Update an expense (authenticated)...")
        update_payload = {
            "amount": 4.00,
            "description": "Latte from Starbucks",
            "category_id": my_custom_food_category_id,  # Must include category_id for update
            "expense_date": "2025-08-01",
        }
        response = make_request(
            "PUT",
            EXPENSE_TRACKER_API_BASE_URL,
            f"/expenses/{expense_id}",
            update_payload,
            token=regular_access_token,
        )
        print_status("Update Expense", response)
        assert response.status_code == 200
        assert response.json()["expense"]["amount"] == 4.00
        assert response.json()["expense"]["description"] == "Latte from Starbucks"

        print("\nTest 3.6: Partially updating an expense (PATCH, authenticated)...")
        partial_update_payload = {
            "description": "Evening snack from local market",
            "amount": 5.25,  # Only updating description and amount
        }
        response = make_request(
            "PATCH",
            EXPENSE_TRACKER_API_BASE_URL,
            f"/expenses/{expense_id}",
            partial_update_payload,
            token=regular_access_token,
        )
        print_status("Partial Update Expense (PATCH)", response)
        assert response.status_code == 200
        assert response.json()["expense"]["amount"] == 5.25
        assert (
            response.json()["expense"]["description"]
            == "Evening snack from local market"
        )
        # Verify other fields are unchanged (e.g., category_id, expense_date)
        assert response.json()["expense"]["category_id"] == my_custom_food_category_id
        assert response.json()["expense"]["expense_date"] == "2025-08-01"

        print("\nTest 3.7: Delete an expense (authenticated)...")
        response = make_request(
            "DELETE",
            EXPENSE_TRACKER_API_BASE_URL,
            f"/expenses/{expense_id}",
            token=regular_access_token,
        )
        print_status("Delete Expense", response)
        assert response.status_code == 200
        assert response.json()["message"] == "Expense deleted successfully"

        print("\nTest 3.8: Get all expenses after deletion (should be 1 left)...")
        response = make_request(
            "GET", EXPENSE_TRACKER_API_BASE_URL, "/expenses", token=regular_access_token
        )
        print_status("Get All Expenses After Deletion", response)
        assert response.status_code == 200
        assert len(response.json()) == 1

        # 5. Tests for Anomaly Detection
        print("\n\n#########################################")
        print("#  TESTS FOR ANOMALY DETECTION  #")
        print("#########################################")

        # Create more expenses to have enough data for anomaly detection
        # Create 10 normal expenses (e.g., 10-20 amount)
        # and 1-2 clear outliers (e.g., 1000 amount)
        normal_category_id = my_custom_food_category_id  # Use an existing category
        current_date = datetime.now()
        for i in range(10):
            day_offset = i % 5  # Spread over 5 days
            expense_date = (current_date - timedelta(days=day_offset)).strftime(
                "%Y-%m-%d"
            )
            amount = round(10 + (i * 0.5), 2)  # Amounts from 10 to 14.5
            payload = {
                "amount": amount,
                "category_id": normal_category_id,
                "description": f"Normal Expense {i+1}",
                "expense_date": expense_date,
            }
            make_request(
                "POST",
                EXPENSE_TRACKER_API_BASE_URL,
                "/expenses",
                payload,
                token=regular_access_token,
            )

        # Create an outlier expense
        outlier_expense_payload = {
            "amount": 500.00,  # Significantly higher
            "category_id": normal_category_id,
            "description": "Very large unexpected expense",
            "expense_date": current_date.strftime("%Y-%m-%d"),
        }
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/expenses",
            outlier_expense_payload,
            token=regular_access_token,
        )
        outlier_id = response.json()["id"]  # Store ID of outlier

        # Test 4.1: Get anomalies (should return the outlier)
        print("\nTest 4.1: Getting anomalies (authenticated)...")
        response = make_request(
            "GET",
            EXPENSE_TRACKER_API_BASE_URL,
            "/expenses/anomalies",
            token=regular_access_token,
        )
        print_status("Get Anomalies", response)
        assert response.status_code == 200
        assert isinstance(response.json(), list)
        assert len(response.json()) == 1  # Expecting one outlier
        assert (
            response.json()[0]["id"] == outlier_id
        )  # Check if it's the correct outlier

        # 6. Tests for Budget Forecasting/Goal Tracking
        print("\n\n#################################################")
        print("#  TESTS FOR BUDGET FORECASTING/GOAL TRACKING  #")
        print("#################################################")

        # Test 5.1: Create a new budget
        print(
            "\nTest 5.1: Creating a new budget for 'Food' category (authenticated)..."
        )
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        end_of_month = (datetime.now().replace(day=1) + timedelta(days=32)).replace(
            day=1
        ) - timedelta(days=1)
        end_of_month_str = end_of_month.strftime("%Y-%m-%d")

        budget_payload = {
            "category_id": my_custom_food_category_id,
            "amount": 300.00,
            "start_date": today,
            "end_date": end_of_month_str,
            "period": "monthly",
        }
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/budgets",
            budget_payload,
            token=regular_access_token,
        )
        print_status("Create Budget (Food)", response)
        assert response.status_code == 201
        assert "id" in response.json()
        food_budget_id = response.json()["id"]

        # Test 5.2: Get all budgets
        print("\nTest 5.2: Getting all budgets (authenticated)...")
        response = make_request(
            "GET", EXPENSE_TRACKER_API_BASE_URL, "/budgets", token=regular_access_token
        )
        print_status("Get All Budgets", response)
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["amount"] == 300.00

        # Test 5.3: Get budget summary for current period
        print(
            "\nTest 5.3: Getting budget summary for current period (authenticated)..."
        )
        response = make_request(
            "GET",
            EXPENSE_TRACKER_API_BASE_URL,
            "/budgets/summary",
            token=regular_access_token,
        )
        print_status("Get Budget Summary", response)
        assert response.status_code == 200
        assert isinstance(response.json(), list)
        assert len(response.json()) >= 1
        assert (
            response.json()[0]["category_name"] == "Groceries"
        )  # Food category was updated to Groceries
        assert response.json()[0]["budgeted_amount"] == 300.00
        assert response.json()[0]["actual_spent"] > 0  # Should reflect some spending
        assert "status" in response.json()[0]  # e.g., "Under Budget", "Over Budget"

        # Test 5.4: Get simple spending forecast
        print("\nTest 5.4: Getting simple spending forecast (authenticated)...")
        response = make_request(
            "GET",
            EXPENSE_TRACKER_API_BASE_URL,
            "/expenses/forecast",
            token=regular_access_token,
        )
        print_status("Get Spending Forecast", response)
        assert response.status_code == 200
        assert isinstance(response.json(), dict)
        assert "forecast_amount_next_30_days" in response.json()
        assert "average_daily_spend" in response.json()

        # 7. Tests for Receipt OCR Integration (WIP)
        print("\n\n#############################################")
        print("#  TESTS FOR RECEIPT OCR INTEGRATION  #")
        print("#############################################")

        # Create a dummy image file for testing upload
        dummy_image_path = "test_receipt.png"
        with open(dummy_image_path, "wb") as f:
            f.write(
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\x0cIDATx\xda\xed\xc1\x01\x01\x00\x00\x00\xc2\xa0\xf7Om\x00\x00\x00\x00IEND\xaeB`\x82"
            )  # Minimal valid PNG

        # Test 6.1: Upload a valid receipt image
        print("\nTest 6.1: Uploading a valid receipt image (authenticated)...")
        with open(dummy_image_path, "rb") as f:
            files = {"receipt_image": (dummy_image_path, f, "image/png")}
            response = make_request(
                "POST",
                EXPENSE_TRACKER_API_BASE_URL,
                "/upload-receipt",
                files=files,
                token=regular_access_token,
            )
        print_status("Upload Receipt (Valid)", response)
        assert response.status_code == 200
        assert "extracted_text" in response.json()
        assert "extracted_amount" in response.json()
        assert "extracted_date" in response.json()
        assert "message" in response.json()
        assert (
            response.json()["message"]
            == "Receipt processed successfully (conceptual OCR)."
        )

        # Test 6.2: Attempt to upload without an image
        print("\nTest 6.2: Attempting to upload without an image (authenticated)...")
        response = make_request(
            "POST",
            EXPENSE_TRACKER_API_BASE_URL,
            "/upload-receipt",
            token=regular_access_token,
        )
        print_status("Upload Receipt (No Image)", response)
        assert response.status_code == 400
        assert "message" in response.json()
        assert "No file part in the request" in response.json()["message"]

        # Test 6.3: Attempt to upload with wrong file field name
        print(
            "\nTest 6.3: Attempting to upload with wrong file field name (authenticated)..."
        )
        with open(dummy_image_path, "rb") as f:
            files = {"wrong_field_name": (dummy_image_path, f, "image/png")}
            response = make_request(
                "POST",
                EXPENSE_TRACKER_API_BASE_URL,
                "/upload-receipt",
                files=files,
                token=regular_access_token,
            )
        print_status("Upload Receipt (Wrong Field Name)", response)
        assert response.status_code == 400
        assert "message" in response.json()
        assert "No 'receipt_image' file provided" in response.json()["message"]

        # Clean up dummy image file
        os.remove(dummy_image_path)

        # 8. Tests for Gamification (Achievements) ---
        print("\n\n#########################################")
        print("#  TESTS FOR GAMIFICATION (ACHIEVEMENTS)  #")
        print("#########################################")

        # Test 7.1: Get achievements (initially, should have "First Expense Logged")
        print("\nTest 7.1: Getting achievements (authenticated)...")
        response = make_request(
            "GET",
            EXPENSE_TRACKER_API_BASE_URL,
            "/achievements",
            token=regular_access_token,
        )
        print_status("Get Achievements", response)
        assert response.status_code == 200
        assert isinstance(response.json(), list)
        assert len(response.json()) >= 1  # Should have at least "First Expense Logged"
        assert any(a["name"] == "First Expense Logged" for a in response.json())
        assert any(
            a["name"] == "Logged 10 Expenses" for a in response.json()
        )  # From anomaly test setup

        # Test 7.2: Get achievements (unauthenticated)
        print("\nTest 7.2: Getting achievements (unauthenticated)...")
        response = make_request(
            "GET", EXPENSE_TRACKER_API_BASE_URL, "/achievements", token=None
        )
        print_status("Get Achievements (Unauthenticated)", response)
        assert response.status_code == 401
        assert "message" in response.json()
        assert "Authorization Token is missing!" in response.json()["message"]

        # 9. Test Unauthenticated Access
        print("\n\n#####################################")
        print("#  TESTS FOR UNAUTHENTICATED ACCESS  #")
        print("#####################################")

        # Test 8.1: Get all expenses (unauthenticated)
        print("\nTest 8.1: Getting all expenses (unauthenticated)...")
        response = make_request(
            "GET", EXPENSE_TRACKER_API_BASE_URL, "/expenses"
        )  # No token
        print_status("Get All Expenses (Unauthenticated)", response)
        assert response.status_code == 401
        assert "message" in response.json()
        assert "Authorization Token is missing!" in response.json()["message"]

        # Test 8.2: Create an expense (unauthenticated)
        print("\nTest 8.2: Creating an expense (unauthenticated)...")
        response = make_request(
            "POST", EXPENSE_TRACKER_API_BASE_URL, "/expenses", expense_payload
        )  # No token
        print_status("Create Expense (Unauthenticated)", response)
        assert response.status_code == 401
        assert "message" in response.json()
        assert "Authorization Token is missing!" in response.json()["message"]

        print("\n--- Personal Expense Tracker API Tests Completed ---")

    finally:
        # Logout both users at the end of all tests
        logout_user(regular_refresh_token, is_admin=False)
        logout_user(admin_refresh_token, is_admin=True)

        # Clean up database after running tests
        if os.path.exists(DATABASE_NAME):
            os.remove(DATABASE_NAME)
            print(f"Cleaned up existing database: {DATABASE_NAME}")


if __name__ == "__main__":
    # Ensure your Flask app for the Expense Tracker is running in a separate terminal.
    # Ensure your Flask User Management API is running in another terminal.
    run_tests()
