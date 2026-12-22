# 📚 Smart Library Management System

A complete, production-quality **Library Management System** built with Django 5, MySQL, and pure HTML/CSS/JavaScript.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.14 + Django 5.1.4 |
| Database | MySQL 8+ (via PyMySQL) |
| Frontend | Pure HTML5, CSS3, Vanilla JavaScript, Chart.js |
| Template Engine | Django Templates (DTL) |
| Auth | Django built-in authentication |

---

## Features

- **Role-based access**: Admin/Librarian and Student dashboards
- **Book Management**: Full CRUD — books, authors, publishers, categories, physical copies
- **Circulation**: Issue and return books with automatic due date calculation
- **Fine Management**: Auto-calculated overdue fines, payment recording, waiver system
- **Reservation Queue**: Book reservations with priority queue and auto-expiry
- **Notifications**: In-app notifications for due dates, overdue books, reservations
- **Dashboard & Reports**: Statistics cards + Chart.js charts, monthly reports
- **Advanced Search**: Search and filter books by title, author, ISBN, category, year

---

## Project Structure

```
Library_management_system/
├── config/              Django project (settings, urls, wsgi)
├── apps/
│   ├── accounts/        User auth, student profiles
│   ├── books/           Books, authors, publishers, categories, copies
│   ├── circulation/     Issue and return management
│   ├── fines/           Fine calculation and payments
│   ├── reservations/    Reservation queue
│   ├── notifications/   In-app notifications + management commands
│   └── dashboard/       Dashboards and report charts
├── templates/           HTML templates
├── static/              CSS, JS, images
├── sql/                 SQL queries documentation
├── fixtures/            Sample data
├── docs/                Testing documentation
├── manage.py
├── requirements.txt
└── .env.example
```

---

## Quick Start

### 1. Prerequisites

- Python 3.10+
- MySQL 8.0+
- Git

### 2. Clone the repository

```bash
git clone https://github.com/yourusername/library-management-system.git
cd library-management-system
```

### 3. Create a virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Linux/Mac
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

```bash
copy .env.example .env     # Windows
cp .env.example .env       # Linux/Mac
```

Edit `.env` and fill in your MySQL credentials:

```ini
SECRET_KEY=your-long-random-secret-key
DEBUG=True
DB_NAME=library_db
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=localhost
DB_PORT=3306
```

### 6. Create the MySQL database

Log into MySQL and run:

```sql
CREATE DATABASE library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 7. Run migrations

```bash
python manage.py migrate
```

### 8. Create a superuser (admin/librarian)

```bash
python manage.py createsuperuser
```

### 9. Load sample data (optional)

```bash
python manage.py loaddata fixtures/sample_data.json
```

### 10. Run the development server

```bash
python manage.py runserver
```

Open **http://127.0.0.1:8000** in your browser.

---

## Management Commands

```bash
# Check and send overdue notifications
python manage.py send_overdue_notifications

# Expire reservations past their expiry date
python manage.py expire_reservations
```

Schedule these with Windows Task Scheduler or cron to run daily.

---

## Running Tests

```bash
python manage.py test apps.accounts apps.books apps.circulation apps.fines
```

---

## Default URLs

| URL | Description |
|---|---|
| `/` | Redirects to dashboard |
| `/accounts/login/` | Login page |
| `/accounts/register/` | Student registration |
| `/dashboard/admin/` | Admin/Librarian dashboard |
| `/dashboard/student/` | Student dashboard |
| `/books/` | Book catalogue |
| `/circulation/` | Issue records |
| `/fines/` | Fine management |
| `/reservations/` | Reservations |
| `/notifications/` | Notifications |
| `/admin/` | Django admin panel |

---

## Security Notes

- All passwords are hashed with PBKDF2 (Django default)
- CSRF protection enabled on all forms
- Students can only view their own borrowing records and fines
- Role-based access enforced at every view with decorators
- Database credentials stored only in `.env` (never committed)

---

## License

MIT License — free for educational and personal use.

### Deploying the fines, pickup, repair, and password reset update

Apply the migrations against the production database as part of the release.
Then initialize pickup windows for existing reservations using the commands below.
Existing active reservations keep their original queue order. Their old deadlines
are cleared because those dates were based on joining the queue. Only students
with a copy available for pickup receive a new deadline.

```shell
python manage.py migrate
python manage.py expire_reservations
```

Password recovery uses Django's email backend. In Vercel, set
`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`, `EMAIL_HOST`,
`EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and
`DEFAULT_FROM_EMAIL` for your SMTP provider. The default transport uses STARTTLS
on port 587. Use a verified sender address. Redeploy after setting these values
and request a reset for a test account to verify delivery.
