# EduTrack Analytics Platform

> A full-stack academic student management and performance analytics system built with Python + Flask and SQLite.

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-lightgrey?logo=flask)](https://flask.palletsprojects.com)
[![SQLite](https://img.shields.io/badge/SQLite-3-blue?logo=sqlite)](https://sqlite.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## Overview

EduTrack is a production-grade student management and analytics platform designed for educational institutions. It provides a unified interface to manage student records, track assessment performance, and generate actionable insights across multiple colleges, universities and districts.

**Live data:** 56,071 students · 339 colleges · 4 universities · 58,277 assessment records

---

## Features

- **Authentication** — Secure login/signup with SHA-256 password hashing and session management
- **Dashboard** — Real-time KPIs: enrollment counts, pass rates, avg scores, grade distributions
- **Student Module** — Paginated browse with multi-filter search (course, college, type, district, semester). Dynamic summary label updates based on active filter.
- **Analytics Module** — Visual bar charts for university/district/semester/grade breakdowns
- **Reports Page** — Course performance tables and district-level enrollment reports
- **Admin Panel** — Full CRUD for:
  - Students (with College Type field)
  - Assessment records (with College, College Type, District columns + Clear filter)
  - Colleges, Universities, Districts, Courses, Semesters

---

## Tech Stack

| Layer     | Technology                    |
|-----------|-------------------------------|
| Backend   | Python 3.8+, Flask 3.0        |
| Database  | SQLite 3 (WAL mode, indexed)  |
| Frontend  | Vanilla HTML/CSS/JS (no frameworks) |
| Fonts     | Syne, DM Sans, JetBrains Mono |
| Auth      | SHA-256 hashing, Flask sessions |

---

## Project Structure

```
edutrack/
├── app.py                  # Flask application — all routes and API
├── requirements.txt
├── data/
│   └── edutrack.db         # SQLite database (auto-created on first run)
├── static/
│   └── css/
│       └── style.css       # Full design system (tokens, components, layouts)
└── templates/
    ├── base.html           # Sidebar + topbar shell
    ├── login.html          # Login / Signup split-panel page
    ├── home.html           # Landing with navigation cards
    ├── dashboard.html      # KPI dashboard
    ├── students.html       # Student list with dynamic filter label
    ├── analytics.html      # Visual analytics charts
    ├── reports.html        # Structured reports
    ├── admin.html          # 7-tab CRUD admin panel
    └── 404.html
```

---

## Database Schema

```sql
users          — id, full_name, email, password_hash, role, created_at
universities   — id, name
districts      — id, name
colleges       — id, name, code, type, university_id, district_id
branches       — id, name
courses        — id, name
semesters      — id, number
students       — id, portal_id, name, college_id, branch_id, semester_id, academic_year
assessments    — id, student_id, course_id, semester_id, external_mark,
                 enrolled, completed, in_progress, not_started, academic_year
```

---

## Getting Started

### Prerequisites
- Python 3.8 or higher
- pip

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/edutrack.git
cd edutrack

# 2. (Optional) Create a virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python app.py
```

### Access the App

Open your browser at: **http://localhost:5050**

**Default admin credentials:**
- Email: `admin@edutrack.io`
- Password: `Admin@123`

---

## API Reference

| Method | Endpoint                           | Description                     |
|--------|------------------------------------|---------------------------------|
| GET    | `/api/filters`                     | All dropdown filter options     |
| GET    | `/api/students`                    | Paginated student list          |
| GET    | `/api/students/<id>`               | Student detail + assessments    |
| POST   | `/api/students`                    | Create student                  |
| PUT    | `/api/students/<id>`               | Update student                  |
| DELETE | `/api/students/<id>`               | Delete student                  |
| GET    | `/api/assessments`                 | Paginated assessments           |
| POST   | `/api/assessments`                 | Create assessment               |
| PUT    | `/api/assessments/<id>`            | Update assessment               |
| DELETE | `/api/assessments/<id>`            | Delete assessment               |
| GET    | `/api/analytics/summary`           | Analytics data payload          |
| GET    | `/api/admin/colleges`              | Paginated colleges              |
| POST/PUT/DELETE | `/api/admin/colleges/<id>` | College CRUD               |
| GET/POST/PUT/DELETE | `/api/admin/<entity>/<id>` | Generic entity CRUD    |

---

## Environment Variables

| Variable     | Default                        | Description              |
|--------------|--------------------------------|--------------------------|
| `SECRET_KEY` | `edutrack-secret-2026-xK9mP#qL` | Flask session secret key |

For production, always override `SECRET_KEY`:
```bash
export SECRET_KEY="your-secure-random-key-here"
```

---

## Production Deployment

For production use, replace the Flask dev server with **Gunicorn**:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

Or with **uWSGI**, or deploy to a platform like **Railway**, **Render**, or **Heroku**.

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Author

Built as a portfolio-grade Python full-stack project demonstrating:
- Clean MVC-style Flask architecture
- RESTful API design with proper HTTP methods
- Relational database design with foreign keys and indexes
- Session-based authentication with password hashing
- Production-quality frontend with CSS design system
