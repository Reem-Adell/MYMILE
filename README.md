# MYMILE – Full-Stack AI Travel Agent & E-commerce Platform

> **Tagline:** *Your Smile, With You Every Mile.*

**Live demo:** [mymile-frontend-eight.vercel.app](https://mymile-frontend-eight.vercel.app/)

MYMILE is an AI travel companion that turns a few trip details into one connected plan. An **AI agent with tool calling**, running on **Groq**, reads the traveler's description, checks the weather, chooses a matching hotel, and searches **Channel3** for products suited to that specific trip.

Premium travelers can also balance the plan around a total budget and compare stays side by side in interactive **AG Grid** tables.

> **Hackathon demo:** Premium can be activated for free. No payment or card details are required.

---

## 🌟 Key Capabilities & Highlights

1. **AI Travel Planning (Groq):**
   - Plans around destination, dates, group size, purpose (Tourism, Business, Umrah, Other), stay preference and the traveler's own description.
   - Returns a trip summary, a recommended stay with the reasons it fits, and a personalized product selection.
   - If the AI is unavailable, the plan is clearly labelled as non-AI instead of being presented as an AI result.

2. **AI Travel Assistant:**
   - Answers follow-up questions about the current trip, checks its weather, and can search for alternatives such as cheaper hotels.
   - A suggested hotel can be applied to the trip in one click.

3. **Hotel Recommendations:**
   - Uses Google Hotels results through **SerpApi**: real hotels, ratings and listed prices for the traveler's dates.
   - Without a SerpApi key, it uses a curated list for Cairo, Alexandria, Kyoto, Paris and Makkah, with prices marked as estimates. Other destinations show a placeholder with an estimated rate instead of a real hotel.
   - MYMILE does not take bookings; Premium links lead to the provider's website.

4. **Weather Integration:**
   - Current conditions, a forecast of up to 7 days and a packing tip from **Open-Meteo**, with no API key required.

5. **Personalized Travel Products (Channel3):**
   - Trip-specific product picks plus a manual product search. See [Sponsor Integrations](#-sponsor-integrations).

6. **Budget Optimization & Comparison (Premium):**
   - Splits a total USD budget across the stay and spending categories, and updates it when the traveler switches hotels.

7. **Accounts & Saved Trips:**
   - Registration and login with hashed passwords and signed tokens. Account and Premium status are stored in PostgreSQL.
   - Trip requests are saved per account in the browser and can be reopened; the five most recent are kept. Guests can plan trips without an account.

---

## 🤖 AI Integration: Groq

MYMILE's AI features run on **Groq** using the **`openai/gpt-oss-120b`** model, through Groq's OpenAI-compatible API.

| Feature | What Groq does |
|---|---|
| **Trip planning** | Interprets the trip description, chooses the best-fitting hotel, decides which products to search for, selects the relevant results and explains each choice |
| **Travel assistant** | Answers questions about the trip and calls backend tools when it needs current information |

The model works through function calling, with real backend tools:

| Tool | Data source | Available in |
|---|---|---|
| `get_weather_forecast` | Open-Meteo | Planning, assistant |
| `search_hotels` | Google Hotels via SerpApi, or the curated list | Planning, assistant |
| `find_travel_products` | Channel3 | Planning |
| `estimate_budget` | MYMILE budget service | Assistant (Premium) |

**Safeguards**
- The server fixes the destination, dates and plan tier, so the model cannot change them.
- Hotels and products must come from tool results. The prompts forbid inventing prices, ratings or availability.
- Tool calls, response time and output length are limited, and identical plan requests are cached for 24 hours by default.

---

## 🤝 Sponsor Integrations

### Channel3 – Personalized Travel Products
[Channel3](https://www.channel3.ai/) supplies every product shown in MYMILE.

1. The AI reads the trip description, purpose, weather, trip length and shopping preference. For example, a winter city break may call for a warm jacket, while Umrah may call for a prayer mat.
2. It runs up to six focused Channel3 searches per trip.
3. The server removes off-topic results, then the AI picks suitable products and gives a short reason for each.
4. Travelers can also search Channel3 directly from the Explore page.

Names, images, prices and availability come from Channel3; there is no made-up fallback catalog. Everyone can see the recommendations, while **retailer links are a Premium feature**.

### AG Grid – Premium Comparison Dashboard
[AG Grid](https://www.ag-grid.com/) Community powers two Premium tables:
- **Hotel comparison:** search and resize columns, and sort or filter by rating, nightly price and total. Nearby places and amenities are also shown. Choosing a hotel updates the trip and budget.
- **Budget breakdown:** the amount, share and details of each spending category.

---

## ⭐ Free & Premium Plans

| Feature | Free | Premium |
|---|:---:|:---:|
| AI travel planning and assistant | ✅ | ✅ |
| Hotel recommendations and prices | ✅ | ✅ |
| Weather forecast and packing tip | ✅ | ✅ |
| Channel3 recommendations and product search | ✅ | ✅ |
| Budget optimization and breakdown | – | ✅ |
| AG Grid hotel comparison | – | ✅ |
| Hotel booking links, when available | – | ✅ |
| Channel3 retailer links, when available | – | ✅ |

### Hackathon Demo Premium Activation
**No real payment is required.** To try Premium:

1. Create an account or log in.
2. Open **Pricing** and click **Activate Premium Demo**.
3. Premium starts immediately and lasts **30 days**. It remains active after refreshing the page or logging in again.

The price on the pricing page is illustrative during the hackathon.

**How it is protected:** activation requires a valid login and applies only to that account. The backend sets the duration and checks the plan on every request, so changing data in the browser cannot unlock Premium.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph Frontend ["Frontend (React 19 + TypeScript + Tailwind CSS)"]
        UI["Planner, Explore, Assistant, Pricing"]
        AG["AG Grid Hotel & Budget Tables (Premium)"]
    end

    subgraph Backend ["Backend (FastAPI + Pydantic v2)"]
        API["REST API /api"]
        Auth["Authentication & Premium Checks"]

        subgraph AgentEngine ["AI Agent"]
            Planner["Trip Planner"]
            Chat["Travel Assistant"]
        end

        subgraph Tools ["Agent Tools"]
            T_Weather["Weather"]
            T_Hotel["Hotel Search"]
            T_Product["Product Search"]
            T_Budget["Budget Estimate"]
        end
    end

    subgraph External ["External Services"]
        S_LLM["Groq (openai/gpt-oss-120b)"]
        S_Weather["Open-Meteo"]
        S_Hotel["SerpApi (Google Hotels)"]
        S_C3["Channel3"]
        DB[("Neon PostgreSQL")]
    end

    UI --> API
    AG --> API
    API --> Auth
    Auth --> DB
    API --> AgentEngine
    Planner --> Tools
    Chat --> Tools
    AgentEngine --> S_LLM
    T_Weather --> S_Weather
    T_Hotel --> S_Hotel
    T_Product --> S_C3
    AgentEngine -. "plan cache" .-> DB
    Tools -. "hotel and product cache" .-> DB
```

---

## 🛠️ Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS 4, AG Grid Community 33, Axios |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, HTTPX |
| **Authentication** | JWT (`python-jose`), bcrypt password hashing (`passlib`) |
| **Database** | PostgreSQL on Neon, accessed with `psycopg` 3 and a connection pool |
| **AI** | Groq, `openai/gpt-oss-120b`, called through the `openai` Python SDK |
| **External APIs** | Channel3 (products), SerpApi Google Hotels (hotels), Open-Meteo (weather), Wikipedia/Wikimedia (optional destination photos) |
| **Deployment** | Vercel (separate frontend and backend projects), Neon |

---

## 📂 Project Directory Structure

```text
MYMILE/
│
├── frontend/                              # React + TypeScript + Vite
│   ├── public/                            # Favicon
│   ├── src/
│   │   ├── assets/                        # MYMILE logo
│   │   ├── imports/                       # Destination photography
│   │   ├── components/
│   │   │   ├── AgGridHotelComparison.tsx  # Premium hotel comparison
│   │   │   ├── AgGridBudgetTable.tsx      # Premium budget breakdown
│   │   │   └── PremiumDemoActivation.tsx  # Hackathon demo activation
│   │   ├── services/                      # API client, saved trips and view logic
│   │   ├── types/index.ts                 # Shared TypeScript types
│   │   ├── App.tsx                        # Main application and views
│   │   ├── index.css                      # Styles
│   │   └── main.tsx                       # React entry point
│   ├── tests/                             # Frontend tests
│   ├── package.json
│   ├── vite.config.ts                     # Vite config with API proxy to port 8000
│   └── .env.example
│
├── backend/                               # FastAPI application
│   ├── app/
│   │   ├── main.py                        # Application entry point and health check
│   │   ├── agents/                        # Groq client, agent loop, tools and prompts
│   │   ├── api/routes/                    # REST endpoints
│   │   ├── core/                          # Settings, database, security and Premium rules
│   │   ├── schemas/                       # Pydantic request and response models
│   │   ├── services/                      # Channel3, hotels, weather, budget, Premium demo
│   │   └── tools/                         # Tool wrappers and maintenance scripts
│   ├── tests/                             # Backend tests
│   ├── requirements.txt
│   ├── .env.example
│   └── README.md
│
├── run-mymile.bat                         # Starts both servers on Windows
├── start-backend.bat
├── start-frontend.bat
└── README.md
```

---

## 🚀 Setup & Local Execution Guide

### Prerequisites
- **Python** 3.12 (tested version)
- **Node.js** 22.18 or newer, with npm
- A **PostgreSQL** database, such as a free [Neon](https://neon.tech/) project

The commands below use Windows PowerShell. On macOS or Linux, activate the virtual environment with `source venv/bin/activate` and copy files with `cp`.

---

### Step 1: Start the Backend (FastAPI)

1. From the project root, create the environment and install dependencies:
   ```powershell
   cd backend
   python -m venv venv
   .\venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Create your configuration file:
   ```powershell
   Copy-Item .env.example .env
   ```
3. In `backend/.env`, set at least `DATABASE_URL` and `SECRET_KEY`. Generate a secret key with:
   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
4. Start the server. Missing database tables are created automatically:
   ```powershell
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --reload-include .env
   ```
5. Check that it is running:
   - **Health Check:** [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)
   - **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - **ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

### Step 2: Start the Frontend (React + Vite)

1. Open a second terminal in the project root:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
2. Open [http://localhost:5173](http://localhost:5173).

No frontend configuration is needed locally: Vite forwards `/api` requests to the backend on port 8000.

**Windows shortcut:** after both setups are complete, `run-mymile.bat` starts the two servers together.

---

### Running the Tests

```powershell
# Backend (from backend/, with the virtual environment active)
python -m unittest discover -s tests

# Frontend (from frontend/)
npm test
npm run build
```

By default, backend tests use a temporary SQLite database and never use `DATABASE_URL`. Optional PostgreSQL compatibility tests run only when `MYMILE_TEST_DATABASE_URL` is set.

---

## 🔑 Environment Variables & API Configuration

Real values belong only in `.env` files or the hosting provider's settings. `.env` files are ignored by Git and must never be committed.

### Backend (`backend/.env`)

| Variable Name | Purpose | Required? | Notes |
|---|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | **Yes** | From your Neon project |
| `SECRET_KEY` | Signs login tokens | **Yes** | At least 32 random characters |
| `GROQ_API_KEY` | AI planning and assistant | For AI features | [Groq Console](https://console.groq.com/keys) |
| `CHANNEL3_API_KEY` | Product recommendations and search | For products | [Channel3](https://www.channel3.ai/) |
| `HOTEL_API_KEY` | Google Hotels results through SerpApi | Optional | [SerpApi](https://serpapi.com/manage-api-key); otherwise the curated list is used |
| `BACKEND_CORS_ORIGINS` | Allowed frontend addresses, as a JSON list | When deployed | Defaults to the local Vite addresses |
| `ENVIRONMENT` | `development` or `production` | Optional | Treated as production if unset |
| `LLM_PROVIDER` | AI provider | Optional | Defaults to `groq` |
| `GROQ_MODEL` | AI model | Optional | Defaults to `openai/gpt-oss-120b` |
| `PREMIUM_DURATION_DAYS` | Length of Premium access | Optional | Defaults to `30` |
| `PREMIUM_PRICE`, `PREMIUM_CURRENCY` | Price shown on the pricing page | Optional | Must be valid, otherwise demo activation is unavailable |
| `WIKIMEDIA_CONTACT` | Enables destination photos | Optional | A contact address you are happy to share with Wikimedia |

Open-Meteo needs no key. Advanced limits, timeouts and cache settings are described in [`backend/.env.example`](backend/.env.example).

### Frontend (`frontend/.env`)

| Variable Name | Purpose | Required? | Notes |
|---|---|---|---|
| `VITE_API_BASE_URL` | Backend API address, ending in `/api` | When deployed | Defaults to `/api`; read at build time |

---

## ☁️ Deployment

MYMILE is deployed as two Vercel projects from this repository, with Neon PostgreSQL as the database.

| Setting | Backend project | Frontend project |
|---|---|---|
| Root directory | `backend` | `frontend` |
| Application | FastAPI (`app/main.py`) | Vite |
| Build output | – | `dist` |
| Key variables | `DATABASE_URL`, `SECRET_KEY`, `BACKEND_CORS_ORIGINS` and the API keys above | `VITE_API_BASE_URL` |

Leave `ENVIRONMENT` unset or set it to `production` on the deployed backend. Rebuild the frontend after changing `VITE_API_BASE_URL`.

---

## 🎯 Hackathon Demonstration Walkthrough

1. **Create an account:** sign up from the landing page. The account starts on the Free plan.

2. **Plan a trip:**
   - Click **Plan a trip** and enter a destination, dates, travelers and purpose.
   - Describe the trip, for example: *"A winter trip to Istanbul with sightseeing, outdoor activities, and local food experiences. I need a warm jacket and comfortable walking shoes."*

3. **Explore the plan (Groq):** review the AI summary, the weather forecast, and the recommended stay with the reasons it was chosen.

4. **Travel essentials (Channel3):** see products matched to the description and destination, then try the product search.

5. **Activate Premium:** open **Pricing** and click **Activate Premium Demo**. No payment is required.

6. **Premium planning (AG Grid):**
   - Plan another trip with **Optimize around my budget** switched on.
   - Open the hotel comparison, choose a different stay and watch the budget update.
   - Show the hotel booking and retailer links that Premium unlocks, where available.

7. **Ask MYMILE:** ask the assistant for a cheaper hotel or packing advice for the trip.
