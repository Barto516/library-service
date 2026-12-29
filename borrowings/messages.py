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
