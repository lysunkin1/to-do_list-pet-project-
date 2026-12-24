# Olive — To-Do List

A web app for personal tasks: a FastAPI backend with a lightweight vanilla JavaScript interface.

## Features

- Sign up, log in and log out
- Add, edit and delete your own tasks
- Mark tasks as done and track progress with a ring (currently saved in the browser only)
- Automatic session refresh, responsive layout and animations

## Tech stack

- Python, FastAPI, Pydantic
- PostgreSQL, SQLAlchemy, Alembic, psycopg 3
- JWT (access and refresh tokens), Argon2 password hashing
- HTML, CSS, JavaScript with no build step

## Getting started

You need Python 3.10+ and a running PostgreSQL server. Commands are for macOS and Linux.

1. Create a virtual environment and install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install "fastapi[standard]" sqlalchemy alembic "psycopg[binary]" pyjwt "pwdlib[argon2]" python-dotenv
   ```

2. Create an empty database:

   ```bash
   createdb todo_list
   ```

3. Create a `.env` file in the project root:

   ```env
   SECRET_KEY=your_long_random_key
   DB_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/todo_list
   ```

   You can generate a key with `python3 -c "import secrets; print(secrets.token_hex(32))"`.

4. Set the same database URL in `alembic.ini` (`sqlalchemy.url`), then apply migrations:

   ```bash
   alembic upgrade head
   ```

5. Start the server:

   ```bash
   fastapi dev main.py
   ```

App: http://localhost:8000. API docs: http://localhost:8000/docs.

## API

| Method | Path | Description | Auth |
|---|---|---|---|
| POST | `/users/` | Sign up | no |
| POST | `/auth/login` | Log in | no |
| POST | `/auth/refresh` | Get a new token pair | refresh token in body |
| POST | `/auth/logout` | Log out | refresh token in body |
| GET | `/users/me` | My profile and tasks | yes |
| GET | `/users/`, `/users/{id}` | Users and their tasks | no |
| PATCH, DELETE | `/users/{id}` | Update or delete your profile | yes |
| GET | `/tasks/`, `/tasks/{id}` | Tasks of all users | no |
| POST | `/tasks/` | Create a task | yes |
| PATCH, DELETE | `/tasks/{id}` | Update or delete your task | yes |

Access tokens last 30 minutes. Refresh tokens last 7 days and are rotated on every refresh.

## Project structure

```
├── main.py           # entry point
├── routers/          # auth, users, tasks
├── models.py         # database tables
├── schemas.py        # request and response schemas
├── security.py       # passwords and tokens
├── dependencies.py   # current user
├── database.py       # database connection
├── alembic/          # migrations
└── frontend/         # web interface
```

## Roadmap

- [ ] Store task status on the server
- [ ] Pagination for your own tasks
- [ ] Restrict public access to tasks and users
- [ ] Add `requirements.txt` and tests
