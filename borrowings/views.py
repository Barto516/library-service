from rest_framework import mixins, viewsets
from rest_framework.serializers import Serializer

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
    """Borrowings are available only for logged-in users."""

    queryset = Borrowing.objects.select_related("book", "user")

    def get_serializer_class(self) -> type[Serializer]:
        if self.action == "create":
            return BorrowingCreateSerializer

        return BorrowingReadSerializer

    def perform_create(self, serializer: Serializer) -> None:
        serializer.save(user=self.request.user)
