import { renderHook, act, waitFor } from "@testing-library/react";
import { AuthProvider, useAuth } from "./AuthContext";
import axios from "axios";
import MockAdapter from "axios-mock-adapter";

const mockAxios = new MockAdapter(axios);

describe("AuthContext", () => {
  const mockUser = { user_id: 1, username: "testuser", role: "user" };
  const mockAccessToken = "mock_access_token";
  const mockRefreshToken = "mock_refresh_token";
  const newMockAccessToken = "new_mock_access_token";
  const newMockRefreshToken = "new_mock_refresh_token";

  beforeEach(() => {
    mockAxios.reset();
    // Clear localStorage before each test
    localStorage.clear();
  });

  test("initial state is loading and then not logged in", async () => {
    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider });

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.isLoggedIn).toBe(false);
    expect(result.current.user).toBeNull();
  });

  test("login sets user and tokens", async () => {
    mockAxios.onPost("http://localhost:5000/login").reply(200, {
      access_token: mockAccessToken,
      refresh_token: mockRefreshToken,
      user_id: mockUser.user_id,
      username: mockUser.username,
      role: mockUser.role,
    });

    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider });

    await act(async () => {
      const response = await result.current.login(
        "test@example.com",
        "password",
      );
      expect(response.success).toBe(true);
    });

    expect(result.current.isLoggedIn).toBe(true);
    expect(result.current.user).toEqual(mockUser);
    expect(result.current.accessToken).toBe(mockAccessToken);
    expect(result.current.refreshToken).toBe(mockRefreshToken);
    expect(localStorage.getItem("accessToken")).toBe(mockAccessToken);
    expect(localStorage.getItem("refreshToken")).toBe(mockRefreshToken);
    expect(localStorage.getItem("user")).toBe(JSON.stringify(mockUser));
  });

  test("logout clears user and tokens", async () => {
    // Simulate a logged-in state
    localStorage.setItem("accessToken", mockAccessToken);
    localStorage.setItem("refreshToken", mockRefreshToken);
    localStorage.setItem("user", JSON.stringify(mockUser));

    mockAxios.onPost("http://localhost:5000/logout").reply(200);

    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider });

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.isLoggedIn).toBe(true);

    await act(async () => {
      await result.current.logout();
    });

    expect(result.current.isLoggedIn).toBe(false);
    expect(result.current.user).toBeNull();
    expect(result.current.accessToken).toBeNull();
    expect(result.current.refreshToken).toBeNull();
    expect(localStorage.getItem("accessToken")).toBeNull();
    expect(localStorage.getItem("refreshToken")).toBeNull();
    expect(localStorage.getItem("user")).toBeNull();
  });

  test("refreshAuthToken gets new tokens", async () => {
    localStorage.setItem("accessToken", "expired_access_token");
    localStorage.setItem("refreshToken", mockRefreshToken);
    localStorage.setItem("user", JSON.stringify(mockUser));

    mockAxios.onPost("http://localhost:5000/refresh").reply(200, {
      access_token: newMockAccessToken,
      refresh_token: newMockRefreshToken,
    });

    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider });

    await waitFor(() => expect(result.current.loading).toBe(false));

    let newAccessToken;
    await act(async () => {
      newAccessToken = await result.current.refreshAuthToken();
    });

    expect(newAccessToken).toBe(newMockAccessToken);
    expect(result.current.accessToken).toBe(newMockAccessToken);
    expect(result.current.refreshToken).toBe(newMockRefreshToken);
    expect(localStorage.getItem("accessToken")).toBe(newMockAccessToken);
    expect(localStorage.getItem("refreshToken")).toBe(newMockRefreshToken);
  });

  test("refreshAuthToken logs out if refresh fails", async () => {
    localStorage.setItem("accessToken", "expired_access_token");
    localStorage.setItem("refreshToken", mockRefreshToken);
    localStorage.setItem("user", JSON.stringify(mockUser));

    mockAxios.onPost("http://localhost:5000/refresh").reply(401);

    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider });

    await waitFor(() => expect(result.current.loading).toBe(false));

    await act(async () => {
      await result.current.refreshAuthToken();
    });

    expect(result.current.isLoggedIn).toBe(false);
    expect(result.current.user).toBeNull();
    expect(localStorage.getItem("accessToken")).toBeNull();
  });
});
