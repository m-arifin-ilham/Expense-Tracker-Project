// personal_expense_tracker_frontend/src/components/ExpenseForm.jsx
import React, { useState, useEffect } from "react";
import axios from "axios";

// Get API URL for prediction from environment variables
const EXPENSE_TRACKER_API_BASE_URL = import.meta.env
  .VITE_EXPENSE_TRACKER_API_BASE_URL;

// ExpenseForm accepts a 'categories' prop and 'onOcrResult' callback
function ExpenseForm({ onSubmit, categories, onOcrResult }) {
  const [amount, setAmount] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [description, setDescription] = useState("");
  const [expenseDate, setExpenseDate] = useState(
    new Date().toISOString().slice(0, 10),
  );
  const [predictedCategory, setPredictedCategory] = useState(""); // State for predicted category
  const [predictionLoading, setPredictionLoading] = useState(false); // State for prediction loading
  const [predictionError, setPredictionError] = useState(null); // State for prediction error

  const [receiptFile, setReceiptFile] = useState(null); // State for uploaded file
  const [ocrLoading, setOcrLoading] = useState(false); // State for OCR loading
  const [ocrError, setOcrError] = useState(null); // State for OCR error

  // --- Handle Description Change and Trigger Prediction ---
  const handleDescriptionChange = async (e) => {
    const desc = e.target.value;
    setDescription(desc);

    if (desc.trim().length > 2) {
      // Only predict if description is long enough
      setPredictionLoading(true);
      setPredictionError(null);
      try {
        // Make sure to send the access token if the prediction endpoint becomes protected
        // For now, assuming it's public or interceptor will handle it if protected.
        const response = await axios.post(
          `${EXPENSE_TRACKER_API_BASE_URL}/predict-category`,
          { description: desc },
        );
        const predictedName = response.data.predicted_category;
        setPredictedCategory(predictedName);

        // Optional: Automatically select the predicted category in the dropdown
        const matchedCategory = categories.find(
          (cat) => cat.name === predictedName,
        );
        if (matchedCategory) {
          setCategoryId(matchedCategory.id);
        }
      } catch (err) {
        console.error("Error predicting category:", err);
        setPredictedCategory(""); // Clear prediction on error
        setPredictionError("Failed to predict category.");
      } finally {
        setPredictionLoading(false);
      }
    } else {
      setPredictedCategory(""); // Clear prediction if description is too short
      setPredictionError(null);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    // Basic validation for categoryId
    if (!categoryId) {
      alert("Please select a category.");
      return;
    }
    onSubmit({
      amount: Number(amount),
      categoryId: Number(categoryId),
      description: description,
      expenseDate: expenseDate,
    });
    // Clear the form fields after submission
    setAmount("");
    setCategoryId("");
    setDescription("");
    setExpenseDate(new Date().toISOString().slice(0, 10));
    setPredictedCategory(""); // Clear prediction
    setPredictionError(null);
    setReceiptFile(null); // Clear file input
  };

  // --- Effect to set default category if categories load and none is selected ---
  useEffect(() => {
    if (categories && categories.length > 0 && !categoryId) {
      // Set a default category (e.g., the first one, or 'Other' if it exists)
      const otherCategory = categories.find((cat) => cat.name === "Other");
      if (otherCategory) {
        setCategoryId(otherCategory.id);
      } else {
        setCategoryId(categories[0].id); // Fallback to first category
      }
    }
  }, [categories, categoryId]);

  // --- Handle Receipt Upload ---
  const handleReceiptUpload = async () => {
    if (!receiptFile) {
      setOcrError("Please select a file to upload.");
      return;
    }

    setOcrLoading(true);
    setOcrError(null);

    const formData = new FormData();
    formData.append("receipt_image", receiptFile); // 'receipt_image' must match Flask backend's expected field name

    try {
      const response = await axios.post(
        `${EXPENSE_TRACKER_API_BASE_URL}/upload-receipt`,
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data", // Axios sets this automatically with FormData, but good to know
          },
        },
      );
      const ocrResult = response.data;
      alert(ocrResult.message);

      // Call the onOcrResult callback passed from App.jsx
      if (onOcrResult) {
        onOcrResult(ocrResult);
      }

      // Optionally pre-fill form fields with extracted data
      if (ocrResult.extracted_amount) setAmount(ocrResult.extracted_amount);
      if (ocrResult.extracted_description)
        setDescription(ocrResult.extracted_description);
      if (ocrResult.extracted_date) setExpenseDate(ocrResult.extracted_date);

      // Attempt to predict category for extracted description
      if (ocrResult.extracted_description) {
        setPredictionLoading(true);
        try {
          const predResponse = await axios.post(
            `${EXPENSE_TRACKER_API_BASE_URL}/predict-category`,
            { description: ocrResult.extracted_description },
          );
          const predictedName = predResponse.data.predicted_category;
          setPredictedCategory(predictedName);
          const matchedCategory = categories.find(
            (cat) => cat.name === predictedName,
          );
          if (matchedCategory) {
            setCategoryId(matchedCategory.id);
          }
        } catch (predErr) {
          console.error("Error predicting category after OCR:", predErr);
          setPredictionError("Failed to predict category for OCR text.");
        } finally {
          setPredictionLoading(false);
        }
      }
    } catch (err) {
      console.error(
        "Error uploading receipt:",
        err.response?.data || err.message,
      );
      setOcrError(
        `Failed to process receipt: ${err.response?.data?.message || err.message}`,
      );
    } finally {
      setOcrLoading(false);
      setReceiptFile(null); // Clear the file input after processing
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {/* Amount Input */}
      <div>
        <label
          htmlFor="amount"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Amount:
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

      {/* Description Input & Prediction */}
      <div>
        <label
          htmlFor="description"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Description:
        </label>
        <input
          type="text"
          id="description"
          value={description}
          onChange={handleDescriptionChange}
          className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200"
        />
        {/* Display prediction feedback */}
        {predictionLoading && (
          <p className="text-blue-sky-600 text-xs mt-1">
            Predicting category...
          </p>
        )}
        {predictionError && (
          <p className="text-red-600 text-xs mt-1">{predictionError}</p>
        )}
        {predictedCategory && (
          <p className="text-blue-sky-700 text-sm mt-1">
            Suggested Category:{" "}
            <span className="font-semibold">{predictedCategory}</span>
          </p>
        )}
      </div>

      {/* Category Dropdown */}
      <div>
        <label
          htmlFor="categoryId"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Category:
        </label>
        <select
          id="categoryId"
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

      {/* Date Input */}
      <div>
        <label
          htmlFor="expenseDate"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Date:
        </label>
        <input
          type="date"
          id="expenseDate"
          value={expenseDate}
          onChange={(e) => setExpenseDate(e.target.value)}
          required
          className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200"
        />
      </div>

      {/* Receipt Upload Section */}
      <div className="border-t border-blue-sky-100 pt-4 mt-4">
        <label
          htmlFor="receiptImage"
          className="block text-sm font-medium text-blue-sky-800 mb-1"
        >
          Upload Receipt (Optional):
        </label>
        <input
          type="file"
          id="receiptImage"
          accept="image/*"
          onChange={(e) => setReceiptFile(e.target.files[0])}
          className="mt-1 block w-full text-sm text-gray-500
            file:mr-4 file:py-2 file:px-4
            file:rounded-md file:border-0
            file:text-sm file:font-semibold
            file:bg-blue-sky-100 file:text-blue-sky-700
            hover:file:bg-blue-sky-200"
        />
        <button
          type="button" // Important: type="button" to prevent form submission
          onClick={handleReceiptUpload}
          disabled={!receiptFile || ocrLoading}
          className="mt-2 w-full py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-sky-500 hover:bg-blue-sky-600 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-sky-500 transition-colors duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {ocrLoading ? "Processing..." : "Process Receipt"}
        </button>
        {ocrError && <p className="text-red-600 text-xs mt-1">{ocrError}</p>}
      </div>

      {/* Submit Expense Button */}
      <button
        type="submit"
        className="w-full py-3 px-4 border border-transparent rounded-md shadow-sm text-base font-semibold text-white bg-blue-sky-600 hover:bg-blue-sky-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-sky-500 transition-colors duration-200 transform hover:scale-105"
      >
        Record Expense
      </button>
    </form>
  );
}

export default ExpenseForm;
