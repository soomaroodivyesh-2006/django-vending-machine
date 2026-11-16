from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    # Base class: the columns that snacks and drinks share.
    # abstract = True means Django will NOT make a table for this class.
    product_id = models.CharField(max_length=10, primary_key=True)
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    quantity = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/", blank=True, null=True)

    class Meta:
        abstract = True

    def __str__(self):                      # fixed: two underscores each side
        return f"{self.product_id} - {self.name}"


class Snack(Product):
    pass


class Drink(Product):
    pass


class MoneyStock(models.Model):
    KIND_CHOICES = [('coin', "Coin"), ('note', "Note")]

    value = models.PositiveIntegerField(primary_key=True, validators=[MinValueValidator(1)])
    kind = models.CharField(max_length=4, choices=KIND_CHOICES)
    quantity = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="money/", blank=True, null=True)

    class Meta:
        ordering = ["value"]

    def __str__(self):                      # fixed: two underscores each side
        return f"{self.get_kind_display()} Rs {self.value}"


class PaymentLog(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    amount_inserted = models.PositiveIntegerField()
    inserted_money = models.JSONField()
    change_amount = models.PositiveIntegerField()
    change_money = models.JSONField()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment on {self.created_at:%Y-%m-%d %H:%M:%S}"

    # ---- helpers used by the table on the payment page ----
    @staticmethod
    def _describe(data):
        """{"50": 1, "10": 2} -> '1 × Note Rs 50, 2 × Coin Rs 10'"""
        kinds = {m.value: m.kind for m in MoneyStock.objects.all()}
        parts = []
        for value, qty in sorted(((int(k), v) for k, v in (data or {}).items()), reverse=True):
            if qty:
                label = "Coin" if kinds.get(value) == "coin" else "Note"
                parts.append(f"{qty} × {label} Rs {value}")
        return ", ".join(parts) or "None"

    @property
    def inserted_text(self):
        return self._describe(self.inserted_money)

    @property
    def change_text(self):
        return self._describe(self.change_money)