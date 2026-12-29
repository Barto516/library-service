from celery import shared_task
from django.utils import timezone

from borrowings.messages import get_overdue_message
from borrowings.models import Borrowing
from notifications.tasks import send_telegram_message


@shared_task
def check_overdue_borrowings() -> None:
    """Send a separate notification about every overdue borrowing."""
    overdue_borrowings = Borrowing.objects.filter(
        actual_return_date=None,
        expected_return_date__lte=timezone.localdate(),
    ).select_related("book", "user")

    if not overdue_borrowings:
        send_telegram_message.delay("No borrowings overdue today!")

    for borrowing in overdue_borrowings:
        send_telegram_message.delay(get_overdue_message(borrowing))
