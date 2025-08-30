# AI-Powered Personal Expense Tracker

[![React](https://img.shields.io/badge/React-18-blue.svg?logo=react&logoColor=white)](https://react.dev/)
[![Flask](https://img.shields.io/badge/Flask-2.x-lightgray.svg?logo=flask)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-blue.svg?logo=sqlite&logoColor=white)](https://www.sqlite.org/index.html)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn-orange)](https://scikit-learn.org/stable/)
[![JWT](https://img.shields.io/badge/Authentication-JWT-ff69b4)](https://pyjwt.readthedocs.io/en/stable/)
[![GitHub](https://img.shields.io/badge/GitHub-Repo-brightgreen?style=flat&logo=github)](https://github.com/m-arifin-ilham/Expense-Tracker-Project)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## Overview

This project is a full-stack **AI-Powered Personal Expense Tracker**. It's a prototype designed to help individuals manage their finances by not only recording expenses but also providing intelligent insights and automation. It features a modern React frontend and a secure Flask backend that integrates machine learning for smart functionality.

The application aims to transform financial management from a tedious task into an engaging and insightful experience.

## Features

- **AI-Powered Category Prediction:** Predicts an expense category based on its description using a trained Machine Learning model (scikit-learn), streamlining the expense logging process.
- **Anomaly Detection:** Analyzes spending patterns to identify and flag unusual or outlier expenses, helping users spot potential errors or overspending.
- **Budget Management & Tracking:** Allows users to set budgets for categories and track their actual spending against those limits in real-time.
- **Spending Forecast:** Provides a simple forecast of future spending based on historical data, helping users stay on track with their financial goals.
- **Gamification:** Rewards user engagement with a system of achievements for consistent tracking and budgeting.
- **Conceptual Receipt OCR (Work In Progress):** Includes a mock endpoint to demonstrate the integration of Optical Character Recognition for automated data extraction from receipt images.
- **Secure User Authentication:** Integrates with a separate User Management API for secure user login, logout, and token management (JWT access/refresh tokens).
- **Interactive Data Visualization:** Displays spending data and insights through various charts and graphs (Recharts).
- **Responsive UI:** Built with React and styled with Tailwind CSS for a clean and adaptive user experience across devices.

## Architectural Design

This project is built on a modular, multi-service architecture. The frontend is a React application that acts as the client, consuming data from a Flask backend API. The Flask backend, in turn, acts as a centralized service that integrates a machine learning model, a local database, and an external User Management API.

![Expense Tracker Architecture](assets/architecture-diagram.png)

- **Backend (Flask):** The API layer that handles requests, data processing, and business logic. It's built with Flask for a lightweight, custom approach.
- **Frontend (React):** The client-side application that provides the user interface. It is responsible for all user interactions, state management, and displaying data from the backend.
- **External Services:** The backend communicates with a separate User Management API (not included in this repo) for authentication.
- **Database (SQLite):** A file-based database for local persistence of expenses, categories, and budgets.

## Technologies Used

- **React:** JavaScript library for building user interfaces.
- **Flask:** A lightweight Python web framework for the backend API.
- **scikit-learn & NLTK:** Python libraries for Machine Learning and Natural Language Processing.
- **NumPy & Pandas:** For numerical computation and data manipulation in the backend.
- **SQLite:** A file-based database for local development.
- **PyJWT & Flask-CORS:** For JWT authentication and Cross-Origin Resource Sharing.
- **Tailwind CSS & Recharts:** For styling and data visualization on the frontend.
- **Jest & Vitest:** For robust unit and integration testing.

## Getting Started

Follow these instructions to set up and run the project locally.

### Prerequisites

- Python 3.8+ and Node.js (LTS version) installed on your system.
- Your **Flask User Management API** running on `http://localhost:5000`. (Ensure CORS is enabled and a user exists).

### Installation (Backend)

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/m-arifin-ilham/Expense-Tracker-Project
    cd personal_expense_tracker_backend
    ```

2.  **Set up a Python virtual environment:**

    ```bash
    python -m venv venv
    # On Windows:
    .\venv\Scripts\activate
    # On macOS/Linux:
    source venv/bin/activate
    ```

3.  **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure environment variables:**
    Create a file named `.env` in the project root. **Ensure `JWT_SECRET_KEY` matches your User Management API's key.**

    ```
    JWT_SECRET_KEY='your_jwt_secret_key'
    FLASK_RUN_PORT=5002
    ```

5.  **Initialize the database:**
    ```bash
    python database.py
    ```

### Installation (Frontend)

1.  **Navigate to the frontend directory:**

    ```bash
    cd ../personal_expense_tracker_frontend
    ```

2.  **Install Node.js dependencies:**

    ```bash
    npm install
    ```

3.  **Configure environment variables:**
    Create a file named `.env` in the frontend root.

    ```
    VITE_EXPENSE_TRACKER_API_BASE_URL='http://localhost:5002'
    VITE_USER_MANAGEMENT_API_URL='http://localhost:5000'
    ```

### Running the Full-Stack Application

To run the full application, you need both backend services and the frontend running concurrently.

1.  **Start Flask User Management API:**
    ```bash
    # In user_management_api directory
    flask run --port 5000
    ```
2.  **Start Flask Expense Tracker Backend:**
    ```bash
    # In personal_expense_tracker_backend directory
    flask run --port 5002
    ```
3.  **Start React Frontend:**
    ```bash
    # In personal_expense_tracker_frontend directory
    npm run dev
    ```

The application will be accessible at `http://localhost:5173/`. You will be prompted to log in using credentials from your User Management API.

## How to Run Tests

A comprehensive test suite is included to validate both the frontend and backend.

### Running Backend Tests

1.  Ensure your Flask User Management API is running.
2.  Ensure your Expense Tracker backend is running.
3.  In the backend directory, run the tests:
    ```bash
    python test_api.py
    ```

### Running Frontend Tests

1.  Navigate to the frontend directory.
2.  Run the tests:
    ```bash
    npm test
    ```

---

## Future Enhancements

- **AI-Powered Receipt OCR (Full):** Implement a full OCR solution using a library like `pytesseract` or a cloud-based API.
- **Advanced Anomaly Detection:** Implement more sophisticated ML models to detect anomalies.
- **Advanced Budgeting:** Add support for recurring expenses and savings goals.
- **Notifications:** Send email or in-app notifications for over-budget alerts or unlocked achievements.
- **Final Deployment:** Deploy the full-stack application (backend and frontend) to a cloud platform like Render.

---

_Developed by [Muhammad Arifin Ilham](https://www.linkedin.com/in/arifin-ilham-at-ska/)_
_Current Date: August 30, 2025_
