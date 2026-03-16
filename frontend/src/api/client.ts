import axios from "axios"

const baseURL = import.meta.env.VITE_API_URL || "/api"

export const apiClient = axios.create({
  baseURL,
  timeout: 10000,
})
