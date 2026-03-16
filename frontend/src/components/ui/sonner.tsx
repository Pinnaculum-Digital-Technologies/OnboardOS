import { Toaster as SonnerToaster } from "sonner"

export function Toaster() {
  return (
    <SonnerToaster
      closeButton
      position="top-right"
      richColors
      theme="dark"
      toastOptions={{
        style: {
          background: "rgba(7, 15, 30, 0.92)",
          border: "1px solid rgba(148, 163, 184, 0.18)",
          color: "#e2e8f0",
          boxShadow: "0 18px 48px rgba(2, 6, 23, 0.45)",
        },
      }}
    />
  )
}
