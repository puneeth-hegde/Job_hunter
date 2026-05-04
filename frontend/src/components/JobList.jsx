/**
 * JobList.jsx
 * Renders the grid of JobCard components.
 * Handles empty states clearly.
 */

import JobCard from './JobCard.jsx'

export default function JobList({ results, onOpen, isSearching, hasSearched }) {
  // Initial state — no search yet
  if (!hasSearched) {
    return (
      <div className="text-center py-20 text-slate-500">
        <div className="text-5xl mb-4">🎯</div>
        <p className="text-lg">Enter a role and click Search Jobs.</p>
        <p className="text-sm mt-2">Greenhouse and Lever results appear in seconds.</p>
      </div>
    )
  }

  // Searching, no results yet
  if (isSearching && results.length === 0) {
    return (
      <div className="text-center py-20 text-slate-500">
        <div className="text-5xl mb-4 animate-spin">⚙️</div>
        <p className="text-lg">Searching Greenhouse and Lever...</p>
        <p className="text-sm mt-2">SerpAPI and Apify results will follow.</p>
      </div>
    )
  }

  // No results after search
  if (!isSearching && results.length === 0) {
    return (
      <div className="text-center py-20 text-slate-500">
        <div className="text-5xl mb-4">🔍</div>
        <p className="text-lg">No new jobs found for these filters.</p>
        <p className="text-sm mt-2">
          Try broader filters — different location, "Any" category, or "Any" size.
        </p>
        <p className="text-sm mt-1">
          All matching jobs may already be in your seen list.
        </p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
      {results.map(job => (
        <JobCard key={job.id} job={job} onOpen={onOpen} />
      ))}

      {/* Streaming indicator — more results may be coming */}
      {isSearching && (
        <div className="border border-dashed border-slate-600 rounded-xl p-5
                        flex items-center justify-center text-slate-500 text-sm">
          <span className="animate-pulse">⏳ Loading more results...</span>
        </div>
      )}
    </div>
  )
}
