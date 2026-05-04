/**
 * client.js
 * All HTTP calls to the FastAPI backend.
 * Using /api prefix — Vite dev proxy forwards these to localhost:3000.
 */

import axios from 'axios'

const api = axios.create({
  baseURL: 'http://127.0.0.1:3000/api',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

/**
 * Trigger a new search.
 * Returns fast Greenhouse + Lever results immediately.
 */
export async function triggerSearch({ role, category, location, size }) {
  const response = await api.post('/search', { role, category, location, size })
  return response.data
}

/**
 * Poll for current results.
 * Called every 5 seconds after a search is triggered.
 * Returns all results not in seen_jobs, filtered of dead links.
 */
export async function fetchResults() {
  const response = await api.get('/results')
  return response.data
}

/**
 * Mark a job as permanently seen.
 * Called when user clicks "Open Career Page".
 */
export async function markSeen({ career_url, company_name, job_title }) {
  const response = await api.post('/seen', { career_url, company_name, job_title })
  return response.data
}

/**
 * Get count of permanently seen jobs.
 */
export async function getSeenCount() {
  const response = await api.get('/seen')
  return response.data
}

/**
 * Clear ALL seen jobs (full reset).
 */
export async function clearAllSeen() {
  const response = await api.delete('/seen')
  return response.data
}

/**
 * Remove one specific seen job by ID.
 */
export async function deleteOneSeen(id) {
  const response = await api.delete(`/seen/${id}`)
  return response.data
}
