# CVScope — Target Job & AI Interview Preparation Platform

CVScope is a modular full-stack application featuring a **FastAPI** backend with JWT authentication and per-user data isolation, paired with an **expandable vanilla HTML/CSS/JavaScript frontend** built with design tokens, theme support, and clear separation of concerns[cite: 1, 2].

---

## Table of Contents

1. [Project Architecture](#1-project-architecture)
2. [Prerequisites & Environment Setup](#2-prerequisites--environment-setup)
3. [Running the FastAPI Backend](#3-running-the-fastapi-backend)
4. [Backend Endpoints & Security Flow](#4-backend-endpoints--security-flow)
5. [Frontend Expandable Design System](#5-frontend-expandable-design-system)
6. [Step-by-Step Build & Integration Roadmap](#6-step-by-step-build--integration-roadmap)
7. [Future Expansion Guide (Themes, Pages & AI Interviewer)](#7-future-expansion-guide-themes-pages--ai-interviewer)
8. [Common Pitfalls & Troubleshooting](#8-common-pitfalls--troubleshooting)

---

## 1. Project Architecture

The repository separates backend modules (`src/user`, `src/target_job`, `src/utils`, `ai`) and frontend assets (`src/pages`, `src/css`, `src/js`) so each layer can evolve independently.

```text
cvscope/
├── .env                          # Environment variables (DB URL, JWT secret, algorithm)
├── .gitignore
├── requirements.txt
├── venv/                         # Python virtual environment
├── backend/
│   ├── main.py                   # FastAPI application entry point & router registration
│   ├── README.md
│   ├── ai/                       # Future AI CV / target job analysis & interviewer modules
│   └── src/
│       ├── target_job/
│       │   ├── controller.py     # Business logic, PDF text extraction, DB queries
│       │   ├── dtos.py           # Pydantic request/response schemas
│       │   ├── models.py         # SQLAlchemy TargetJobModel
│       │   └── router.py         # API route definitions & dependency injection
│       ├── user/
│       │   ├── controller.py     # Auth logic, password hashing, JWT & is_authenticated
│       │   ├── dtos.py           # User Pydantic schemas
│       │   ├── models.py         # SQLAlchemy UserModel
│       │   └── router.py         # User register/login/profile routes
│       └── utils/
│           ├── db.py             # Database engine, session factory, get_db dependency
│           └── settings.py       # App configuration (SECRET_KEY, ALGORITHM, etc.)
└── frontend/
    ├── index.html                # Main Landing Page (entry point)
    ├── README.md
    └── src/
        ├── pages/                # HTML page shells
        │   ├── login.html
        │   ├── signup.html
        │   ├── dashboard.html
        │   └── interview.html
        ├── css/
        │   ├── tokens.css        # Theme variables (light, dark, future themes)
        │   ├── base.css          # Reset, typography, container layout
        │   ├── components.css    # Shared UI components (header, buttons, cards, badges)
        │   └── pages/
        │       ├── landing.css
        │       ├── auth.css
        │       └── dashboard.css
        └── js/
            ├── config.js         # Base API URL, endpoint paths, storage keys
            ├── core/
            │   ├── http.js       # Fetch wrapper with Bearer JWT & error handling
            │   ├── session.js    # Token storage, login check, route protection
            │   └── theme.js      # Theme state & persistence
            ├── components/
            │   └── header.js     # Reusable header with theme toggle & auth state
            └── pages/
                ├── landing.js
                ├── auth.js
                └── dashboard.js
                