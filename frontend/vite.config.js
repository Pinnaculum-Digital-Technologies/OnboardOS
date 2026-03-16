import path from "path";
import react from "@vitejs/plugin-react";
import { tanstackRouter } from "@tanstack/router-plugin/vite";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";
export default defineConfig({
    plugins: [tanstackRouter({ target: "react", autoCodeSplitting: true }), react(), tailwindcss()],
    resolve: {
        alias: {
            "@": path.resolve(__dirname, "./src"),
        },
    },
    server: {
        port: 3003,
        proxy: {
            "/api": {
                target: "http://localhost:7000",
                changeOrigin: true,
            },
            "/ws": {
                target: "ws://localhost:7000",
                ws: true,
                changeOrigin: true,
            },
        },
    },
});
