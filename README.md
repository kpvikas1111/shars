# Vasista Career Solutions

A Flask-based college admissions & fee consultancy portal for Bengaluru. Helps students compare college fees, book office visits, and track tickets — with an admin panel for staff to manage colleges, pricing, and users.

## What it does

| Feature | Description |
|---------|-------------|
| **College Directory** | Browse partner colleges with branch-wise fee comparisons (official vs Vasista package pricing) |
| **Office Visit Tickets** | Students generate a Ticket ID + 4-digit PIN to book counseling appointments at Bengaluru offices |
| **Ticket Tracking** | Look up ticket status by Ticket ID + PIN or active browser session |
| **Admin Panel** | Staff dashboard to manage colleges, courses, fees, staff roles, settings, and audit logs |
| **Master Vault** | Secure vault to bulk-edit colleges, import via Excel/CSV/JSON, take snapshots, and sync to the public site |
| **AI Assistant** | Chat helper that answers fee/budget questions and shares office details |
| **Excel Import** | Upload .xlsx or .csv files to bulk-add colleges and courses |

## Quick start (local)

```bash
# Clone the repo
git clone https://github.com/kpvikas1111/shars.git
cd shars

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## Default login credentials

| Area | Username | Password |
|------|----------|----------|
| **Vault Manager** | `vault` | `6767` |
| **Admin Panel** | `superadmin` (or `admin`, `vasista`, `director`) | `7676` |

> ⚠️ Change the admin password after first use via the Security settings in the admin panel.

## Project structure

```
shars/
├── app.py              # Flask app entry point
├── routes/             # Route blueprints
│   ├── public.py       # Public portal (colleges, tickets, chat)
│   ├── admin.py        # Admin API (staff, settings, colleges, tickets)
│   └── vault.py        # Master Vault API (college CRUD, import/export)
├── services/           # Core logic
│   ├── auth.py         # Token auth & vault credentials
│   ├── storage.py      # State persistence, snapshots, normalization
│   └── ocr.py          # OCR fee-sheet parsing
├── templates/          # HTML pages
│   ├── index.html      # Public portal
│   ├── admin.html      # Admin dashboard
│   └── vault_manager.html  # Master Vault UI
├── static/             # CSS, JS, images
├── data/               # Runtime state & vault database
├── vault_seed.json     # Seed college data
├── vercel.json         # Vercel deployment config
└── requirements.txt    # Python dependencies
```

## Deployment

The app is configured for **Vercel** (`vercel.json`). Push to GitHub and connect your Vercel project to deploy automatically.

## Live site

- **Public portal:** https://vasista-career.vercel.app/
- **Admin panel:** https://vasista-career.vercel.app/admin
- **Vault Manager:** https://vasista-career.vercel.app/vault-manager

---

Built with Flask · Deployed on Vercel