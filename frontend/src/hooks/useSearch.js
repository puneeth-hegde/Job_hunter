/**
 * useSearch.js
 * Central hook for all search state.
 * Manages: search trigger, result polling, seen count, source status.
 */

import { useState, useEffect, useRef, useCallback } from 'react'
import { triggerSearch, fetchResults, markSeen, getSeenCount, clearAllSeen } from '../api/client'

const POLL_INTERVAL_MS = 5000  // Poll results every 5 seconds

export function useSearch() {
  const [role, setRole] = useState('Backend Engineer')
  const [category, setCategory] = useState('any')
  const [location, setLocation] = useState('Bangalore')
  const [size, setSize] = useState('any')
  const [experience, setExperience] = useState('any')

  const [results, setResults] = useState([])
  const [isSearching, setIsSearching] = useState(false)
  const [hasSearched, setHasSearched] = useState(false)
  const [error, setError] = useState(null)
  const [seenCount, setSeenCount] = useState(0)
  const [sourcesComplete, setSourcesComplete] = useState({
    greenhouse: false, lever: false, serp: false, apify: false,
  })

  const pollRef = useRef(null)
  const timeoutRef = useRef(null)

  // ── Load initial seen count on mount ───────────────────────────────────────
  useEffect(() => {
    getSeenCount()
      .then(data => setSeenCount(data.count))
      .catch(() => {})
  }, [])

  // ── Stop polling on unmount ─────────────────────────────────────────────────
  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current)
      if (timeoutRef.current) clearTimeout(timeoutRef.current)
    }
  }, [])

  // ── Poll results ────────────────────────────────────────────────────────────
  const startPolling = useCallback(() => {
    if (pollRef.current) clearInterval(pollRef.current)
    if (timeoutRef.current) clearTimeout(timeoutRef.current)

    pollRef.current = setInterval(async () => {
      try {
        const data = await fetchResults()
        setResults(data.results)
        setSourcesComplete(data.sources_complete)

        // PRIMARY stop condition: all four sources report complete.
        // serp and apify are marked complete when their background task
        // finishes OR when their API key is missing (skipped).
        // This means polling stops within one poll cycle after the
        // background tasks finish — even if they found nothing.
        const allDone = (
          data.sources_complete.greenhouse &&
          data.sources_complete.lever &&
          data.sources_complete.serp &&
          data.sources_complete.apify
        )
        if (allDone) {
          clearInterval(pollRef.current)
          if (timeoutRef.current) clearTimeout(timeoutRef.current)
          setIsSearching(false)
          return
        }

      } catch (err) {
        console.error('Poll error:', err)
      }
    }, POLL_INTERVAL_MS)

    // TERTIARY safety: absolute maximum 3 minutes of polling.
    timeoutRef.current = setTimeout(() => {
      if (pollRef.current) {
        clearInterval(pollRef.current)
        setIsSearching(false)
      }
    }, 3 * 60 * 1000)
  }, [])

  // ── Trigger search ──────────────────────────────────────────────────────────
  const search = useCallback(async () => {
    if (!role.trim()) {
      setError('Please enter a role to search for.')
      return
    }

    setError(null)
    setIsSearching(true)
    setHasSearched(true)
    setResults([])
    setSourcesComplete({ greenhouse: false, lever: false, serp: false, apify: false })

    try {
      const data = await triggerSearch({ role, category, location, size, experience })

      // Show fast results immediately
      if (data.fast_results?.length > 0) {
        setResults(data.fast_results)
        // Update sources that are already done
        setSourcesComplete(prev => ({
          ...prev,
          greenhouse: data.fast_results.some(r => r.source === 'greenhouse'),
          lever: data.fast_results.some(r => r.source === 'lever'),
        }))
      }

      // Begin polling for SerpAPI + Apify results
      startPolling()

    } catch (err) {
      const status = err?.response?.status
      if (status === 429) {
        setError('Please wait 30 seconds before searching again.')
      } else {
        setError('Search failed. Is the backend running? Check http://localhost:8000/api/health')
      }
      setIsSearching(false)
    }
  }, [role, category, location, size, experience, startPolling])

  // ── Open career page + mark seen ───────────────────────────────────────────
  const openJob = useCallback(async (job) => {
    // Open URL in new tab immediately
    window.open(job.career_url, '_blank', 'noopener,noreferrer')

    // Remove card from UI immediately (optimistic update)
    setResults(prev => prev.filter(r => r.id !== job.id))

    // Mark as seen in backend
    try {
      const data = await markSeen({
        career_url: job.career_url,
        company_name: job.company_name,
        job_title: job.job_title,
      })
      setSeenCount(data.count)
    } catch (err) {
      console.error('markSeen failed:', err)
    }
  }, [])

  // ── Clear all seen ──────────────────────────────────────────────────────────
  const clearSeen = useCallback(async () => {
    try {
      await clearAllSeen()
      setSeenCount(0)
    } catch (err) {
      console.error('clearAllSeen failed:', err)
    }
  }, [])

  return {
    // Filter state
    role, setRole,
    category, setCategory,
    location, setLocation,
    size, setSize,
    experience, setExperience,

    // Search state
    results,
    isSearching,
    hasSearched,
    error,
    seenCount,
    sourcesComplete,

    // Actions
    search,
    openJob,
    clearSeen,
  }
}