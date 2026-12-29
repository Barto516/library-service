from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from books.models import Book
from borrowings.models import Borrowing

User = get_user_model()


def days_from_today(days: int) -> date:
    return timezone.localdate() + timedelta(days=days)


def create_user(email: str = "anna@example.com", **params) -> User:
    return User.objects.create(email=email, **params)


def create_book(**params) -> Book:
    defaults = {
        "title": "Dune",
        "author": "Frank Herbert",
        "cover": Book.Cover.HARD,
        "inventory": 3,
        "daily_fee": "1.50",
    }
    return Book.objects.create(**{**defaults, **params})


def create_borrowing(user: User, book: Book, **params) -> Borrowing:
    defaults = {"expected_return_date": days_from_today(7)}
    return Borrowing.objects.create(
        user=user, book=book, **{**defaults, **params}
    )
