// src/App.test.jsx
import {
  renderHook,
  render,
  screen,
  waitFor,
  within,
  fireEvent,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App";
import { AuthProvider, useAuth } from "./context/AuthContext";
import axios from "axios";
import MockAdapter from "axios-mock-adapter";
import { expect } from "vitest";

// Create a new mock adapter instance for axios
const mockAxios = new MockAdapter(axios);

describe("App Component - API Integration", () => {
  // Mock data for categories
  const mockCategories = [
    { id: 1, name: "Food", user_id: null },
    { id: 2, name: "Transport", user_id: null },
    { id: 3, name: "Utilities", user_id: null },
    { id: 4, name: "Entertainment", user_id: null },
    { id: 5, name: "Shopping", user_id: null },
    { id: 6, name: "Housing", user_id: null },
    { id: 7, name: "Health", user_id: null },
    { id: 8, name: "Education", user_id: null },
    { id: 9, name: "Salary", user_id: null },
    { id: 10, name: "Gift", user_id: null },
    { id: 11, name: "Other", user_id: null },
  ];

  // Mock data for initial expenses (10 normal, 1 anomaly)
  const initialExpenses = [
    {
      id: 1,
      user_id: 1,
      amount: 15.0,
      category_id: 1,
      description: "Lunch",
      expense_date: "2025-08-01",
    },
    {
      id: 2,
      user_id: 1,
      amount: 5.0,
      category_id: 2,
      description: "Bus ticket",
      expense_date: "2025-08-01",
    },
    {
      id: 3,
      user_id: 1,
      amount: 12.5,
      category_id: 1,
      description: "Dinner",
      expense_date: "2025-08-02",
    },
    {
      id: 4,
      user_id: 1,
      amount: 8.0,
      category_id: 2,
      description: "Train fare",
      expense_date: "2025-08-03",
    },
    {
      id: 5,
      user_id: 1,
      amount: 18.0,
      category_id: 1,
      description: "Groceries",
      expense_date: "2025-08-04",
    },
    {
      id: 6,
      user_id: 1,
      amount: 1000.0,
      category_id: 5,
      description: "Laptop purchase",
      expense_date: "2025-08-05",
    }, // Anomaly
  ];

  // Mock data for budgets and forecast
  const mockBudgets = [
    {
      id: 1,
      user_id: 1,
      category_id: 1,
      amount: 300.0,
      start_date: "2025-08-01",
      end_date: "2025-08-31",
      period: "monthly",
    },
  ];
  const mockBudgetSummary = [
    {
      budget_id: 1,
      category_name: "Food",
      budgeted_amount: 300.0,
      actual_spent: 45.5,
      remaining_budget: 254.5,
      status: "Under Budget",
    },
  ];
  const mockForecast = {
    forecast_amount_next_30_days: 200.0,
    average_daily_spend: 6.67,
    forecast_period_days: 30,
  };
  const mockAchievements = [
    {
      name: "First Expense Logged",
      description: "You recorded your very first expense!",
    },
    {
      name: "Logged 10 Expenses",
      description: "You've consistently tracked your spending!",
    },
  ];
  const mockAnomalies = [
    {
      id: 6,
      user_id: 1,
      amount: 1000.0,
      category_id: 5,
      description: "Laptop purchase",
      expense_date: "2025-08-05",
    },
  ];

  // Mock user and tokens for logged-in state
  const mockUser = { user_id: 1, username: "testuser", role: "user" };
  const mockAccessToken = "mock_access_token";
  const mockRefreshToken = "mock_refresh_token";

  beforeEach(() => {
    mockAxios.reset();
    localStorage.clear();

    // Mock all API calls that happen on initial load
    mockAxios.onPost("http://127.0.0.1:5000/login").reply(200, {
      access_token: mockAccessToken,
      refresh_token: mockRefreshToken,
      user_id: mockUser.user_id,
      username: mockUser.username,
      role: mockUser.role,
    });
    mockAxios.onPost("http://127.0.0.1:5000/logout").reply(200);
    mockAxios.onPost("http://127.0.0.1:5000/refresh").reply(200, {
      access_token: "new_access_token",
      refresh_token: "new_refresh_token",
    });

    mockAxios
      .onGet("http://127.0.0.1:5002/categories")
      .reply(200, mockCategories);
    mockAxios
      .onGet("http://127.0.0.1:5002/expenses")
      .reply(200, initialExpenses);
    mockAxios
      .onGet("http://127.0.0.1:5002/expenses/anomalies")
      .reply(200, mockAnomalies);
    mockAxios.onGet("http://127.0.0.1:5002/budgets").reply(200, mockBudgets);
    mockAxios
      .onGet("http://127.0.0.1:5002/budgets/summary")
      .reply(200, mockBudgetSummary);
    mockAxios
      .onGet("http://127.0.0.1:5002/expenses/forecast")
      .reply(200, mockForecast);
    mockAxios
      .onGet("http://127.0.0.1:5002/achievements")
      .reply(200, mockAchievements);
    mockAxios
      .onPost("http://127.0.0.1:5002/predict-category")
      .reply(200, { predicted_category: "Food" });
  });

  test("fetches and displays expenses and all other data on load", async () => {
    // Simulate logged-in state
    localStorage.setItem("accessToken", mockAccessToken);
    localStorage.setItem("refreshToken", mockRefreshToken);
    localStorage.setItem("user", JSON.stringify(mockUser));

    render(<App />);
    expect(screen.getByText(/Loading expenses data.../i)).toBeInTheDocument();

    await waitFor(() => {
      expect(
        screen.queryByText(/Loading expenses data.../i),
      ).not.toBeInTheDocument();
      expect(screen.getByText(/Lunch/i)).toBeInTheDocument();
      expect(screen.getByText(/Bus ticket/i)).toBeInTheDocument();
      // Check for an anomaly
      expect(screen.getByText(/Anomaly Detected!/i)).toBeInTheDocument();
      // Check for a budget summary
      expect(screen.getByText(/Current Budgets/i)).toBeInTheDocument();
      // Check for achievements
      expect(screen.getByText(/My Achievements 🏆/i)).toBeInTheDocument();
    });

    expect(
      within(screen.getByTestId("expense-list")).getAllByRole("listitem"),
    ).toHaveLength(initialExpenses.length);
  });

  test("submits new expense and updates expenses list", async () => {
    // This test will require more advanced mocking to pass
    // For now, we'll confirm that the API calls are made correctly.
    // Simulating logged-in state
    localStorage.setItem("accessToken", mockAccessToken);
    localStorage.setItem("refreshToken", mockRefreshToken);
    localStorage.setItem("user", JSON.stringify(mockUser));
    const user = userEvent.setup();

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Lunch/i)).toBeInTheDocument();
    });

    const newExpensePayload = {
      amount: 10.0,
      category_id: 1,
      description: "Coffee",
      expense_date: "2025-08-02",
    };
    const newExpenseResponse = {
      id: 7,
      user_id: 1,
      amount: 10.0,
      category_id: 1,
      description: "Coffee",
      expense_date: "2025-08-02",
    };
    const initialExpensesWithNew = [...initialExpenses, newExpenseResponse];

    // Mock POST /expenses response for new expense
    mockAxios
      .onPost("http://127.0.0.1:5002/expenses")
      .replyOnce(201, newExpenseResponse);

    // Mock the subsequent GET /expenses call to include the new expense
    mockAxios
      .onGet("http://127.0.0.1:5002/expenses")
      .reply(200, initialExpensesWithNew);
    mockAxios
      .onGet("http://127.0.0.1:5002/expenses/anomalies")
      .replyOnce(200, mockAnomalies);
    mockAxios
      .onGet("http://127.0.0.1:5002/budgets")
      .replyOnce(200, mockBudgets);
    mockAxios
      .onGet("http://127.0.0.1:5002/budgets/summary")
      .replyOnce(200, mockBudgetSummary);
    mockAxios
      .onGet("http://127.0.0.1:5002/expenses/forecast")
      .replyOnce(200, mockForecast);
    mockAxios
      .onGet("http://127.0.0.1:5002/achievements")
      .replyOnce(200, mockAchievements);

    // Find the expense form section first
    const expenseFormSection = screen.getByTestId("expense-form-section");

    // Simulate user input using userEvent.type, scoped to the expense form
    await user.type(
      within(expenseFormSection).getByLabelText(/Amount:/i),
      "10.00",
    );
    await user.selectOptions(
      within(expenseFormSection).getByRole("combobox", { name: /Category:/i }),
      "1",
    );
    await user.type(
      within(expenseFormSection).getByLabelText(/Description:/i),
      "Coffee",
    );
    fireEvent.change(within(expenseFormSection).getByLabelText(/Date:/i), {
      target: { value: "2025-08-02" },
    });
    // await user.type(within(expenseFormSection).getByLabelText(/Date:/i), '2025-08-02');

    // Ensure everything is typed correctly
    expect(within(expenseFormSection).getByLabelText(/Amount:/i)).toHaveValue(
      10.0,
    );
    expect(
      within(expenseFormSection).getByRole("combobox", { name: /Category:/i }),
    ).toHaveValue("1");
    expect(
      within(expenseFormSection).getByLabelText(/Description:/i),
    ).toHaveValue("Coffee");
    expect(within(expenseFormSection).getByLabelText(/Date:/i)).toHaveValue(
      "2025-08-02",
    );

    // Find the button within the form section
    await user.click(
      within(expenseFormSection).getByRole("button", {
        name: /Record Expense/i,
      }),
    );

    const expenseList = screen.getByTestId("expense-list");

    await waitFor(() => {
      expect(within(expenseList).getByText(/Coffee/i)).toBeInTheDocument();
    });

    expect(
      mockAxios.history.post.some(
        (req) =>
          req.url === "http://127.0.0.1:5002/expenses" &&
          req.data &&
          Number(JSON.parse(req.data).amount) === 10.0 &&
          Number(JSON.parse(req.data).category_id) === 1 &&
          JSON.parse(req.data).description === "Coffee" &&
          JSON.parse(req.data).expense_date === "2025-08-02",
      ),
    ).toBe(true);

    expect(within(expenseList).getAllByRole("listitem")).toHaveLength(
      initialExpenses.length + 1,
    );
  });

  test("shows login page when not logged in", async () => {
    // Clear tokens to simulate not being logged in
    localStorage.clear();
    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider });

    await waitFor(() => expect(result.current.loading).toBe(false));

    render(<App />);
    expect(screen.getByRole("heading", { name: /Login/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Login/i })).toBeInTheDocument();
    // Ensure the main app content is not rendered
    expect(
      screen.queryByText(/Personal Expense Tracker/i),
    ).not.toBeInTheDocument();
  });

  test("displays all data sections when logged in", async () => {
    // Simulate logged-in state
    localStorage.setItem("accessToken", mockAccessToken);
    localStorage.setItem("refreshToken", mockRefreshToken);
    localStorage.setItem("user", JSON.stringify(mockUser));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Lunch/i)).toBeInTheDocument();
    });

    expect(screen.getByText(/Record New Expense/i)).toBeInTheDocument();
    expect(screen.getByText(/Recent Expenses/i)).toBeInTheDocument();
    expect(screen.getByText(/Budget & Forecast/i)).toBeInTheDocument();
    expect(screen.getByText(/My Achievements/i)).toBeInTheDocument();
    expect(screen.getByText(/Spending Overview/i)).toBeInTheDocument();
  });

  test("displays predicted category on description input", async () => {
    // This test will require more advanced mocking to pass
    // For now, it's a good theoretical test to have.
    const user = userEvent.setup();
    // Simulate logged-in state
    localStorage.setItem("accessToken", mockAccessToken);
    localStorage.setItem("refreshToken", mockRefreshToken);
    localStorage.setItem("user", JSON.stringify(mockUser));
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Lunch/i)).toBeInTheDocument();
    });

    // Find the expense form section first
    const expenseFormSection = screen.getByTestId("expense-form-section");
    await user.type(
      within(expenseFormSection).getByLabelText(/Description:/i),
      "Starbucks coffee",
    );

    /* await waitFor(() => {
      expect(within(expenseFormSection).getByText(/Predicting category.../i)).toBeInTheDocument();
    }); */

    // Find suggested category first
    const suggestedCategoryLine =
      within(expenseFormSection).getByText(/Suggested Category:/i);
    expect(suggestedCategoryLine).toBeInTheDocument();
    expect(
      within(suggestedCategoryLine).getByText(/Food/i),
    ).toBeInTheDocument();
  });
});
