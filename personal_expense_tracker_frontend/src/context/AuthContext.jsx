// src/context/AuthContext.jsx
import React, { createContext, useState, useEffect, useContext } from "react";
import axios from "axios";

const USER_MANAGEMENT_API_URL = import.meta.env.VITE_USER_MANAGEMENT_API_URL;

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [accessToken, setAccessToken] = useState(null);
  const [refreshToken, setRefreshToken] = useState(null);
  const [loading, setLoading] = useState(true);

  const authAxios = axios.create({
    baseURL: USER_MANAGEMENT_API_URL,
  });

  useEffect(() => {
    const storedAccessToken = localStorage.getItem("accessToken");
    const storedRefreshToken = localStorage.getItem("refreshToken");
    const storedUser = localStorage.getItem("user");

    if (storedAccessToken && storedRefreshToken && storedUser) {
      setAccessToken(storedAccessToken);
      setRefreshToken(storedRefreshToken);
      setUser(JSON.parse(storedUser));
    }
    setLoading(false);
  }, []);

  const login = async (username_or_email, password) => {
    try {
      const response = await authAxios.post("/login", {
        username_or_email,
        password,
      });
      const { access_token, refresh_token, user_id, role, username } =
        response.data;

      setAccessToken(access_token);
      setRefreshToken(refresh_token);
      setUser({ user_id, username, role });
      localStorage.setItem("accessToken", access_token);
      localStorage.setItem("refreshToken", refresh_token);
      localStorage.setItem("user", JSON.stringify({ user_id, username, role }));

      return { success: true };
    } catch (err) {
      console.error("Login failed:", err.response?.data || err.message);
      return {
        success: false,
        error: err.response?.data?.message || "Login failed",
      };
    }
  };

  const logout = async () => {
    try {
      if (refreshToken) {
        await authAxios.post(
          "/logout",
          { refresh_token: refreshToken },
          {
            headers: { Authorization: `Bearer ${accessToken}` },
          },
        );
      }
    } catch (err) {
      console.error(
        "Logout API call failed, but clearing local tokens:",
        err.response?.data || err.message,
      );
    } finally {
      setAccessToken(null);
      setRefreshToken(null);
      setUser(null);
      localStorage.removeItem("accessToken");
      localStorage.removeItem("refreshToken");
      localStorage.removeItem("user");
    }
  };

  const refreshAuthToken = async () => {
    if (!refreshToken) {
      console.warn("No refresh token available to refresh.");
      return null;
    }
    try {
      const response = await authAxios.post("/refresh", {
        refresh_token: refreshToken,
      });
      const { access_token: newAccessToken, refresh_token: newRefreshToken } =
        response.data;

      setAccessToken(newAccessToken);
      setRefreshToken(newRefreshToken);

      console.log("New tokens has been set");
      localStorage.setItem("accessToken", newAccessToken);
      localStorage.setItem("refreshToken", newRefreshToken);
      return newAccessToken;
    } catch (err) {
      console.error("Token refresh failed:", err.response?.data || err.message);
      logout();
      return null;
    }
  };

  const authContextValue = {
    user,
    accessToken,
    refreshToken,
    isLoggedIn: !!user,
    loading,
    login,
    logout,
    refreshAuthToken,
  };

  return (
    <AuthContext.Provider value={authContextValue}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  return useContext(AuthContext);
};
