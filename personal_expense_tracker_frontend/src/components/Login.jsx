// src/components/Login.jsx
import React, { useState } from "react";
import { useAuth } from "../context/AuthContext";

function Login() {
  const [usernameOrEmail, setUsernameOrEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const { login } = useAuth();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    const result = await login(usernameOrEmail, password);
    if (!result.success) {
      setError(result.error || "Login failed. Please check your credentials.");
    }
  };

  return (
    <div className="bg-white p-8 rounded-2xl shadow-xl border border-blue-sky-200 max-w-md w-full">
      <h2 className="text-3xl font-bold text-blue-sky-800 mb-6 text-center">
        Login
      </h2>
      <form onSubmit={handleSubmit} className="space-y-5">
        <div>
          <label
            htmlFor="usernameOrEmail"
            className="block text-sm font-medium text-blue-sky-800 mb-1"
          >
            Username or Email:
          </label>
          <input
            type="text"
            id="usernameOrEmail"
            value={usernameOrEmail}
            onChange={(e) => setUsernameOrEmail(e.target.value)}
            required
            className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200"
          />
        </div>
        <div>
          <label
            htmlFor="password"
            className="block text-sm font-medium text-blue-sky-800 mb-1"
          >
            Password:
          </label>
          <input
            type="password"
            id="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            className="mt-1 block w-full px-4 py-2 border border-blue-sky-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-sky-500 focus:border-blue-sky-500 sm:text-base transition-colors duration-200"
          />
        </div>
        {error && (
          <p className="text-red-600 bg-red-50 p-3 rounded-md text-center text-sm border border-red-200">
            {error}
          </p>
        )}
        <button
          type="submit"
          className="w-full py-3 px-4 border border-transparent rounded-md shadow-sm text-base font-semibold text-white bg-blue-sky-600 hover:bg-blue-sky-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-sky-500 transition-colors duration-200 transform hover:scale-105"
        >
          Login
        </button>
      </form>
      <p className="mt-6 text-center text-sm text-gray-600">
        Forgot your password? (Feature coming soon!)
      </p>
    </div>
  );
}

export default Login;
