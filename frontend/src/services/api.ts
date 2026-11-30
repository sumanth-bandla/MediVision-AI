// src/services/api.ts
import axios from 'axios'
import { supabase } from './supabase'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 120_000, // 2 minutes for inference
})

// Attach Supabase JWT to every request
api.interceptors.request.use(async (config) => {
  const { data, error } = await supabase.auth.getSession()
  if (error) throw error
  if (data.session?.access_token) {
    config.headers.Authorization = `Bearer ${data.session.access_token}`
  }
  return config
})

// Global error handler
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const message = err.response?.data?.detail || err.message || 'Unknown error'
    console.error('[API Error]', message)
    return Promise.reject(new Error(message))
  }
)

// ── Health ─────────────────────────────────────────────────────────────────
export const getHealth = () => api.get('/api/health')

// ── Models ─────────────────────────────────────────────────────────────────
export const getModels = () => api.get('/api/models')
export const getModelComparison = () => api.get('/api/models/compare')
export const getModelTrainingHistory = (name: string) =>
  api.get(`/api/models/${name}/history`)

// ── Analysis ───────────────────────────────────────────────────────────────
export const analyzeImage = (formData: FormData) =>
  api.post('/api/analyze', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })

// ── History ────────────────────────────────────────────────────────────────
export const getHistory = (params?: { page?: number; limit?: number; model?: string }) =>
  api.get('/api/history', { params })

export const getHistoryItem = (id: string) => api.get(`/api/history/${id}`)
export const deleteHistoryItem = (id: string) => api.delete(`/api/history/${id}`)

// ── Reports ────────────────────────────────────────────────────────────────
export const generateReport = (analysisId: string) =>
  api.post('/api/reports/generate', { analysis_id: analysisId }, { responseType: 'blob' })

// ── Dashboard ──────────────────────────────────────────────────────────────
export const getDashboardStats = () => api.get('/api/dashboard/stats')

// ── Dataset ────────────────────────────────────────────────────────────────
export const getDatasetInfo = () => api.get('/api/dataset/info')
export const getClassDistribution = () => api.get('/api/dataset/distribution')

export default api
