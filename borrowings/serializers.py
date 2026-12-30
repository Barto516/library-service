from datetime import date

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework import serializers

from books.models import Book
from books.serializers import BookSerializer
from borrowings.models import Borrowing


class BorrowingReadSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Borrowing
        fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date",
            "book",
            "user",
            "user_email",
        )
        read_only_fields = fields


class BorrowingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Borrowing
        fields = ("id", "borrow_date", "expected_return_date", "book")

    def validate_expected_return_date(self, value: date) -> date:
        if value <= timezone.localdate():
            raise serializers.ValidationError(
                "The return date must be later than today."
            )
        return value

    def validate_book(self, book: Book) -> Book:
        if book.inventory == 0:
            raise serializers.ValidationError("This book is not available.")
        return book

    @transaction.atomic
    def create(self, validated_data: dict) -> Borrowing:
        # Inventory is checked again here, because someone else could have
        # borrowed the last copy after the validation
        updated = Book.objects.filter(
            pk=validated_data["book"].pk, inventory__gt=0
        ).update(inventory=F("inventory") - 1)

        if not updated:
            raise serializers.ValidationError(
                {"book": ["This book is not available."]}
            )

        return super().create(validated_data)
