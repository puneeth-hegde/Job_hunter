# Job Hunter - Complete Job Search Aggregator

A comprehensive job search tool that searches across the entire internet for new job openings from multiple sources simultaneously. Never see the same job twice.

## What This Tool Does

Enter a role, category, location, company size, and experience level. Job Hunter searches multiple sources in parallel and shows you real job openings directly on company career pages. Every job you click is permanently marked as seen and never appears again.

Sources searched:
- Greenhouse Direct API (fast, 2-5 seconds) - 70+ companies
- Lever Direct API (fast, 2-5 seconds) - 60+ companies  
- Job Boards (medium, 15-30 seconds) - Indeed, LinkedIn, Glassdoor, AngelList, Stack Overflow
- SerpAPI (medium, 5-15 seconds) - Google search for ATS platforms and career pages
- Apify Web Scraping (slow, 30-90 seconds) - Enterprise career pages and custom job pages
- Career Site Discovery (15-30 seconds) - Direct tech company and startup career pages

## Key Features

- Comprehensive multi-source searching across the entire internet
- Parallel search execution - results appear as they complete
- Permanent job history - clicked jobs never appear again
- Session-based results - unclicked results may reappear if they match
- Experience level filtering (entry, mid, senior, any)
- Location and company size filtering
- Industry category filtering
- URL verification - checks if links are live (HTTP 200)
- No application tracking - focus on finding opportunities
- Simple one-button interface

## Project Structure

```
job-hunter/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── SearchPanel.jsx       (Filter inputs)
│   │   │   ├── JobCard.jsx           (Single result card)
│   │   │   ├── JobList.jsx           (Grid of cards)
│   │   │   ├── SourceBar.jsx         (Search progress indicator)
│   │   ├── pages/
│   │   │   └── Dashboard.jsx         (Main page)
│   │   ├── hooks/
│   │   │   └── useSearch.js          (Search state and polling logic)
│   │   ├── api/
│   │   │   └── client.js             (Axios HTTP client)
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── package.json
│
├── backend/
│   ├── main.py                       (FastAPI app, CORS, middleware)
│   ├── database.py                   (Async SQLAlchemy setup)
│   ├── models.py                     (SQLAlchemy ORM definitions)
│   ├── schemas.py                    (Pydantic request/response schemas)
│   ├── seed_companies.py             (One-time company registry setup)
│   ├── routers/
│   │   ├── search.py                 (POST /api/search)
│   │   ├── results.py                (GET /api/results)
│   │   └── seen.py                   (Manage seen jobs)
│   ├── services/
│   │   ├── greenhouse_service.py     (Greenhouse API calls)
│   │   ├── lever_service.py          (Lever API calls)
│   │   ├── serp_service.py           (SerpAPI integration)
│   │   ├── apify_service.py          (Apify web scraping)
│   │   ├── job_boards_service.py     (Job board aggregation)
│   │   ├── career_sites_service.py   (Career site discovery)
│   │   ├── aggregator.py             (Orchestrate all sources)
│   │   ├── url_verifier.py           (Link status verification)
│   │   ├── company_registry.py       (Company ATS info)
│   │   └── query_builder.py          (Search query construction)
│   ├── requirements.txt
│   ├── .env.example
│   └── .env (Git ignored - not in repo)
│
├── .gitignore
└── job_hunter.db (Git ignored - local SQLite database)
```

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | React 18 + Vite 8 | Fast, modern single-page application |
| Styling | Tailwind CSS 3 | Utility-first CSS with no separate files |
| Frontend HTTP | Axios 1.7 | Clean promise-based HTTP client |
| Backend | Python 3.12 + FastAPI 0.111 | Async-native API framework |
| Database | SQLite + SQLAlchemy 2.0 | Zero-setup async-compatible DB |
| Validation | Pydantic 2.7 | Request/response validation |
| Job Source 1 | Greenhouse Public API | Free unlimited API access |
| Job Source 2 | Lever Public API | Free unlimited API access |
| Job Source 3 | SerpAPI | 100 searches/month free tier |
| Job Source 4 | Apify | $5/month free credits |
| HTTP Client | httpx 0.27 | Async HTTP with timeout handling |
| Server | Uvicorn 0.29 | ASGI server for FastAPI |
| Config | python-dotenv 1.0 | Environment variable management |

