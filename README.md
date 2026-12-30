# Library Service API

[![CI](https://github.com/Barto516/library-service/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/Barto516/library-service/actions/workflows/ci.yml)

REST API for a city library. Users borrow and return books online, and the
library administrators get Telegram messages about new and overdue borrowings.

## Features

- Registration and login with an email, JWT authentication
- Books: everyone can see them, only admins can add, change or delete them
- Borrowing a book lowers its inventory by 1, returning it raises it by 1
- The last copy cannot be borrowed twice, even by requests sent at the same time
- A book can be returned only once, by the borrower or by an admin
- Users see only their own borrowings, admins see all of them
- Filtering borrowings by activity and, for admins, by user
- Telegram message about every new borrowing, sent in the background
- Daily check of overdue borrowings
- Swagger and ReDoc documentation, browsable API and admin panel

## Technologies

Python 3.14, Django 6.1, Django REST Framework, PostgreSQL 17, Celery,
Redis, Docker, GitHub Actions

## How to run

You need only [Docker](https://docs.docker.com/get-started/get-docker/).

```bash
git clone https://github.com/Barto516/library-service.git
cd library-service
cp .env.sample .env
docker compose up --build
```

The API is available at http://127.0.0.1:8000/. In another terminal you can
create an admin and load a few sample books:

```bash
docker compose exec app python manage.py createsuperuser
docker compose exec app python manage.py loaddata books
```

Docker starts five services:

| Service | Purpose |
|---|---|
| `app` | the API |
| `db` | PostgreSQL database |
| `redis` | queue of background tasks |
| `worker` | Celery worker, sends the Telegram messages |
| `beat` | Celery beat, starts the daily check at 9:00 |

## Getting access

1. Create a user: `POST /api/users/`
2. Get tokens: `POST /api/users/token/`
3. Send the access token in the **`Authorize`** header:

```
Authorize: Bearer <access token>
```

The header is called `Authorize`, not `Authorization`, which makes it easier to
work with the ModHeader browser extension. In Swagger click the **Authorize**
button and enter `Bearer <access token>` in the `jwtAuth` field.

You can also use the browsable API in the browser after logging in at
http://127.0.0.1:8000/api-auth/login/.

The access token is valid for 30 minutes. Get a new one with
`POST /api/users/token/refresh/`.

## Endpoints

| Method | Address | Description | Access |
|---|---|---|---|
| POST | `/api/users/` | register | everyone |
| POST | `/api/users/token/` | get tokens | everyone |
| POST | `/api/users/token/refresh/` | refresh the access token | everyone |
| GET, PUT, PATCH | `/api/users/me/` | own profile | logged in |
| GET | `/api/books/`, `/api/books/<id>/` | books | everyone |
| POST | `/api/books/` | add a book | admin |
| PUT, PATCH, DELETE | `/api/books/<id>/` | change or delete a book | admin |
| GET | `/api/borrowings/`, `/api/borrowings/<id>/` | borrowings | own or all for admins |
| POST | `/api/borrowings/` | borrow a book | logged in |
| POST | `/api/borrowings/<id>/return/` | return a book | borrower or admin |

Full documentation: `/api/doc/swagger/` and `/api/doc/redoc/`.

### Borrow a book

```
POST /api/borrowings/

{"book": 1, "expected_return_date": "2027-01-15"}
```

The return date must be later than today and the book must be available. The
borrowing is assigned to the logged-in user.

### Filter borrowings

| Parameter | Example | Result |
|---|---|---|
| `is_active` | `?is_active=true` | books that are not returned yet |
| `is_active` | `?is_active=false` | returned books |
| `user_id` | `?user_id=2` | borrowings of one user, for admins |

The parameters can be used together: `?user_id=2&is_active=true`.

### Return a book

```
POST /api/borrowings/1/return/
```

No data is needed. Today is saved as the actual return date and the inventory
of the book goes up by 1. A second attempt ends with the status 400.

## Telegram notifications

The project works without Telegram, the messages are then skipped. To turn them
on:

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Create a group, add the bot to it and send any message there.
3. Open `https://api.telegram.org/bot<token>/getUpdates` and find `chat` → `id`.
4. Save both values in `.env` and restart the project:

```
TELEGRAM_BOT_TOKEN=<token>
TELEGRAM_CHAT_ID=<chat id>
```

The token works like a password, so it must never get into the repository.

The check of overdue borrowings starts every day at 9:00. You can also start it
at any time:

```bash
docker compose exec app celery -A library_service call borrowings.tasks.check_overdue_borrowings
```

## Tests

```bash
docker compose exec app coverage run manage.py test
docker compose exec app coverage report
```

GitHub Actions check the code style, run the tests and start the whole project
in Docker after every push.
