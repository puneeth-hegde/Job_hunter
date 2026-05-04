/**
 * JobCard.jsx
 * One job listing. One button only — Open Career Page.
 * Clicking opens the URL and permanently marks the job as seen.
 *
 * Source badge colors:
 *   greenhouse — green
 *   lever      — purple
 *   serp       — blue
 *   apify      — orange
 *
 * Verification badge:
 *   0 (pending) — gray "Checking..."
 *   1 (live)    — green "✓ Link works"
 *   2 (dead)    — never shown (filtered out by backend)
 *
 * HONEST NOTE displayed in UI:
 *   "Link works" means the URL returns 200.
 *   It does NOT mean the role is still open.
 */

const SOURCE_STYLES = {
  greenhouse: 'bg-emerald-900 text-emerald-300 border-emerald-700',
  lever:      'bg-purple-900 text-purple-300 border-purple-700',
  serp:       'bg-blue-900 text-blue-300 border-blue-700',
  apify:      'bg-orange-900 text-orange-300 border-orange-700',
}

const SOURCE_LABELS = {
  greenhouse: '🟢 Greenhouse',
  lever:      '🟣 Lever',
  serp:       '🔵 SerpAPI',
  apify:      '🟠 Apify',
}

export default function JobCard({ job, onOpen }) {
  const sourceStyle = SOURCE_STYLES[job.source] || 'bg-slate-700 text-slate-300 border-slate-600'
  const sourceLabel = SOURCE_LABELS[job.source] || job.source || 'Unknown'

  const verificationBadge = job.is_verified === 1
    ? <span className="text-xs text-emerald-400">✓ Link works</span>
    : <span className="text-xs text-slate-500 animate-pulse">⟳ Checking link...</span>

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-xl p-5
                    hover:border-slate-500 transition-colors group">
      {/* Header row: company + source badge */}
      <div className="flex items-start justify-between mb-2">
        <h3 className="font-semibold text-slate-100 text-lg leading-tight">
          {job.company_name || 'Unknown Company'}
        </h3>
        <span className={`text-xs px-2 py-1 rounded-md border font-medium ml-2 shrink-0 ${sourceStyle}`}>
          {sourceLabel}
        </span>
      </div>

      {/* Job title */}
      <p className="text-sky-400 font-medium mb-1">
        {job.job_title || 'Job Opening'}
      </p>

      {/* Location + verification */}
      <div className="flex items-center gap-3 mb-4 text-sm text-slate-400">
        {job.location && (
          <span>📍 {job.location}</span>
        )}
        {verificationBadge}
      </div>

      {/* Previous history: where this job was seen in earlier searches */}
      {job.history && job.history.length > 0 && (
        <div className="text-xs text-slate-400 mt-3 space-x-2">
          <strong className="block text-slate-300 mb-1">Previously seen:</strong>
          <div className="flex flex-wrap gap-2">
            {job.history.map((h, i) => (
              <span key={`${job.career_url}-hist-${i}`} className="px-2 py-1 rounded-md bg-slate-700 text-slate-300 text-xs">
                {h.source || 'unknown'}{h.found_at ? ` • ${new Date(h.found_at).toLocaleString()}` : ''}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* CTA button — the only action */}
      <button
        onClick={() => onOpen(job)}
        className="w-full py-2.5 bg-sky-700 hover:bg-sky-600 active:scale-95
                   text-white font-semibold rounded-lg transition-all
                   group-hover:bg-sky-600"
      >
        🔗 Open Career Page
      </button>
    </div>
  )
}
