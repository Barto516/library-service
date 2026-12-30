from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from books.models import Book
from books.permissions import IsAdminOrReadOnly
from books.serializers import BookSerializer


class BookViewSet(viewsets.ModelViewSet):
    """Everyone can see the books, only admins can manage them."""

    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = (IsAdminOrReadOnly,)

    def destroy(self, request: Request, *args, **kwargs) -> Response:
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "A book with borrowings cannot be deleted."},
                status=status.HTTP_409_CONFLICT,
            )
