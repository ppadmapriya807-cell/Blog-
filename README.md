# InsightHub

A premium, full-stack editorial blog platform — built with **Flask**, **MySQL**
(via SQLAlchemy), and a hand-crafted **beige & navy** design system. No
frontend framework, no build step: server-rendered Jinja templates, vanilla
JS, and a from-scratch rich text editor.

![status](https://img.shields.io/badge/stack-Flask%20%2B%20MySQL-1E3A5F)

---

## ✨ Features

- **Authentication** — register, log in, log out, forgot/reset password, password hashing via Werkzeug
- **Rich text editor** — custom contenteditable editor (bold/italic/headings/lists/quotes/code/links), drag-and-drop featured image, inline image uploads, tag chips, live word count
- **Articles** — publish/draft workflow, categories, tags, full-text search, sort by latest/popular/most-discussed, pagination
- **Engagement** — likes (posts & comments), bookmarks, nested comment threads with replies, view tracking, reading history
- **Social** — author profiles, follow/unfollow, notifications (comments, replies, likes, follows)
- **Dashboard** — personal stats, quick actions, recent activity timeline, manage-my-posts table
- **Admin panel** — platform-wide stats, user management (suspend/promote), post moderation (approve/reject/delete), comment moderation (hide/delete, reported filter), Chart.js analytics (posts per category, user growth, engagement totals)
- **Newsletter** — email capture, stored in its own table
- **Fully responsive** — glassmorphism navbar, mobile drawer nav, fluid grid breakpoints at 1080px / 860px / 600px

## 🎨 Design System

| Token | Value |
|---|---|
| Background | `#F8F5F0` (soft beige) |
| Primary | `#1E3A5F` (deep navy) |
| Secondary | `#4F709C` (muted blue) |
| Text | `#2D3748` (dark slate) |
| Accent | `#C9A769` (muted gold — badges, highlights, drop-caps) |
| Headings | Syne / Poppins |
| Body | DM Sans / Inter |

No dark mode, by design. Rounded corners (12–20px), soft shadows, and subtle
micro-interactions throughout.

---

## 🗂 Project Structure

```
insighthub/
├── app.py                 # Flask application factory
├── config.py               # Config class (reads .env)
├── extensions.py           # db / login_manager / migrate instances
├── models.py                # SQLAlchemy models
├── schema.sql                # Hand-written MySQL schema (alternative to flask init-db)
├── seed.py                    # Sample data generator
├── requirements.txt
├── .env.example
├── routes/
│   ├── main.py        # home, search, newsletter, notifications, bookmarks
│   ├── auth.py          # register/login/logout/password reset
│   ├── blog.py           # listing, single post, create/edit/delete, like, bookmark
│   ├── comments.py        # add/edit/delete/like comments
│   ├── dashboard.py        # personal dashboard
│   ├── profile.py           # author profile, follow, settings
│   └── admin.py              # admin panel + analytics endpoints
├── templates/             # Jinja templates (mirrors routes/ structure)
├── static/
│   ├── css/style.css        # core design system
│   ├── css/components.css    # editor, comments, modals, article typography
│   └── js/                    # main.js, editor.js, charts.js
└── utils/helpers.py        # slugify, reading time, image upload, etc.
```

---

## 🚀 Setup

### 1. Requirements

- Python 3.10+
- MySQL 8.0+ (or MariaDB 10.6+)

### 2. Install dependencies

```bash
cd insighthub
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```
SECRET_KEY=<a long random string>
DATABASE_URL=mysql+pymysql://<user>:<password>@localhost:3306/insighthub
```

### 4. Create the database

**Option A — run the schema file directly (recommended):**

```bash
mysql -u root -p -e "CREATE DATABASE insighthub CHARACTER SET utf8mb4"
mysql -u root -p insighthub < schema.sql
```

**Option B — let SQLAlchemy create tables from the models:**

```bash
flask --app app init-db
```

### 5. Seed sample content (optional, recommended for first run)

```bash
flask --app app seed-db
```

This creates 4 sample authors + 1 reader, 7 categories, 10 tags, 12 published
posts with comments, and a draft per author.

**Sample logins (all passwords: `password123`):**

| Role | Email |
|---|---|
| Admin | `eleanor@insighthub.test` |
| Author | `marcus@insighthub.test` |
| Author | `priya@insighthub.test` |
| Author | `daniel@insighthub.test` |
| Reader | `reader@insighthub.test` |

### 6. Run the dev server

```bash
flask --app app run --debug
```

Visit **http://127.0.0.1:5000**.

---

## ⚠️ A note on where this was built

This project was generated in a sandboxed environment without internet
access or a live MySQL instance, so the Python source could be syntax
checked (`python3 -m py_compile`) and the Jinja templates checked for
parse errors, but the application itself has **not been run end-to-end**
against a real database. Please run it locally and let me know if you hit
any issues — the codebase is small enough to debug quickly, and the
structure above should make it easy to find the relevant file.

A few things worth double-checking on first run:
- MySQL connection string in `.env` (host/port/credentials)
- That `static/uploads/` is writable (created automatically on first run)
- `SECRET_KEY` is set to something other than the default before deploying

---

## 🛠 Tech Stack

- **Backend:** Flask 3, Flask-SQLAlchemy, Flask-Login, Flask-Migrate
- **Database:** MySQL via PyMySQL
- **Frontend:** Jinja2, vanilla JS (no build step), Chart.js (CDN, admin analytics only)
- **Auth:** Werkzeug password hashing, Flask-Login sessions

---

## 📄 License

This is sample/demo code generated for a single project request — use, modify,
and extend freely for your own purposes.
