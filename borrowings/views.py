from django.db.models import QuerySet
from rest_framework import mixins, viewsets
from rest_framework.serializers import Serializer

from borrowings.filters import BorrowingFilter
from borrowings.models import Borrowing
from borrowings.serializers import (
    BorrowingCreateSerializer,
    BorrowingReadSerializer,
)


class BorrowingViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Users can see their own borrowings, admins all of them."""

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
        serializer.save(user=self.request.user)
