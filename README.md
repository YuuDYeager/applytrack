# ApplyTrack

A full-stack job application management platform that helps job seekers organize applications, track interview schedules, monitor progress, and manage their job search from a centralized dashboard.

![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql)
![Tests](https://img.shields.io/badge/Tests-97%20Passed-brightgreen)
![Deployment](https://img.shields.io/badge/Deployment-Live-brightgreen)

## Live Demo

- **Web Application:** [Launch ApplyTrack](https://applytrack-pi-one.vercel.app/)
- **Backend API:** [ApplyTrack API](https://applytrack-api-mh4o.onrender.com/)
- **API Documentation:** [Swagger UI](https://applytrack-api-mh4o.onrender.com/docs)

## Application Screenshots

### Dashboard

![Dashboard](screenshots/dashboard.png)

### Kanban Board

![Kanban Board](screenshots/kanban.png)

### Application Management

![Applications](screenshots/applications.png)

### Login Page

![Login](screenshots/login.png)

> The backend is hosted on Render's free tier. The initial request may take 50 seconds or longer due to cold starts.

## Overview

Managing multiple job applications across different platforms can become difficult and time-consuming. ApplyTrack provides a centralized solution for tracking applications, organizing interviews, and visualizing job search progress.

The application features a responsive React frontend, a RESTful FastAPI backend, and a cloud-hosted PostgreSQL database.

## Features

### Authentication and Security

- User registration and login
- JWT-based authentication
- Argon2 password hashing
- Protected frontend routes and API endpoints
- User-specific data isolation
- Authentication endpoint rate limiting
- Configurable CORS policies
- HTTP security headers
- Input validation and error handling

### Job Application Management

- Create, view, update, and delete job applications
- Track company, job title, location, and salary
- Store job descriptions, links, and personal notes
- Search and filter applications
- Manage application status
- Export application data to CSV

### Interactive Kanban Board

- Drag-and-drop application management
- Visual representation of the recruitment pipeline
- Instant application status updates
- List and board view options

Supported application statuses:

- Applied
- Shortlisted
- Interview
- Offer
- Rejected
- Withdrawn

### Dashboard and Analytics

- Application statistics
- Application status distribution
- Interactive pie and bar charts
- Offer rate calculation
- Recent applications
- Upcoming interview schedules

### Activity History

- Application creation and deletion tracking
- Status change history
- Interview scheduling and rescheduling events
- Application update history
- Filterable activity timeline

### Database and Deployment

- PostgreSQL relational database
- SQLAlchemy ORM
- Alembic database migrations
- Cloud-hosted production database
- GitHub-integrated cloud deployment

## Technology Stack

| Layer               | Technologies                 |
| ------------------- | ---------------------------- |
| Frontend            | React, Vite, JavaScript, CSS |
| Backend             | Python, FastAPI              |
| Database            | PostgreSQL                   |
| ORM                 | SQLAlchemy                   |
| Database Migrations | Alembic                      |
| Authentication      | PyJWT, Argon2                |
| Validation          | Pydantic                     |
| API Communication   | Axios                        |
| Routing             | React Router                 |
| Data Visualization  | Recharts                     |
| Drag and Drop       | dnd-kit                      |
| Icons               | Lucide React                 |
| Rate Limiting       | SlowAPI                      |
| Testing             | Pytest, HTTPX, pytest-cov    |
| Frontend Hosting    | Vercel                       |
| Backend Hosting     | Render                       |
| Database Hosting    | Neon                         |
| Version Control     | Git, GitHub                  |

## System Architecture

```mermaid
flowchart TD
    A[User Browser] --> B[React Frontend - Vercel]
    B <-->|HTTPS REST API| C[FastAPI Backend - Render]
    C --> D[JWT Authentication]
    C --> E[Request Validation]
    C --> F[Application Logic]
    F --> G[SQLAlchemy ORM]
    G <-->|Encrypted Connection| H[(PostgreSQL - Neon)]
    I[Alembic Migrations] --> H
```

The frontend communicates with the backend through REST API endpoints. FastAPI handles authentication, request validation, application logic, and database operations.

SQLAlchemy provides the database abstraction layer, while Alembic manages database schema migrations.

## Database Design

```mermaid
erDiagram
    USERS ||--o{ JOB_APPLICATIONS : owns
    USERS ||--o{ ACTIVITY_LOGS : generates
    JOB_APPLICATIONS o|--o{ ACTIVITY_LOGS : records

    USERS {
        int id PK
        string name
        string email UK
        string hashed_password
        datetime created_at
    }

    JOB_APPLICATIONS {
        int id PK
        int user_id FK
        string company_name
        string job_title
        string location
        string salary
        string status
        date applied_date
        datetime interview_date
        text job_url
        text notes
        datetime created_at
    }

    ACTIVITY_LOGS {
        int id PK
        int user_id FK
        int application_id FK
        string action
        string company_name
        string job_title
        string old_status
        string new_status
        text description
        datetime created_at
    }
```

## API Endpoints

### Authentication

| Method | Endpoint    | Description                         |
| ------ | ----------- | ----------------------------------- |
| POST   | `/register` | Register a new user                 |
| POST   | `/login`    | Authenticate and receive JWT        |
| GET    | `/me`       | Retrieve authenticated user profile |

### Job Applications

| Method | Endpoint                    | Description                |
| ------ | --------------------------- | -------------------------- |
| GET    | `/applications`             | Retrieve user applications |
| POST   | `/applications`             | Create a new application   |
| GET    | `/applications/{id}`        | Retrieve an application    |
| PUT    | `/applications/{id}`        | Update an application      |
| PATCH  | `/applications/{id}/status` | Update application status  |
| DELETE | `/applications/{id}`        | Delete an application      |

### Dashboard and Activity

| Method | Endpoint      | Description                     |
| ------ | ------------- | ------------------------------- |
| GET    | `/dashboard`  | Retrieve application statistics |
| GET    | `/activities` | Retrieve user activity history  |

### System

| Method | Endpoint  | Description                       |
| ------ | --------- | --------------------------------- |
| GET    | `/`       | API welcome message               |
| GET    | `/health` | Application health check          |
| GET    | `/docs`   | Interactive Swagger documentation |

Protected endpoints require a valid JWT bearer token.

## Project Structure

```text
ApplyTrack/
├── backend/
│   ├── alembic/
│   │   ├── versions/
│   │   └── env.py
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_applications.py
│   │   ├── test_dashboard.py
│   │   ├── test_activities.py
│   │   ├── test_security.py
│   │   └── test_rate_limiting.py
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── alembic.ini
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── App.jsx
│   ├── package.json
│   ├── vite.config.js
│   └── vercel.json
├── .gitignore
└── README.md
```

## Local Installation

### Prerequisites

- Python 3.14
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/YuuDYeager/applytrack.git
cd applytrack
```

### 2. Configure the Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### 3. Configure PostgreSQL

Create a local PostgreSQL database named `applytrack`
and a database user with the required permissions.

Create a `.env` file inside the backend directory
using `.env.example` as a reference.

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=applytrack
DB_USER=your_database_user
DB_PASSWORD=your_database_password

SECRET_KEY=replace_with_a_secure_random_secret
ACCESS_TOKEN_EXPIRE_MINUTES=60

CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

RATE_LIMIT_ENABLED=true
LOGIN_RATE_LIMIT=5/minute
REGISTER_RATE_LIMIT=3/minute
RATE_LIMIT_STORAGE_URI=memory://

DATABASE_URL=
```

Generate a secure JWT secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit actual credentials or `.env` files to GitHub.

### 4. Run Database Migrations

For a newly created, empty database:

```bash
python -m alembic upgrade head
```

### 5. Start the Backend

```bash
python -m uvicorn main:app --reload
```

Backend:

http://127.0.0.1:8000

Swagger documentation:

http://127.0.0.1:8000/docs

### 6. Configure the Frontend

Open a separate terminal from the project root:

```bash
cd frontend
npm install
```

Create a `.env.local` file:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Start the development server:

```bash
npm run dev
```

Frontend:

http://localhost:5173

## Automated Testing

ApplyTrack includes 97 automated API tests covering
authentication, application management, analytics,
activity tracking, security, and rate limiting.

| Test Suite             |  Tests |
| ---------------------- | -----: |
| Authentication         |     14 |
| Application Management |     24 |
| Dashboard              |      8 |
| Activity History       |     15 |
| Security               |     25 |
| Rate Limiting          |     11 |
| **Total**              | **97** |

Latest reported local test result:

```text
97 passed
```

Before running the tests, create a separate local
PostgreSQL database named `applytrack_test` and grant
the configured database user the required permissions.

Run the test suite from the backend directory:

```bash
python -m pytest tests -q
```

Run with coverage:

```bash
python -m pytest tests --cov=. --cov-report=term-missing
```

### Test Database Safety

Automated tests use a dedicated local test database.
Safety checks verify the database name and server
address before creating tables or clearing test data.

Cloud database configurations are blocked during
automated testing.

## Deployment

| Service             | Platform |
| ------------------- | -------- |
| Frontend            | Vercel   |
| Backend             | Render   |
| PostgreSQL Database | Neon     |

The production backend applies pending Alembic
migrations before starting the FastAPI server.

The frontend communicates with the deployed backend
through an environment-configured API URL.

Production environment variables and database
credentials are managed through the hosting platforms.

## Engineering Highlights

- Modular full-stack architecture
- RESTful API design
- Relational database modeling
- JWT authentication and authorization
- Transaction-based activity logging
- Database schema versioning
- Automated regression testing
- Optimistic frontend status updates
- Environment-based configuration
- Cloud deployment and service integration

## Known Limitations

- Free-tier backend hosting introduces cold starts.
- Rate limiting uses single-instance in-memory storage.
- Authentication tokens are stored in browser localStorage.
- Email verification and password recovery are not
  currently implemented.
- The application is designed as a portfolio project,
  rather than an enterprise production service.

## Future Improvements

- Email verification and password recovery
- Interview reminder notifications
- Refresh token authentication
- Distributed rate limiting using Redis
- Resume and document attachments
- Advanced job search analytics
- Automated CI testing through GitHub Actions

## Author

**Ujjwal Paroha**

B.Tech Computer Science and Engineering

GitHub: [YuuDYeager](https://github.com/YuuDYeager)

---

Built as a full-stack portfolio project to demonstrate
practical software engineering, API development,
database management, automated testing, and cloud deployment.
