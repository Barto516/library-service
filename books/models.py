from django.core.validators import MinValueValidator
from django.db import models


class Book(models.Model):
    class Cover(models.TextChoices):
        HARD = "HARD", "Hard"
        SOFT = "SOFT", "Soft"

    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    cover = models.CharField(max_length=4, choices=Cover)
    inventory = models.PositiveIntegerField(
        help_text="Number of copies available in the library now"
    )
    daily_fee = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=(MinValueValidator(0),),
        help_text="Price of one day in USD",
    )

    class Meta:
        ordering = ("title", "author")
        constraints = (
            models.UniqueConstraint(
                fields=("title", "author", "cover"), name="unique_book"
            ),
            models.CheckConstraint(
                condition=models.Q(daily_fee__gte=0),
                name="daily_fee_not_negative",
            ),
        )

    def __str__(self) -> str:
        return f"{self.title} by {self.author}"
