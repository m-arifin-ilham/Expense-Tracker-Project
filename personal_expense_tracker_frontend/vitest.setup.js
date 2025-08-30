// vitest.setup.js
import "@testing-library/jest-dom"; // For extended matchers

// Mock window.alert to prevent "Not implemented" errors in JSDOM
global.alert = vi.fn(); // Use vi.fn() from Vitest

// Mock ResizeObserver for recharts
global.ResizeObserver = vi.fn().mockImplementation(() => ({
  // Use vi.fn() from Vitest
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));

// Mock import.meta.env for Vitest (though Vitest often handles this better natively)
// This ensures VITE_ prefixed env vars are available in tests
import.meta.env.VITE_SALES_API_URL = "http://localhost:5001";
import.meta.env.VITE_PRODUCT_CATALOG_API_URL = "http://localhost:8000/api";
import.meta.env.VITE_USER_MANAGEMENT_API_URL = "http://localhost:5000";

// Optional: Mock localStorage if tests need to control its behavior
// const localStorageMock = (() => {
//   let store = {};
//   return {
//     getItem: (key) => store[key] || null,
//     setItem: (key, value) => { store[key] = value.toString(); },
//     clear: () => { store = {}; },
//     removeItem: (key) => { delete store[key]; }
//   };
// })();
// Object.defineProperty(window, 'localStorage', { value: localStorageMock });
