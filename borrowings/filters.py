import django_filters

from borrowings.models import Borrowing


class BorrowingFilter(django_filters.FilterSet):
    user_id = django_filters.NumberFilter(
        label="Id of the user, for admins only"
    )
    is_active = django_filters.BooleanFilter(
        field_name="actual_return_date",
        lookup_expr="isnull",
        label="true: not returned yet, false: already returned",
    )

    class Meta:
        model = Borrowing
        fields = ("user_id", "is_active")
