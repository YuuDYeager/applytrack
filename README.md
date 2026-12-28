# ApplyTrack

A full-stack job application tracking platform designed to
help job seekers organize and manage their job search.

## Implemented Features

- REST API built using FastAPI
- PostgreSQL database integration
- SQLAlchemy ORM and relational database models
- User registration with input validation
- Secure password hashing using Argon2
- JWT-based login authentication
- Protected API endpoints
- Authenticated user profile retrieval
- Interactive API documentation using Swagger UI

## Technology Stack

### Backend

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Pydantic
- PyJWT
- Argon2

### Planned Frontend

- React
- Vite
- Tailwind CSS

## API Endpoints

| Method | Endpoint  | Description                         |
| ------ | --------- | ----------------------------------- |
| GET    | /         | API welcome message                 |
| GET    | /health   | Health check                        |
| POST   | /register | Register a new user                 |
| POST   | /login    | Authenticate a user                 |
| GET    | /me       | Retrieve authenticated user profile |

## Project Structure

    ApplyTrack/
    ├── backend/
    │   ├── main.py
    │   ├── database.py
    │   ├── models.py
    │   ├── schemas.py
    │   ├── auth.py
    │   └── requirements.txt
    ├── frontend/
    ├── .gitignore
    └── README.md

## Upcoming Features

- Job application management
- Application status tracking
- Search and filtering
- Interview scheduling
- Dashboard and analytics
- Responsive frontend
- Automated testing
- Cloud deployment

## Project Status

Currently under active development.
