from django.test import TestCase

from .models import MoneyStock, PaymentLog, Snack
from .views import finish_sale


class PaymentLogTests(TestCase):
    def test_successful_sale_logs_inserted_money_and_change(self):
        product = Snack.objects.create(
            product_id="A1", name="Snack", price="15.00", quantity=2
        )
        MoneyStock.objects.create(value=5, kind="coin", quantity=1)
        MoneyStock.objects.create(value=20, kind="note", quantity=0)

        result = finish_sale(
            [{"product": product, "qty": 1, "subtotal": product.price}],
            15,
            {"20": 1},
        )

        self.assertTrue(result["ok"])
        log = PaymentLog.objects.get()
        self.assertEqual(log.amount_inserted, 20)
        self.assertEqual(log.inserted_money, [
            {"kind": "note", "denomination": 20, "count": 1}
        ])
        self.assertEqual(log.change_amount, 5)
        self.assertEqual(log.change_money, [
            {"kind": "coin", "denomination": 5, "count": 1}
        ])
        self.assertIsNotNone(log.created_at)

    def test_refunded_payment_is_logged_as_returned_change(self):
        product = Snack.objects.create(
            product_id="A1", name="Snack", price="15.00", quantity=2
        )
        MoneyStock.objects.create(value=20, kind="note", quantity=0)

        result = finish_sale(
            [{"product": product, "qty": 1, "subtotal": product.price}],
            15,
            {"20": 1},
        )

        self.assertFalse(result["ok"])
        log = PaymentLog.objects.get()
        self.assertEqual(log.amount_inserted, 20)
        self.assertEqual(log.inserted_money, [
            {"kind": "note", "denomination": 20, "count": 1}
        ])
        self.assertEqual(log.change_amount, 20)
        self.assertEqual(log.change_money, [
            {"kind": "note", "denomination": 20, "count": 1}
        ])


class PaymentHistoryPageTests(TestCase):
    def test_payment_history_page_displays_saved_records(self):
        PaymentLog.objects.create(
            amount_inserted=20,
            inserted_money=[{"kind": "note", "denomination": 20, "count": 1}],
            change_amount=5,
            change_money=[{"kind": "coin", "denomination": 5, "count": 1}],
        )

        response = self.client.get("/payment-history/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Payment history")
        self.assertContains(response, "Rs 20")
        self.assertContains(response, "1 x note Rs 20")
        self.assertContains(response, "Rs 5")
        self.assertContains(response, "1 x coin Rs 5")
