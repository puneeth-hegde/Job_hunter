/**
 * SearchPanel.jsx
 * Role input, category dropdown, location dropdown, size toggle.
 */

const CATEGORIES = [
  { value: 'any', label: 'Any Category' },
  { value: 'fintech', label: 'Fintech' },
  { value: 'edtech', label: 'Edtech' },
  { value: 'saas', label: 'SaaS' },
  { value: 'ecommerce', label: 'Ecommerce' },
  { value: 'foodtech', label: 'Foodtech' },
  { value: 'healthtech', label: 'Healthtech' },
  { value: 'devtools', label: 'Dev Tools' },
]

const LOCATIONS = [
  { value: 'Bangalore', label: 'Bangalore' },
  { value: 'Mumbai', label: 'Mumbai' },
  { value: 'Delhi', label: 'Delhi' },
  { value: 'Hyderabad', label: 'Hyderabad' },
  { value: 'Chennai', label: 'Chennai' },
  { value: 'Remote', label: 'Remote' },
  { value: 'any', label: 'Any Location' },
]

const SIZES = [
  { value: 'any', label: 'Any' },
  { value: 'startup', label: 'Startup' },
  { value: 'midsize', label: 'Mid' },
  { value: 'enterprise', label: 'Enterprise' },
]

const EXPERIENCES = [
  { value: 'any', label: 'Any Level' },
  { value: 'entry', label: 'Entry Level (0-2 yrs)' },
  { value: 'mid', label: 'Mid Level (2-5 yrs)' },
  { value: 'senior', label: 'Senior (5+ yrs)' },
]

export default function SearchPanel({
  role, setRole,
  category, setCategory,
  location, setLocation,
  size, setSize,
  experience, setExperience,
  onSearch,
  isSearching,
}) {
  const handleKey = (e) => {
    if (e.key === 'Enter') onSearch()
  }

  return (
    <div className="bg-slate-800 rounded-xl p-6 border border-slate-700">
      {/* Role input */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-slate-400 mb-1">
          Role / Job Title
        </label>
        <input
          type="text"
          value={role}
          onChange={e => setRole(e.target.value)}
          onKeyDown={handleKey}
          placeholder="e.g. Backend Engineer, Product Manager, Data Scientist"
          className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-2.5
                     text-slate-100 placeholder-slate-500 focus:outline-none
                     focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
        />
      </div>

      {/* Category + Location */}
      <div className="grid grid-cols-2 gap-4 mb-4">
        <div>
          <label className="block text-sm font-medium text-slate-400 mb-1">
            Category
          </label>
          <select
            value={category}
            onChange={e => setCategory(e.target.value)}
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-3 py-2.5
                       text-slate-100 focus:outline-none focus:border-sky-500"
          >
            {CATEGORIES.map(c => (
              <option key={c.value} value={c.value}>{c.label}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-400 mb-1">
            Location
          </label>
          <select
            value={location}
            onChange={e => setLocation(e.target.value)}
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-3 py-2.5
                       text-slate-100 focus:outline-none focus:border-sky-500"
          >
            {LOCATIONS.map(l => (
              <option key={l.value} value={l.value}>{l.label}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Experience + Size */}
      <div className="grid grid-cols-2 gap-4 mb-4">
        <div>
          <label className="block text-sm font-medium text-slate-400 mb-1">
            Experience Level
          </label>
          <select
            value={experience}
            onChange={e => setExperience(e.target.value)}
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-3 py-2.5
                       text-slate-100 focus:outline-none focus:border-sky-500"
          >
            {EXPERIENCES.map(e => (
              <option key={e.value} value={e.value}>{e.label}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-400 mb-1">
            Company Size
          </label>
          <select
            value={size}
            onChange={e => setSize(e.target.value)}
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-3 py-2.5
                       text-slate-100 focus:outline-none focus:border-sky-500"
          >
            {SIZES.map(s => (
              <option key={s.value} value={s.value}>{s.label}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Search button */}
      <button
        onClick={onSearch}
        disabled={isSearching}
        className={`w-full py-3 rounded-lg font-semibold text-white transition-all text-lg
          ${isSearching
            ? 'bg-slate-600 cursor-not-allowed'
            : 'bg-sky-600 hover:bg-sky-500 active:scale-95'
          }`}
      >
        {isSearching ? '🔍 Searching all sources...' : '🔍 Search Jobs'}
      </button>
    </div>
  )
}
