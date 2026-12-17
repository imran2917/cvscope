# CVScope Frontend — Expandable UI & FastAPI Client

This is the frontend architecture for **CVScope**, designed to stay loosely coupled, theme-ready, and easy to scale as new pages and features (Authentication, Target Job Dashboard, and AI CV / Target Job Interviewer chatbot) are added.

---

## 1. Frontend Folder Structure

Inside `frontend/`, code is organized into `pages/`, `css/`, and `js/` so each layer has a single, clear responsibility:

```text
frontend/
├── README.md
├── index.html                      # Main Landing Page (entry point)
└── src/
    ├── pages/                      # HTML page shells
    │   ├── login.html              # User login page
    │   ├── signup.html             # User registration page
    │   ├── dashboard.html          # Authenticated user's Target Job details & CV info
    │   └── interview.html          # Future: AI CV & Target Job interviewer chatbot
    ├── css/
    │   ├── tokens.css              # Design tokens & theme definitions (light, dark, custom)
    │   ├── base.css                # Reset, typography, container layout
    │   ├── components.css          # Reusable UI styles (header, buttons, cards, badges)
    │   └── pages/
    │       ├── landing.css         # Styles specific to index.html
    │       ├── auth.css            # Styles specific to login.html & signup.html
    │       └── dashboard.css       # Styles specific to dashboard.html
    └── js/
        ├── config.js               # API base URL, endpoint map, storage keys, routes
        ├── core/
        │   ├── http.js             # Fetch wrapper with JWT Bearer header & error handling
        │   ├── session.js          # Token read/write/clear & route protection helpers
        │   └── theme.js            # Theme switcher & localStorage persistence
        ├── components/
        │   └── header.js           # Shared header renderer (nav, theme toggle, auth state)
        └── pages/
            ├── landing.js          # Landing page logic
            ├── auth.js             # Login & signup form logic
            └── dashboard.js        # Target job fetch & display logic