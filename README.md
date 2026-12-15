# Campus Canteen Chatbot

A responsive college canteen website with a Flask API, searchable menu cards, and a friendly chatbot. Chat responses use deterministic lookups against the project’s JSON knowledge base, so the assistant does not invent prices, ingredients, opening hours, or live stock. No external AI service or API key is required.

## Run locally

1. Use Python 3.9 or newer.
2. Create and activate a virtual environment (recommended).
3. Install dependencies with `pip3 install -r requirements.txt`.
4. Start the server with `python3 app.py` from this project directory.
5. Open <http://127.0.0.1:5000> in a browser.

The page’s layout and interactions work from local HTML, CSS, and JavaScript. Tailwind’s browser CDN and Google Fonts provide optional enhancements; an internet connection may be needed for those external assets.

## API

- `GET /api/health` — reports whether the Flask service is running and the number of menu items loaded.
- `GET /api/menu` — returns the menu, grouped categories, prices, dietary labels, and availability notes as JSON.
- `POST /api/chat` — answers a question from the structured menu and FAQ knowledge base. Send JSON such as `{"message":"What is the price of a dosa?"}`.

The chat endpoint validates JSON input, requires a non-empty message, and limits messages to 1,000 characters. Errors are returned as JSON with an appropriate HTTP status.

## Updating canteen information

- Edit `data/menu.json` to add or update menu items, categories, prices, emojis, or explicitly verified dietary labels.
- Edit `data/faqs.json` to update FAQ answers and what information is unconfirmed.
- Restart the Flask app after changing either data file. The menu API and chatbot read from these files at application startup.

The JSON menu was transcribed from the existing `canteen.txt` document. That source does not identify a date-specific special, opening hours, the canteen location, specific payment methods, verified ingredients/allergens, or live item availability. Such questions receive an explicit “not confirmed” response. Menu presence means only that an item is listed—not that it is currently in stock. Dietary labels are assigned only where the source clearly identifies the item; other items are marked unknown.

## Project layout

```text
app.py                 Flask app and API routes
canteen_service.py     deterministic question matching and source-grounded answers
canteen.txt            original canteen information source
data/menu.json         structured menu data
data/faqs.json         FAQ answers and unverified-fact notes
templates/index.html   responsive landing page and chatbot UI
static/app.js          chat, menu loading, filters, and interactions
static/style.css       theme, responsive layout, and animations
requirements.txt       Python dependencies
```

`rag.py` is an optional terminal chatbot that reuses the same JSON-backed answer logic as the website.

## Deploy publicly on Render

This project includes `render.yaml` with a free Render web service, Gunicorn start command, automatic deploys, and `/api/health` health check. The requested service name is `canteenbuddy`, which would give `https://canteenbuddy.onrender.com` if Render confirms that subdomain is available. Service names are not reserved until Render creates the service; if taken, choose a variation such as `canteen-buddy-campus` in the Render setup flow. Render provides the `onrender.com` address at no domain-purchase cost.

### 1. Put this existing project in your GitHub repository

The project directory must be a Git repository and connected to GitHub before Render can deploy it. Keep the existing project; do not generate a new app. In GitHub, create an empty repository (do not initialize it with another README), then from this project directory initialize Git if needed, commit the project files, and push the branch to that repository. Include `render.yaml`, `requirements.txt`, `app.py`, `canteen_service.py`, `data/`, `templates/`, and `static/`. Do not commit `.env`, secrets, or virtual-environment folders.

### 2. Connect that repository to Render

1. Sign in at <https://dashboard.render.com> and choose **New → Blueprint**.
2. Connect GitHub when prompted, authorize Render to access the repository, and select this repository and its deployment branch (usually `main`). For a private repository, grant Render access to that specific repository.
3. Render reads `render.yaml`. Review the proposed service. Keep the service name `canteenbuddy` if available; otherwise change it to an available name. Select **Free** for a student/demo deployment and create/deploy the Blueprint.
4. Open the Render service’s **Events** or **Logs** and wait for the build and deploy to report success. The configured build installs `requirements.txt`; the start command runs `gunicorn app:app`.
5. Click the service URL in the Render dashboard. Confirm the landing page loads, then test `https://YOUR-SERVICE.onrender.com/api/health` and `https://YOUR-SERVICE.onrender.com/api/menu`.
6. In the service settings, leave automatic deploys enabled. Later pushes to the linked branch will trigger new deployments.

No application secrets or external RAG credentials are required by the current code. The current chatbot implementation uses the local JSON-backed knowledge in `data/menu.json` and `data/faqs.json`; despite the project’s earlier RAG description, it does not currently call Ollama or an external model. Keep these JSON files committed so menu and FAQ data deploy with the app.

### Free URL versus purchased domain

Start with the free `https://canteenbuddy.onrender.com` Render address (subject to availability); a custom domain is optional. If you later want a domain such as `canteenbuddy.com`, you must register/purchase it through a domain registrar, then add it under the Render service’s **Settings → Custom Domains** and follow Render’s DNS instructions. Render supports custom-domain TLS certificates, but domain registration itself is not included in the free subdomain.

Free Render web services spin down after 15 minutes without traffic, so the first visit after idle may take about a minute to wake up. The free instance also has resource/usage limitations; it is suitable for a student demo, not a production availability guarantee. Uploaded or changed local filesystem state is not persistent across restarts, but this app’s committed JSON source files are read-only deployment inputs and are unaffected.

The responsive frontend is served by Flask and works on mobile, tablet, and desktop. Its Tailwind CDN and Google Fonts are visual enhancements; if those external assets cannot load, the app’s local CSS and core interactions remain available.
