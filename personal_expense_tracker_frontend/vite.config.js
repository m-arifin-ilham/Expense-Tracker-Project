// vite.config.js
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    // Add this Vitest configuration block
    globals: true, // Enables global APIs like describe, test, expect
    environment: "jsdom", // Use JSDOM for browser-like environment
    setupFiles: "./vitest.setup.js", // Path to your setup file
    css: false, // Disable CSS processing for tests
    // You can add more configurations here as needed
  },
});