## Setup Instructions

### Prerequisites

- Python 3.10 or higher
- Node.js 16+ with npm
- (Optional) uv package manager for Python

### Step 1 - Get Free API Keys

Action required: Obtain API keys from two services (both free, no credit card needed).

**SerpAPI** - For global job board searching
1. Visit https://serpapi.com
2. Sign up for free account
3. Copy your API key from the dashboard

**Apify** - For enterprise career page scraping
1. Visit https://apify.com
2. Sign up for free account
3. Navigate to Settings > Integrations > API key
4. Copy your API key

### Step 2 - Backend Installation

Using uv (recommended):
```bash
cd backend
uv sync
cp .env.example .env
# Edit .env and add your SERP_API_KEY and APIFY_API_KEY
uv run python -m seed_companies
uv run python run.py
```

Using traditional virtualenv:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your SERP_API_KEY and APIFY_API_KEY
python -m seed_companies
python run.py
# Or from repo root: uvicorn backend.main:app --reload --port 3000
```

Backend starts on http://127.0.0.1:3000
API docs available at http://127.0.0.1:3000/docs

Important: The seed_companies.py step must run ONCE per new database to populate the company registry with Greenhouse and Lever tokens.

### Step 3 - Frontend Installation

```bash
cd frontend
npm install
npm run dev
```

Frontend starts on http://localhost:5173

### Step 4 - Test the Application

1. Open http://localhost:5173 in your browser
2. Enter search criteria (e.g., role="Backend Engineer", category="SaaS", location="Remote")
3. Click "Search Jobs"
4. Results will appear in stages as each source completes
5. Click "Open Career Page" on any job to visit it
6. Job is automatically marked as seen and hidden from future searches

## How to Use the Application

### Search Workflow

1. Enter a job title in the Role field (e.g., "Backend Engineer", "Product Manager", "Data Scientist")
2. Select Category: Fintech, SaaS, EdTech, HealthTech, DevTools, E-commerce, or any
3. Select Location: Bangalore, Mumbai, Delhi, Hyderabad, Chennai, Remote, or any
4. Select Company Size: Startup, Midsize, Enterprise, or any
5. Select Experience Level: Entry (0-2 years), Mid (2-5 years), Senior (5+ years), or any
6. Click "Search Jobs"

### Results Display

Results appear in stages:
- Greenhouse + Lever results: 2-5 seconds (if company registry is seeded)
- Job board results: 15-30 seconds
- Career site results: 15-30 seconds  
- SerpAPI results: 5-15 seconds
- Apify results: 30-90 seconds

Each result shows:
- Company name
- Job title
- Location
- Source (Greenhouse, Indeed, LinkedIn, etc.)
- Link status: Green (verified live), Gray (pending verification)
- Click "Open Career Page" to visit

### Important Behavior

Clicked jobs: Permanently hidden
- Jobs you click open are saved to the seen_jobs database table
- They will never appear in any future search
- Only cleared manually using the "Clear All Seen" button

Unclicked jobs: Session-scoped results
- Search results you don't click are temporary
- They may reappear in later searches if they still match your criteria
- This is normal behavior - results are re-searched each time

## Database Schema

### search_results Table
Stores current search session results. Cleared at the start of each new search.
- id (primary key)
- search_session_id (links to search session)
- company_name (text)
- job_title (text)
- location (text)
- career_url (unique per session)
- source (greenhouse|lever|indeed|linkedin|etc)
- is_verified (0=pending, 1=verified live, 2=dead link)
- experience_level (entry|mid|senior|any)
- salary_range (optional)
- found_at (timestamp)

### seen_jobs Table
Permanent blacklist of job URLs you have visited. Never expires except via manual clear.
- id (primary key)
- career_url (unique)
- company_name
- job_title
- first_seen (timestamp)

### company_registry Table
All companies with Greenhouse and Lever ATS information.
- id (primary key)
- name (company name)
- ats (greenhouse or lever)
- token (Greenhouse board token)
- slug (Lever company slug)
- categories (JSON array string)
- locations (JSON array string)
- size (startup|midsize|enterprise)
- verified (1=token confirmed working, 0=unverified)
- added_at (timestamp)

### search_session Table
Per-search state tracking for background tasks.
- id (primary key)
- serp_done (1=SerpAPI finished)
- apify_done (1=Apify finished)
- serp_skipped (1=API key missing)
- apify_skipped (1=API key missing)
- started_at (timestamp)

### search_cooldown Table
Rate limiting to prevent burning API credits.
- id (primary key)
- searched_at (timestamp of last search)

## Company Registry and Seeding

### Why Seeding Exists

The seed_companies.py script populates the company_registry table with Greenhouse and Lever company tokens/slugs. This enables the "fast path" that returns results in 2-5 seconds.

### Is Seeding Required?

No, it is optional:
- Without seeding: You get 70-140 results from job boards and career site discovery
- With seeding: You get immediate results from 70 tech companies via their direct ATS, then job boards arrive later

### How to Run Seeding

One-time setup per new database:
```bash
cd backend
python -m seed_companies
```

This script:
1. Reads the GREENHOUSE_COMPANIES and LEVER_COMPANIES tuples
2. Verifies each token/slug is live by making test API calls
3. Inserts verified companies into the company_registry database table
4. Marks them as verified=1 so they are used in fast path searches

### Adding More Companies

Edit backend/seed_companies.py:
1. Find a company's Greenhouse token: Visit https://boards.greenhouse.io/{token} and confirm you see a jobs page
2. Find a company's Lever slug: Visit https://jobs.lever.co/{slug} and confirm you see a jobs page
3. Add the company to GREENHOUSE_COMPANIES or LEVER_COMPANIES tuple
4. Run python -m seed_companies again

## Search Coverage

### Greenhouse Integrated Companies (70+)
Google, Microsoft, Amazon, Apple, Meta, Netflix, PayPal, Razorpay, CRED, Freshworks, Zendesk, Stripe, Shopify, Figma, Notion, Canva, Airbnb, Uber, and more.

### Lever Integrated Companies (60+)
PhonePe, Paytm, Meesho, Zepto, Figma, Notion, Canva, Airbnb, Uber, Dripkit, Fibe, Appsrhino, and many others.

### Job Board Platforms
- Indeed.com (indeed search engine)
- LinkedIn.com/jobs (professional network jobs)
- Glassdoor.com (reviews + salary data)
- AngelList (startup job board)
- Built.in (tech job aggregator)
- Stack Overflow (developer jobs)
- We Work Remotely (remote jobs)
- RemoteOK (remote work board)

### Geographic Coverage
- Primary: India (Bangalore, Mumbai, Delhi, Hyderabad, Chennai, Pune, Remote)
- Secondary: Worldwide through job board and SerpAPI searches
- No geographic limitations on SerpAPI and Apify searches

### Industry Categories Supported
- Fintech (Finance/Banking)
- SaaS (Software as a Service)
- EdTech (Education Technology)
- HealthTech (Healthcare Technology)
- DevTools (Developer Tools)
- E-commerce (Online Retail)
- Any (cross-category search)

## API Endpoints

### POST /api/search
Trigger a new job search.
- Request body: role, category, location, size, experience
- Response: status, fast_results (immediate), message

### GET /api/results
Fetch current search results with source completion status.
- Response: results (list), total (count), sources_complete (status dict)

### GET /api/results/health
Health check endpoint.
- Response: {"status": "ok"}

### GET /api/seen
Get count of jobs marked as seen.
- Response: {"count": integer}

### POST /api/seen
Mark a job URL as seen (permanently hide it).
- Request body: career_url
- Response: {"marked": true}

### DELETE /api/seen
Clear all seen jobs (reset the blacklist).
- Response: {"cleared": true}

## Cost Analysis

| Service | Free Tier | Cost | Notes |
|---------|-----------|------|-------|
| Greenhouse API | Unlimited | 0 | No API key required |
| Lever API | Unlimited | 0 | No API key required |
| SerpAPI | 100 searches/month | 0 (basic tier) | 2 credits per search = 50 real searches/month |
| Apify | $5/month credits | 0 | Approximately 0.001 per result |
| SQLite | Unlimited | 0 | Local file-based database |
| Frontend Hosting | N/A | Varies | Can be deployed to Vercel, Netlify, etc. |
| Backend Hosting | N/A | Varies | Can be deployed to Railway, Render, Heroku, etc. |

Total monthly cost: $0 to $5 depending on Apify usage intensity.

## Known Limitations and Clarifications

| Limitation | Reality | Impact |
|-----------|---------|--------|
| "Link works" badge | URL returns HTTP 200, not that job is open | Some ATS show "role closed" pages with HTTP 200 |
| SerpAPI results | Google caps results to ~10 per page | We paginate to page 2 (2 credits per search) |
| Apify speed | Scraping takes 30-90 seconds normally | Results appear automatically as scraping completes |
| Company registry size | Starts with 130 verified companies | Add more by editing seed_companies.py |
| Greenhouse token accuracy | Wrong token returns empty silently | Seed script verifies each token before inserting |
| Session-scoped results | Unclicked jobs may reappear | This is expected behavior, not a bug |
| Permanent seen jobs | Clicked jobs are never shown again | Only cleared manually with "Clear All Seen" |
| Geographic limits on SERP | India-focused searches may be biased | Global search via SerpAPI has no limits |

## Security & Privacy Considerations

### API Key Management
- API keys are stored in backend/.env file
- .env is git-ignored and never committed to the repository
- Keys are loaded via python-dotenv at startup
- Keys are passed to external services via HTTPS only
- HTTP request logging does not log full URLs containing keys

### Data Storage
- All search history stored locally in SQLite database
- No data sent to external servers except for job lookups
- Seen jobs are stored locally, not synced anywhere
- No analytics or telemetry

### Authentication
- No user authentication required
- Application is single-user, local only
- Not intended for deployment as multi-user SaaS

### Rate Limiting
- 30-second cooldown between searches to protect API credits
- Rate limits are per-process, not per-user
- SerpAPI and Apify rate limits are handled by those services

## Development

### Running Tests
Backend tests (if added):
```bash
cd backend
pytest
```

### Building for Production

Frontend production build:
```bash
cd frontend
npm run build
```
Output in frontend/dist/ ready for any static host.

Backend production:
```bash
cd backend
uv run gunicorn -w 4 -k uvicorn.workers.UvicornWorker backend.main:app
```

### Common Issues

Port already in use: Backend listens on port 3000
```bash
pkill -f "python3 run.py"
# Then restart: uv run python run.py
```

Missing API keys: Ensure .env file exists with SERP_API_KEY and APIFY_API_KEY
```bash
cd backend
cat .env.example  # See required format
cp .env.example .env
# Edit and add your actual keys
```

Database issues: SQLite database auto-creates on first run
```bash
# To reset database:
rm backend/job_hunter.db
uv run python run.py  # Creates fresh database
python -m seed_companies  # Re-populate if needed
```

Frontend not connecting: Ensure backend is running
```bash
# Check backend is on port 3000
curl http://127.0.0.1:3000/api/health
# Should return: {"status":"ok"}
```

## Future Enhancement Ideas

- Export results to CSV
- Email job digest (weekly)
- Webhook notifications for new jobs
- Job alerts based on saved searches
- Salary range extraction and aggregation
- Application timeline and follow-up tracking
- Multiple user support with authentication
- Browser extension for one-click job saving
- Job description parsing and standardization
- AI-powered job match scoring
- Bulk operations (mark multiple as seen)
- Dark mode
- Mobile app

## Contributing

To contribute improvements:
1. Create a feature branch
2. Make your changes
3. Test thoroughly
4. Submit a pull request with description

## License

MIT License - Free to use, modify, and distribute.

## Support

For issues, questions, or feature requests: Open an issue in the GitHub repository.

## Acknowledgments

Built with:
- FastAPI for the robust async backend
- React and Vite for the responsive frontend
- SQLAlchemy for database abstraction
- Tailwind CSS for styling
- SerpAPI and Apify for web searching and scraping capabilities
