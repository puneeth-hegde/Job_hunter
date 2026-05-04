/**
 * Dashboard.jsx
 * The single page of the entire application.
 * Assembles SearchPanel → SourceBar → JobList.
 */

import { useSearch } from '../hooks/useSearch.js'
import SearchPanel from '../components/SearchPanel.jsx'
import SourceBar from '../components/SourceBar.jsx'
import JobList from '../components/JobList.jsx'

export default function Dashboard() {
  const {
    role, setRole,
    category, setCategory,
    location, setLocation,
    size, setSize,
    experience, setExperience,
    results,
    isSearching,
    hasSearched,
    error,
    seenCount,
    sourcesComplete,
    search,
    openJob,
    clearSeen,
  } = useSearch()

  return (
    <div className="min-h-screen bg-slate-900">
      {/* Navbar */}
      <header className="bg-slate-800 border-b border-slate-700 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">🎯</span>
            <div>
              <h1 className="text-xl font-bold text-white">Job Hunter</h1>
              <p className="text-xs text-slate-400">Never see the same listing twice</p>
            </div>
          </div>
          <div className="text-sm text-slate-500">
            {seenCount > 0 && `${seenCount} jobs permanently hidden`}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-6 space-y-4">
        {/* Search filters */}
        <SearchPanel
          role={role} setRole={setRole}
          category={category} setCategory={setCategory}
          location={location} setLocation={setLocation}
          size={size} setSize={setSize}
          experience={experience} setExperience={setExperience}
          onSearch={search}
          isSearching={isSearching}
        />

        {/* Error display */}
        {error && (
          <div className="bg-red-900/50 border border-red-700 rounded-xl px-5 py-3
                          text-red-300 text-sm">
            ⚠️ {error}
          </div>
        )}

        {/* Source status bar — only shown after first search */}
        {hasSearched && (
          <SourceBar
            sourcesComplete={sourcesComplete}
            resultCount={results.length}
            seenCount={seenCount}
            onClearSeen={clearSeen}
          />
        )}

        {/* Results grid */}
        <JobList
          results={results}
          onOpen={openJob}
          isSearching={isSearching}
          hasSearched={hasSearched}
        />
      </main>

      {/* Footer with honest limitation note */}
      {hasSearched && (
        <footer className="max-w-7xl mx-auto px-6 py-8">
          <p className="text-xs text-slate-600 text-center">
            "Link works" means the URL returns HTTP 200 — not that the role is still open.
            Some platforms show "role closed" pages that still return 200.
            Always check the actual job page.
          </p>
        </footer>
      )}
    </div>
  )
}
