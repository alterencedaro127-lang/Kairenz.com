# Kairenz Full-Stack Portfolio (GitHub + Vercel + Neon PostgreSQL)

A modern, responsive personal portfolio and full-stack Flask web application built for **Al Terence Daro (Kairenz)**.

## Project Structure
```text
Kairenz_Pro_Full_Stack/
├── app.py                  # Flask backend & API endpoints
├── requirements.txt        # Python dependencies (Flask, psycopg[binary])
├── vercel.json             # Vercel routing & serverless runtime configuration
├── .python-version         # Python 3.12 runtime pin
├── .gitignore              # Prevents uploading secrets/cache to GitHub
├── .env.example            # Template for required environment variables
├── templates/
│   ├── index.html          # Main portfolio & visitor email gate
│   └── admin.html          # Private developer dashboard
└── static/
    ├── css/style.css       # Professional responsive dark/light theme UI
    ├── js/script.js        # Frontend interactivity & API integration
    └── images/             # Cleanly named portfolio & gaming assets
```

## Quick Deployment Guide (Zero-Error Setup)

1. **Create a Neon PostgreSQL Database:**
   - Sign in at [neon.tech](https://neon.tech) and create a new project.
   - Copy your **Connection String** (starts with `postgresql://...`).
2. **Push to GitHub:**
   - Extract this ZIP folder and push all files to a new GitHub repository.
3. **Import into Vercel:**
   - Go to [vercel.com](https://vercel.com) -> **Add New Project** -> Import your GitHub repo.
   - Before or right after deploying, go to **Settings -> Environment Variables** and add:
     - `DATABASE_URL` = Your Neon PostgreSQL connection string
     - `FLASK_SECRET_KEY` = A random 32+ character string
     - `DEVELOPER_USERNAME` = Your chosen admin username
     - `DEVELOPER_PASSWORD` = Your strong admin password
4. **Redeploy & Verify:**
   - Trigger a **Redeploy** in Vercel after saving the environment variables.
   - Visit `https://your-domain.vercel.app/api/health` to confirm `"ok": true` and `"database": "connected"`.
