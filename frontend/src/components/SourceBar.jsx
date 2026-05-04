/**
 * SourceBar.jsx
 * Shows which sources have completed and contributed results.
 * Updates live as results stream in from background tasks.
 */

const SOURCES = [
  { key: 'greenhouse', label: 'Greenhouse', color: 'text-emerald-400' },
  { key: 'lever',      label: 'Lever',      color: 'text-purple-400' },
  { key: 'serp',       label: 'SerpAPI',    color: 'text-blue-400' },
  { key: 'apify',      label: 'Apify',      color: 'text-orange-400' },
]

export default function SourceBar({ sourcesComplete, resultCount, seenCount, onClearSeen }) {
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-xl px-5 py-3
                    flex flex-wrap items-center justify-between gap-3">
      {/* Source indicators */}
      <div className="flex flex-wrap items-center gap-4">
        <span className="text-sm text-slate-500 font-medium">Sources:</span>
        {SOURCES.map(s => (
          <span key={s.key} className={`text-sm font-medium ${s.color}`}>
            {sourcesComplete[s.key] ? '✅' : '⏳'} {s.label}
          </span>
        ))}
      </div>

      {/* Counts + clear button */}
      <div className="flex items-center gap-4">
        <span className="text-sm text-slate-300">
          <span className="font-semibold text-white">{resultCount}</span> new jobs
        </span>
        {seenCount > 0 && (
          <>
            <span className="text-sm text-slate-500">
              {seenCount} hidden (seen)
            </span>
            <button
              onClick={onClearSeen}
              className="text-xs text-slate-400 hover:text-red-400 transition-colors
                         underline underline-offset-2"
            >
              Clear seen
            </button>
          </>
        )}
      </div>
    </div>
  )
}
