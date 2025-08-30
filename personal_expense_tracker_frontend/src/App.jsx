// src/App.jsx
import React, { useState, useEffect } from "react";
import axios from "axios";
import ExpenseForm from "./components/ExpenseForm";
import BudgetForm from "./components/BudgetForm";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Login from "./components/Login";

// Import Recharts components
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { format } from "date-fns";

// Get API URLs from environment variables
const EXPENSE_TRACKER_API_BASE_URL = import.meta.env
  .VITE_EXPENSE_TRACKER_API_BASE_URL;
const USER_MANAGEMENT_API_URL = import.meta.env.VITE_USER_MANAGEMENT_API_URL;

// --- Main Application Content Component (now handles authenticated logic) ---
function AppContent() {
  const {
    user,
    accessToken,
    isLoggedIn,
    loading: authLoading,
    logout,
    refreshAuthToken,
  } = useAuth(); // <<< useAuth() call is now correctly inside AuthProvider's scope

  const [expenses, setExpenses] = useState([]);
  const [categories, setCategories] = useState([]);
  const [anomalies, setAnomalies] = useState([]); // State for anomalies
  const [budgets, setBudgets] = useState([]); // State for budgets
  const [budgetSummary, setBudgetSummary] = useState([]); // State for budget summary
  const [forecast, setForecast] = useState(null); // State for forecast
  const [ocrResult, setOcrResult] = useState(null); // State for OCR results
  const [achievements, setAchievements] = useState([]); // State for achievements

  const [loading, setLoading] = useState(true); // Loading for expenses data
  const [error, setError] = useState(null);

  // --- Axios Interceptor Setup ---
  useEffect(() => {
    if (!authLoading) {
      const requestInterceptor = axios.interceptors.request.use(
        (config) => {
          if (
            config.url.startsWith(EXPENSE_TRACKER_API_BASE_URL) &&
            accessToken
          ) {
            config.headers.Authorization = `Bearer ${accessToken}`;
          }
          return config;
        },
        (error) => Promise.reject(error),
      );

      const responseInterceptor = axios.interceptors.response.use(
        (response) => response,
        async (error) => {
          const originalRequest = error.config;
          if (
            error.response?.status === 401 &&
            !originalRequest._retry &&
            originalRequest.url.startsWith(EXPENSE_TRACKER_API_BASE_URL)
          ) {
            console.log("Retry to refresh token");
            originalRequest._retry = true;
            try {
              const newAccessToken = await refreshAuthToken();
              if (newAccessToken) {
                console.log("Got new access token");
                originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
                return axios(originalRequest);
              }
            } catch (refreshError) {
              return Promise.reject(error);
            }
          }
          return Promise.reject(error);
        },
      );

      return () => {
        axios.interceptors.request.eject(requestInterceptor);
        axios.interceptors.response.eject(responseInterceptor);
      };
    }
  }, [
    accessToken,
    refreshAuthToken,
    authLoading,
    EXPENSE_TRACKER_API_BASE_URL,
  ]);

  // Function to fetch all expenses, categories, anomalies, budgets, and forecast
  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      // Fetch categories
      const categoriesResponse = await axios.get(
        `${EXPENSE_TRACKER_API_BASE_URL}/categories`,
      );
      setCategories(categoriesResponse.data);

      // Fetch expenses data
      const expensesResponse = await axios.get(
        `${EXPENSE_TRACKER_API_BASE_URL}/expenses`,
      );
      const expensesData = expensesResponse.data;

      // Fetch anomalies data
      const anomaliesResponse = await axios.get(
        `${EXPENSE_TRACKER_API_BASE_URL}/expenses/anomalies`,
      );
      const anomalyIds = new Set(
        anomaliesResponse.data.map((anomaly) => anomaly.id),
      ); // Get set of anomaly IDs
      setAnomalies(anomaliesResponse.data); // Store full anomaly objects if needed

      // Fetch budgets and budget summary
      const budgetsResponse = await axios.get(
        `${EXPENSE_TRACKER_API_BASE_URL}/budgets`,
      );
      setBudgets(budgetsResponse.data);

      const budgetSummaryResponse = await axios.get(
        `${EXPENSE_TRACKER_API_BASE_URL}/budgets/summary`,
      );
      setBudgetSummary(budgetSummaryResponse.data);

      // Fetch spending forecast
      const forecastResponse = await axios.get(
        `${EXPENSE_TRACKER_API_BASE_URL}/expenses/forecast`,
      );
      setForecast(forecastResponse.data);

      // Fetch achievements data
      const achievementsResponse = await axios.get(
        `${EXPENSE_TRACKER_API_BASE_URL}/achievements`,
      );
      setAchievements(achievementsResponse.data);

      // Enrich expenses with category names AND anomaly status
      const enrichedExpenses = expensesData.map((expense) => ({
        ...expense,
        category_name:
          categoriesResponse.data.find((cat) => cat.id === expense.category_id)
            ?.name || "Unknown",
        is_anomalous: anomalyIds.has(expense.id), // Check if expense is anomalous
      }));

      setExpenses(enrichedExpenses);
    } catch (err) {
      console.error("Error fetching expenses, categories, or anomalies:", err);
      setError(
        "Failed to load expenses data. Please ensure you are logged in and have access.",
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isLoggedIn) {
      fetchData();
    } else if (!authLoading) {
      setExpenses([]);
      setCategories([]);
      setAnomalies([]);
      setBudgets([]);
      setBudgetSummary([]);
      setForecast(null);
      setOcrResult(null);
      setAchievements([]);
      setLoading(false);
    }
  }, [isLoggedIn, authLoading, EXPENSE_TRACKER_API_BASE_URL]);

  const handleRecordExpense = async ({
    amount,
    categoryId,
    description,
    expenseDate,
  }) => {
    setError(null);
    try {
      const response = await axios.post(
        `${EXPENSE_TRACKER_API_BASE_URL}/expenses`,
        {
          amount: amount,
          category_id: categoryId,
          description: description,
          expense_date: expenseDate,
        },
      );
      console.log("Expense recorded successfully:", response.data);

      await fetchData();
      alert("Expense recorded successfully!");
      setOcrResult(null); // Clear OCR result after successful submission
    } catch (err) {
      console.error("Error recording expense:", err);
      setError(
        `Failed to record expense: ${err.response?.data?.message || err.message}. Please ensure you are logged in.`,
      );
      alert(
        `Failed to record expense: ${err.response?.data?.message || err.message}`,
      );
    }
  };

  // Handle budget submission
  const handleSetBudget = async ({
    id,
    categoryId,
    amount,
    startDate,
    endDate,
    period,
  }) => {
    setError(null);
    try {
      const payload = {
        category_id: categoryId,
        amount: amount,
        start_date: startDate,
        end_date: endDate,
        period: period,
      };
      let response;
      if (id) {
        // If ID exists, it's an update
        response = await axios.post(
          `${EXPENSE_TRACKER_API_BASE_URL}/budgets`,
          payload,
        ); // Backend uses POST for upsert
      } else {
        // Otherwise, it's a new budget
        response = await axios.post(
          `${EXPENSE_TRACKER_API_BASE_URL}/budgets`,
          payload,
        );
      }
      console.log("Budget set/updated successfully:", response.data);
      await fetchData(); // Re-fetch all data
      alert("Budget set/updated successfully!");
    } catch (err) {
      console.error("Error setting budget:", err);
      setError(
        `Failed to set budget: ${err.response?.data?.message || err.message}.`,
      );
      alert(
        `Failed to set budget: ${err.response?.data?.message || err.message}`,
      );
    }
  };

  // Callback function to receive OCR results from ExpenseForm
  const handleOcrResult = (result) => {
    setOcrResult(result);
  };

  const processExpensesDataForCharts = () => {
    const expensesByDate = expenses.reduce((acc, expense) => {
      const date = format(new Date(expense.expense_date), "yyyy-MM-dd");
      acc[date] = (acc[date] || 0) + expense.amount;
      return acc;
    }, {});

    const spendingOverTimeData = Object.keys(expensesByDate)
      .map((date) => ({
        date: date,
        spending: expensesByDate[date],
      }))
      .sort((a, b) => new Date(a.date) - new Date(b.date));

    const expensesByCategory = expenses.reduce((acc, expense) => {
      acc[expense.category_name] =
        (acc[expense.category_name] || 0) + expense.amount;
      return acc;
    }, {});

    const spendingByCategoryData = Object.keys(expensesByCategory)
      .map((category_name) => ({
        name: category_name,
        amount: expensesByCategory[category_name],
      }))
      .sort((a, b) => b.amount - a.amount);

    const spendingDistributionData = Object.keys(expensesByCategory).map(
      (name) => ({
        name: name,
        value: expensesByCategory[name],
      }),
    );

    return {
      spendingOverTimeData,
      spendingByCategoryData,
      spendingDistributionData,
    };
  };

  const {
    spendingOverTimeData,
    spendingByCategoryData,
    spendingDistributionData,
  } = processExpensesDataForCharts();

  const COLORS = [
    "#003F5C",
    "#58508D",
    "#BC5090",
    "#FF6361",
    "#FF8C00",
    "#FFA600",
    "#A05195",
  ];

  // --- Conditional Rendering based on Authentication State ---
  if (authLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-sky-50 to-yellow-100 flex items-center justify-center font-sans antialiased text-gray-800">
        <p className="text-xl text-blue-sky-700">Loading authentication...</p>
      </div>
    );
  }

  if (!isLoggedIn) {
    // If not logged in, render the Login component
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-sky-50 to-yellow-100 flex items-center justify-center font-sans antialiased text-gray-800">
        <Login />
      </div>
    );
  }

  // Render main application content if logged in
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-sky-50 to-yellow-100 p-4 sm:p-8 md:p-12 font-sans antialiased text-gray-800">
      <header className="text-center mb-10 bg-white p-8 rounded-2xl shadow-xl border border-blue-sky-200">
        <h1 className="text-5xl md:text-6xl font-extrabold text-blue-sky-800 tracking-tight leading-tight">
          Personal Expense Tracker
        </h1>
        <p className="text-xl md:text-2xl text-blue-sky-700 mt-4">
          Track and visualize your personal spending with AI assistance.
        </p>
        <div className="mt-4 text-right">
          <span className="text-sm text-gray-600 mr-2">
            Logged in as:{" "}
            <span className="font-semibold text-blue-sky-700">
              {user?.username}
            </span>
          </span>
          <button
            onClick={logout}
            className="ml-2 py-1 px-3 bg-red-500 text-white rounded-md text-sm hover:bg-red-600 transition-colors duration-200"
          >
            Logout
          </button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Expense Recording Section */}
        <section
          data-testid="expense-form-section"
          className="bg-white p-6 rounded-2xl shadow-lg border border-blue-sky-100 lg:col-span-1"
        >
          <h2 className="text-2xl font-bold text-blue-sky-800 mb-6 pb-4 border-b border-blue-sky-200">
            Record New Expense
          </h2>
          <ExpenseForm
            onSubmit={handleRecordExpense}
            categories={categories}
            onOcrResult={handleOcrResult}
          />
          {error && (
            <p className="text-red-600 bg-red-50 p-3 rounded-md mt-4 text-center text-sm border border-red-200">
              {error}
            </p>
          )}
        </section>

        {/* OCR Result Display Section */}
        {ocrResult && ( // Conditionally render OCR results
          <section className="bg-white p-6 rounded-2xl shadow-lg border border-blue-sky-100 lg:col-span-2">
            <h2 className="text-2xl font-bold text-blue-sky-800 mb-6 pb-4 border-b border-blue-sky-200">
              Receipt Scan Result
            </h2>
            <div className="space-y-3 text-gray-700 text-sm">
              <p>
                <span className="font-semibold">Description:</span>{" "}
                {ocrResult.extracted_description}
              </p>
              <p>
                <span className="font-semibold">Amount:</span> $
                {ocrResult.extracted_amount?.toFixed(2)}
              </p>
              <p>
                <span className="font-semibold">Date:</span>{" "}
                {ocrResult.extracted_date}
              </p>
              <div className="bg-blue-sky-50 p-3 rounded-md text-xs font-mono whitespace-pre-wrap max-h-40 overflow-y-auto border border-blue-sky-100">
                {ocrResult.extracted_text}
              </div>
              <p className="text-blue-sky-600 text-xs mt-2">
                {ocrResult.message}
              </p>
            </div>
          </section>
        )}

        {/* Budget Management Section */}
        <section className="bg-white p-6 rounded-2xl shadow-lg border border-blue-sky-100 lg:col-span-1">
          <h2 className="text-2xl font-bold text-blue-sky-800 mb-6 pb-4 border-b border-blue-sky-200">
            Set Budget
          </h2>
          <BudgetForm onSubmit={handleSetBudget} categories={categories} />
          {error && (
            <p className="text-red-600 bg-red-50 p-3 rounded-md mt-4 text-center text-sm border border-red-200">
              {error}
            </p>
          )}
        </section>

        {/* Achievements Display Section */}
        <section className="bg-white p-6 rounded-2xl shadow-lg border border-blue-sky-100 lg:col-span-1">
          <h2 className="text-2xl font-bold text-blue-sky-800 mb-6 pb-4 border-b border-blue-sky-200">
            My Achievements 🏆
          </h2>
          {loading ? (
            <p className="text-blue-sky-700 text-center py-8 text-lg">
              Checking for achievements...
            </p>
          ) : achievements.length === 0 ? (
            <p className="text-blue-sky-600 text-center py-8 text-lg">
              No achievements unlocked yet. Keep tracking!
            </p>
          ) : (
            <ul className="grid gap-4">
              {achievements.map((achievement, index) => (
                <li
                  key={index}
                  className="bg-blue-sky-50 p-4 rounded-lg shadow-inner border border-blue-sky-100 flex items-start gap-4"
                >
                  <span
                    className="text-2xl"
                    role="img"
                    aria-label="Achievement icon"
                  >
                    🌟
                  </span>
                  <div>
                    <p className="font-semibold text-gray-900">
                      {achievement.name}
                    </p>
                    <p className="text-sm text-gray-600 mt-1">
                      {achievement.description}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* Recent Expenses List Section */}
        <section className="bg-white p-6 rounded-2xl shadow-lg border border-blue-sky-100 lg:col-span-2">
          <h2 className="text-2xl font-bold text-blue-sky-800 mb-6 pb-4 border-b border-blue-sky-200">
            Recent Expenses
          </h2>
          {loading ? (
            <p className="text-blue-sky-700 text-center py-12 text-lg">
              Loading expenses data...
            </p>
          ) : (
            <ul
              data-testid="expense-list"
              className="divide-y divide-blue-sky-200"
            >
              {expenses.length === 0 ? (
                <p className="text-blue-sky-600 text-center py-12 text-lg">
                  No expenses recorded yet. Start by adding a new expense!
                </p>
              ) : (
                expenses.map((expense) => (
                  <li
                    key={expense.id}
                    className="py-4 flex justify-between items-center hover:bg-blue-sky-100 transition-all duration-300 ease-in-out rounded-lg px-3 -mx-3 transform hover:scale-[1.01] hover:shadow-md cursor-pointer"
                  >
                    <div>
                      <p className="text-lg font-semibold text-gray-900">
                        {expense.description || "No Description"}
                      </p>
                      <p className="text-sm text-gray-600 mt-0.5">
                        Category:{" "}
                        <span className="font-medium text-blue-sky-800">
                          {expense.category_name || "Unknown"}
                        </span>{" "}
                        | Amount:{" "}
                        <span className="font-medium text-accent-green">
                          ${expense.amount.toFixed(2)}
                        </span>
                      </p>
                      {expense.is_anomalous && ( // Anomaly indicator
                        <p className="text-red-500 text-xs font-semibold mt-1 flex items-center">
                          <svg
                            xmlns="http://www.w3.org/2000/svg"
                            className="h-4 w-4 mr-1"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.16c-1.529 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8"
                              clipRule="evenodd"
                            />
                          </svg>
                          Anomaly Detected!
                        </p>
                      )}
                    </div>
                    <p className="text-xs text-gray-500">
                      {new Date(expense.expense_date).toLocaleDateString()}
                    </p>
                  </li>
                ))
              )}
            </ul>
          )}
        </section>

        {/* Budget Summary & Forecast Section */}
        <section className="bg-white p-6 rounded-2xl shadow-lg border border-blue-sky-100 lg:col-span-1">
          <h2 className="text-2xl font-bold text-blue-sky-800 mb-6 pb-4 border-b border-blue-sky-200">
            Budget & Forecast
          </h2>
          {loading ? (
            <p className="text-blue-sky-700 text-center py-8 text-lg">
              Loading budget data...
            </p>
          ) : (
            <div className="space-y-6">
              {/* Budget Summary */}
              <div className="bg-blue-sky-50 p-4 rounded-lg shadow-inner border border-blue-sky-100">
                <h3 className="text-xl font-semibold text-blue-sky-700 mb-3">
                  Current Budgets
                </h3>
                {budgetSummary.length === 0 ? (
                  <p className="text-gray-600 text-sm">
                    No active budgets set. Set one above!
                  </p>
                ) : (
                  <ul className="space-y-2">
                    {budgetSummary.map((budget) => (
                      <li
                        key={budget.budget_id}
                        className="text-sm text-gray-700"
                      >
                        <span className="font-semibold">
                          {budget.category_name}:
                        </span>{" "}
                        Budgeted ${budget.budgeted_amount.toFixed(2)} | Spent $
                        {budget.actual_spent.toFixed(2)} |{" "}
                        <span
                          className={`font-semibold ${budget.status === "Over Budget" ? "text-red-600" : "text-green-600"}`}
                        >
                          {budget.status}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Spending Forecast */}
              <div className="bg-blue-sky-50 p-4 rounded-lg shadow-inner border border-blue-sky-100">
                <h3 className="text-xl font-semibold text-blue-sky-700 mb-3">
                  Spending Forecast
                </h3>
                {forecast ? (
                  <div className="space-y-2 text-gray-700 text-sm">
                    <p>
                      Avg. Daily Spend:{" "}
                      <span className="font-semibold text-blue-sky-800">
                        ${forecast.average_daily_spend.toFixed(2)}
                      </span>
                    </p>
                    <p>
                      Forecast (Next {forecast.forecast_period_days} days):{" "}
                      <span className="font-semibold text-blue-sky-800">
                        ${forecast.forecast_amount_next_30_days.toFixed(2)}
                      </span>
                    </p>
                    {forecast.message && (
                      <p className="text-xs text-gray-500 mt-1">
                        {forecast.message}
                      </p>
                    )}
                  </div>
                ) : (
                  <p className="text-gray-600 text-sm">
                    Not enough data for a reliable forecast (min 10 expenses).
                  </p>
                )}
              </div>
            </div>
          )}
        </section>

        {/* Data Visualization Section */}
        <section className="lg:col-span-3 bg-white p-6 rounded-2xl shadow-lg border border-blue-sky-100">
          <h2 className="text-2xl font-bold text-blue-sky-800 mb-6 pb-4 border-b border-blue-sky-200">
            Spending Overview
          </h2>
          {loading ? (
            <p className="text-blue-sky-700 text-center py-12 text-lg">
              Loading charts...
            </p>
          ) : expenses.length === 0 ? (
            <p className="text-blue-sky-600 text-center py-12 text-lg">
              Record some expenses to see charts appear here!
            </p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 lg:gap-8">
              {/* Total Spending Over Time Chart */}
              <div className="bg-blue-sky-50 p-4 rounded-lg shadow-inner border border-blue-sky-100 transition-all duration-300 ease-in-out hover:shadow-xl hover:border-blue-sky-300 transform hover:scale-[1.01] cursor-pointer">
                <h3 className="text-xl font-semibold text-blue-sky-700 mb-4 text-center">
                  Total Spending Over Time
                </h3>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart
                    data={spendingOverTimeData}
                    margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E0F2F7" />
                    <XAxis
                      dataKey="date"
                      tickFormatter={(tick) => format(new Date(tick), "MMM dd")}
                    />
                    <YAxis />
                    <Tooltip
                      formatter={(value) => [
                        `$${value.toFixed(2)}`,
                        "Spending",
                      ]}
                      labelFormatter={(label) =>
                        `Date: ${format(new Date(label), "MMM dd, yyyy")}`
                      }
                    />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="spending"
                      stroke="#006064"
                      strokeWidth={3}
                      activeDot={{
                        r: 8,
                        fill: "#00BCD4",
                        stroke: "white",
                        strokeWidth: 2,
                      }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              {/* Spending by Category Chart */}
              <div className="bg-blue-sky-50 p-4 rounded-lg shadow-inner border border-blue-sky-100 transition-all duration-300 ease-in-out hover:shadow-xl hover:border-blue-sky-300 transform hover:scale-[1.01] cursor-pointer">
                <h3 className="text-xl font-semibold text-blue-sky-700 mb-4 text-center">
                  Spending by Category
                </h3>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart
                    data={spendingByCategoryData}
                    margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E0F2F7" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip
                      formatter={(value) => [`$${value.toFixed(2)}`, "Amount"]}
                    />
                    <Legend />
                    <Bar dataKey="amount" fill="#006064" />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Spending Distribution by Category (Pie Chart) */}
              <div className="md:col-span-2 bg-blue-sky-50 p-4 rounded-lg shadow-inner border border-blue-sky-100 transition-all duration-300 ease-in-out hover:shadow-xl hover:border-blue-sky-300 transform hover:scale-[1.01] cursor-pointer">
                <h3 className="text-xl font-semibold text-blue-sky-700 mb-4 text-center">
                  Spending Distribution by Category
                </h3>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={spendingDistributionData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="value"
                      nameKey="name"
                      label={({ name, percent }) =>
                        `${name} (${(percent * 100).toFixed(0)}%)`
                      }
                    >
                      {spendingDistributionData.map((entry, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={COLORS[index % COLORS.length]}
                        />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value) => `$${value.toFixed(2)}`} />
                    <Legend
                      align="right"
                      verticalAlign="middle"
                      layout="vertical"
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

// --- Root App Component ---
function App() {
  return (
    <AuthProvider>
      {/* Conditional rendering moved inside AppContent */}
      <AppContent />
    </AuthProvider>
  );
}

export default App;
