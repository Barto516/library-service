from rest_framework import mixins, viewsets

from borrowings.models import Borrowing
from borrowings.serializers import BorrowingReadSerializer


class BorrowingViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Borrowings are available only for logged-in users."""

    queryset = Borrowing.objects.select_related("book", "user")
    serializer_class = BorrowingReadSerializer
