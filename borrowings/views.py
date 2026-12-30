from functools import partial

from django.db import transaction
from django.db.models import F, QuerySet
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import Serializer

from books.models import Book
from borrowings.filters import BorrowingFilter
from borrowings.messages import get_new_borrowing_message
from borrowings.models import Borrowing
from borrowings.serializers import (
    BorrowingCreateSerializer,
    BorrowingReadSerializer,
)
from notifications.tasks import send_telegram_message


class BorrowingViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Users can see and return their own borrowings, admins all of them."""

    queryset = Borrowing.objects.select_related("book", "user")
    filterset_class = BorrowingFilter

    def get_queryset(self) -> QuerySet[Borrowing]:
        queryset = super().get_queryset()

        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)

        return queryset

    def get_serializer_class(self) -> type[Serializer]:
        if self.action == "create":
            return BorrowingCreateSerializer

        return BorrowingReadSerializer

    def perform_create(self, serializer: Serializer) -> None:
        borrowing = serializer.save(user=self.request.user)

        # A problem with the queue must not break the borrowing itself
        transaction.on_commit(
            partial(
                send_telegram_message.delay,
                get_new_borrowing_message(borrowing),
            ),
            robust=True,
        )

    @extend_schema(request=None, responses=BorrowingReadSerializer)
    @action(methods=("POST",), detail=True, url_path="return")
    def return_book(self, request: Request, pk: int = None) -> Response:
        """Return the book to the library.

        No data is needed. Today is saved as the actual return date and the
        inventory of the book goes up by 1. It can be done only once.
        """
        borrowing = self.get_object()

        with transaction.atomic():
            # One query checks and saves the date, so two requests sent
            # at the same time cannot return the same book twice
            updated = Borrowing.objects.filter(
                pk=borrowing.pk, actual_return_date=None
            ).update(actual_return_date=timezone.localdate())

            if not updated:
                raise ValidationError("This book has already been returned.")

            Book.objects.filter(pk=borrowing.book_id).update(
                inventory=F("inventory") + 1
            )

        borrowing.refresh_from_db()
        return Response(self.get_serializer(borrowing).data)
