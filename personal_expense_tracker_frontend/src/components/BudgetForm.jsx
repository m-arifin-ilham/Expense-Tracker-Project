// personal_expense_tracker_frontend/src/components/BudgetForm.jsx
import React, { useState, useEffect } from "react";

function BudgetForm({ onSubmit, categories, initialBudget = null }) {
  const [categoryId, setCategoryId] = useState(
    initialBudget?.category_id || "",
  );
  const [amount, setAmount] = useState(initialBudget?.amount || "");
  const [startDate, setStartDate] = useState(
    initialBudget?.start_date || new Date().toISOString().slice(0, 10),
  );
  const [endDate, setEndDate] = useState(initialBudget?.end_date || "");
  const [period, setPeriod] = useState(initialBudget?.period || "monthly"); // Default to monthly

  // Populate form if an initialBudget is provided (for editing)
  useEffect(() => {
    if (initialBudget) {
      setCategoryId(initialBudget.category_id);
      setAmount(initialBudget.amount);
      setStartDate(initialBudget.start_date);
      setEndDate(initialBudget.end_date);
      setPeriod(initialBudget.period);
    }
  }, [initialBudget]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!categoryId || !amount || !startDate || !endDate || !period) {
      alert("All budget fields are required.");
      return;
    }
    onSubmit({
      id: initialBudget?.id, // Pass ID if updating
      categoryId: Number(categoryId),
      amount: Number(amount),
      startDate: startDate,
      endDate: endDate,
      period: period,
    });
    // Clear form after submission if it's a new budget
    if (!initialBudget) {
      setCategoryId("");
      setAmount("");
      setStartDate(new Date().toISOString().slice(0, 10));
      setEndDate("");
      setPeriod("monthly");
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label
          htmlFor="category"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Category:
        </label>
        <select
          id="category"
          value={categoryId}
          onChange={(e) => setCategoryId(e.target.value)}
          required
          className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200 bg-white"
        >
          <option value="">Select a category</option>
          {categories.map((cat) => (
            <option key={cat.id} value={cat.id}>
              {cat.name}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label
          htmlFor="amount"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Budget Amount:
        </label>
        <input
          type="number"
          id="amount"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          required
          min="0.01"
          step="0.01"
          className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200"
        />
      </div>
      <div>
        <label
          htmlFor="startDate"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Start Date:
        </label>
        <input
          type="date"
          id="startDate"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          required
          className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200"
        />
      </div>
      <div>
        <label
          htmlFor="endDate"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          End Date:
        </label>
        <input
          type="date"
          id="endDate"
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
          required
          className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200"
        />
      </div>
      <div>
        <label
          htmlFor="period"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Period:
        </label>
        <select
          id="period"
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
          required
          className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200 bg-white"
        >
          <option value="monthly">Monthly</option>
          <option value="weekly">Weekly</option>
          <option value="daily">Daily</option>
          <option value="yearly">Yearly</option>
        </select>
      </div>
      <button
        type="submit"
        className="w-full py-3 px-4 border border-transparent rounded-md shadow-sm text-base font-semibold text-white bg-blue-sky-600 hover:bg-blue-sky-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-sky-500 transition-colors duration-200 transform hover:scale-105"
      >
        {initialBudget ? "Update Budget" : "Set Budget"}
      </button>
    </form>
  );
}

export default BudgetForm;
