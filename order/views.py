import math                                              # math.ceil rounds the total UP to a whole rupee
from .models import PaymentLog
from django.contrib import messages                  # one-time messages shown on the next page
from django.db import transaction                    # transaction.atomic(): save everything or nothing
from django.db.models import F                       # lets the database do "quantity - 2" itself
from django.shortcuts import render, redirect        # render = build a page, redirect = go to another page

from .models import Snack, Drink, MoneyStock, PaymentLog


class NotEnoughStock(Exception):
    # Our own error. We raise it when a product ran out during payment
    # so that transaction.atomic() cancels every change.
    pass


# ---------------------------------------------------------------- cart helpers

def find_product(product_id):
    # Look for the ID in the snack table first, then in the drink table.
    for model in (Snack, Drink):
        product = model.objects.filter(pk=product_id).first()   # first() gives None when nothing matches
        if product:
            return product
    return None                                             # not found in either table


def get_cart(request):
    # Turn the saved cart {"A1": 2, "B3": 1} into rows the page can show.
    cart = request.session.get("cart", {})               # {} if nothing was added yet
    rows = []                                            # one dictionary per product in the cart
    total = 0                                            # grand total in rupees
    for product_id, qty in cart.items():
        product = find_product(product_id)
        if product is None:                              # product was deleted in the admin: skip it
            continue
        subtotal = product.price * qty
        rows.append({"product": product, "qty": qty, "subtotal": subtotal})
        total += subtotal
    rows.sort(key=lambda row: (len(row["product"].product_id), row["product"].product_id))  # A1, A2, A10
    return rows, total


def add_to_cart(request, product_id, qty_text):
    # Check what the customer typed and add it to the cart. Returns True or False.
    product_id = product_id.strip().upper()              # " a1 " becomes "A1"

    try:
        qty = int(qty_text)                              # the form sends text, so convert to a number
    except ValueError:
        messages.error(request, "Please type a valid quantity.")
        return False

    if qty < 1:
        messages.error(request, "Quantity must be at least 1.")
        return False

    product = find_product(product_id)
    if product is None:
        messages.error(request, f"No product with ID {product_id}.")
        return False

    cart = request.session.get("cart", {})
    already = cart.get(product_id, 0)                    # how many of this product are already in the cart
    if already + qty > product.quantity:                 # cannot order more than what is left
        messages.error(request, f"Only {product.quantity} of {product.name} left.")
        return False

    cart[product_id] = already + qty
    request.session["cart"] = cart                       # save the cart back into the session
    messages.success(request, f"Added {qty} x {product.name}.")
    return True


# ---------------------------------------------------------------- payment helpers

