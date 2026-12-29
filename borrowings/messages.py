from django.utils import timezone

from borrowings.models import Borrowing


def get_borrowing_details(borrowing: Borrowing) -> str:
    return (
        f"Borrowing id: {borrowing.id}\n"
        f"Book: {borrowing.book}\n"
        f"User: {borrowing.user.email}\n"
        f"Borrow date: {borrowing.borrow_date}\n"
        f"Expected return date: {borrowing.expected_return_date}"
    )


def get_new_borrowing_message(borrowing: Borrowing) -> str:
    return f"New borrowing\n\n{get_borrowing_details(borrowing)}"


def get_overdue_message(borrowing: Borrowing) -> str:
    days = (timezone.localdate() - borrowing.expected_return_date).days
    return (
        f"Overdue borrowing\n\n{get_borrowing_details(borrowing)}\n"
        f"Days overdue: {days}"
    )