def make_change(amount, available):
    # Give change with the biggest coins/notes first. available = {value: how many we have}.
    # Returns {value: how many to give}, or None if exact change is impossible.
    change = {}
    for value in sorted(available, reverse=True):    # 200, 100, 50, 25, 20, ...
        count = min(amount // value, available[value])   # as many as fit, but no more than we own
        if count > 0:
            change[value] = count
            amount -= count * value
    if amount != 0:                                  # something is left that we cannot pay
        return None
    return change


def money_list(money_dict):
    # {10: 1, 5: 2} -> [{"value": 10, "count": 1}, {"value": 5, "count": 2}] (biggest first, for the page)
    return [{"value": v, "count": money_dict[v]} for v in sorted(money_dict, reverse=True)]


def item_list(rows):
    # Plain copy of the cart for the page and the receipt (the session can only keep simple values).
    items = []
    for row in rows:
        product = row["product"]
        items.append({
            "name": product.name,
            "qty": row["qty"],
            "subtotal": float(row["subtotal"]),
            "image": product.image.url if product.image else "",
        })
    return items


def finish_sale(rows, need, inserted):
    # Called when the customer has paid enough. Updates stock and cash and returns a receipt dictionary.
    money = {int(value): count for value, count in inserted.items()}    # session keys are text, make them numbers
    paid = sum(value * count for value, count in money.items())
    change = paid - need
    items = item_list(rows)

    def money_details(parts):
        denominations = MoneyStock.objects.in_bulk(parts)
        return [
            {
                "kind": denominations[value].kind,
                "denomination": value,
                "count": count,
            }
            for value, count in sorted(parts.items(), reverse=True)
        ]

    def log_payment(returned_amount, returned_money):
        PaymentLog.objects.create(
            amount_inserted=paid,
            inserted_money=money_details(money),
            change_amount=returned_amount,
            change_money=money_details(returned_money),
        )

    def refund(reason):
        # A failed sale: nothing was changed in the database and the customer gets everything back.
        log_payment(paid, money)
        return {"ok": False, "reason": reason, "items": items, "total": need,
                "paid": paid, "change": paid, "parts": money_list(money)}

    # Cash the machine could give out = its own stock + the money just inserted
    available = {}
    for row in MoneyStock.objects.all():
        available[row.value] = row.quantity + money.get(row.value, 0)

    change_parts = make_change(change, available)
    if change_parts is None:                         # cannot give exact change
        return refund("change")

    try:
        with transaction.atomic():                       # everything inside happens together or not at all
            for row in rows:
                product = row["product"]
                changed = type(product).objects.filter(      # type(product) is Snack or Drink
                    pk=product.pk, quantity__gte=row["qty"]   # only if enough is still left
                ).update(quantity=F("quantity") - row["qty"])
                if changed == 0:                     # nothing updated: not enough stock
                    raise NotEnoughStock

            for value in available:                  # update the cash table
                difference = money.get(value, 0) - change_parts.get(value, 0)   # received minus given
                if difference != 0:
                    MoneyStock.objects.filter(pk=value).update(quantity=F("quantity") + difference)
            log_payment(change, change_parts)
    except NotEnoughStock:                           # the atomic block was undone before we get here
        return refund("stock")

    return {"ok": True, "items": items, "total": need, "paid": paid,
            "change": change, "parts": money_list(change_parts)}


# ---------------------------------------------------------------- pages

def menu_selection(request):
    # Home page: show products, add to cart, go to payment, or clear the order.
    request.session.pop("receipt", None)             # coming back to the menu: forget the old receipt

    if request.method == "POST":
        action = request.POST.get("action")          # which button was pressed
        product_id = request.POST.get("product_id", "").strip()
        qty_text = request.POST.get("quantity", "").strip()

        if action == "add":
            add_to_cart(request, product_id, qty_text)

        elif action == "pay":
            if product_id or qty_text:               # something typed: add it first
                if not add_to_cart(request, product_id, qty_text):
                    return redirect("menu_selection")
            if not request.session.get("cart"):
                messages.error(request, "Your cart is empty.")
                return redirect("menu_selection")
            return redirect("payment")               # go to the payment page

        elif action == "exit":
            request.session.pop("cart", None)
            messages.info(request, "Order cleared.")

        return redirect("menu_selection")            # after a POST always redirect (so refresh does not repeat it)

    # Normal page load: sort by ID length then text so A2 comes before A10
    snacks = sorted(Snack.objects.all(), key=lambda p: (len(p.product_id), p.product_id))
    drinks = sorted(Drink.objects.all(), key=lambda p: (len(p.product_id), p.product_id))
    rows, total = get_cart(request)
    return render(request, "menuselection.html", {
        "snacks": snacks, "drinks": drinks, "cart_rows": rows, "cart_total": total,
    })


def payment_page(request):
    # Payment page: cart list, coin and note buttons, QR picture, then the thank-you message.
    receipt = request.session.get("receipt")         # exists only after the sale is finished
    rows, total = get_cart(request)
    need = math.ceil(total)                          # whole rupees to pay

    if not rows and receipt is None:                 # nothing to pay for
        messages.error(request, "Your cart is empty.")
        return redirect("menu_selection")

    inserted = request.session.get("inserted", {})   # money inserted so far {"20": 1, "5": 2}
    paid = sum(int(value) * count for value, count in inserted.items())

    if request.method == "POST" and receipt is None:     # buttons only work before the sale is finished
        action = request.POST.get("action")

        if action == "cancel":
            request.session.pop("cart", None)
            request.session.pop("inserted", None)
            messages.info(request, "Order cancelled.")
            return redirect("menu_selection")

        if action == "insert":
            value = request.POST.get("value", "")
            if value.isdigit() and MoneyStock.objects.filter(pk=int(value)).exists():   # only real coins/notes
                inserted[value] = inserted.get(value, 0) + 1
                request.session["inserted"] = inserted
                paid += int(value)
                if paid >= need:                     # enough money: finish the sale
                    request.session["receipt"] = finish_sale(rows, need, inserted)
                    request.session.pop("cart", None)
                    request.session.pop("inserted", None)
                    return redirect("payment")

    if receipt:                                      # sale finished: show the result
        context = {"done": True, "receipt": receipt, "items": receipt["items"],
                   "total": receipt["total"], "paid": receipt["paid"]}
    else:                                            # still paying
        context = {"done": False, "items": item_list(rows), "total": need,
                   "paid": paid, "remaining": need - paid}

    context["coins"] = MoneyStock.objects.filter(kind="coin")    # rows for the coin buttons
    context["notes"] = MoneyStock.objects.filter(kind="note")    # rows for the note buttons
    return render(request, "payment.html", context)


def payment_history(request):
    return render(request, "payment_history.html", {
        "payments": PaymentLog.objects.all(),
    })