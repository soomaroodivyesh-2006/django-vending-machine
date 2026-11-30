import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
import os
import json
import shutil

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None

# ---------- data ----------
products = [
    {"id": 1, "name": "Lays", "price": 40, "qty": 10, "type": "snack", "image": "static/lays.png"},
    {"id": 2, "name": "Kinder Bueno", "price": 50, "qty": 10, "type": "snack", "image": "static/kinder.png"},
    {"id": 3, "name": "Pepsi", "price": 35, "qty": 10, "type": "drink", "image": "static/pepsi.png"},
    {"id": 4, "name": "Red Bull", "price": 80, "qty": 10, "type": "drink", "image": "static/redbull.png"},
    {"id": 5, "name": "Monster", "price": 85, "qty": 10, "type": "drink", "image": "static/monster.png"},
]


def save_products():
    with open("products.json", "w") as f:
        json.dump(products, f, indent=2)


if os.path.exists("products.json"):
    with open("products.json") as f:
        products = json.load(f)

coins = [1, 5, 10, 20]
notes = [50, 100, 200, 500]

# how many of each coin/note the machine has for change
change_stock = {1: 10, 5: 10, 10: 10, 20: 10, 50: 10, 100: 10, 200: 10, 500: 10}

background_files = ["static/background.jpg", "static/KINDERBACKGROUND.jpg", "static/LAYS.jpg",
                    "static/MONSTERBACKGROUND.jpg", "static/PEPSIBACKGROUND.jpg",
                    "static/REDBULLBACKGROUND.jpg"]

cart = {}        # product id -> quantity
inserted = []    # list of coins/notes inserted
history = []     # list of past payments
sale_done = False

# ---------- window ----------
root = tk.Tk()
root.title("Polytechnic Vending Machine")
root.geometry("1100x700")
root.configure(bg="black")

# ---------- background ----------
bg_images = []
bg_index = 0
bg_label = tk.Label(root, bg="black")
bg_label.place(x=0, y=0, width=1100, height=700)


def load_image(path, w, h):
    if Image is None or not path or not os.path.exists(path):
        return None
    return ImageTk.PhotoImage(Image.open(path).resize((w, h)))


for f in background_files:
    img = load_image(f, 1100, 700)
    if img:
        bg_images.append(img)


def change_background():
    global bg_index
    if bg_images:
        bg_label.config(image=bg_images[bg_index])
        bg_index = (bg_index + 1) % len(bg_images)
    root.after(3000, change_background)


change_background()

# ---------- screens ----------
menu_frame = tk.Frame(root, bg="#141414")
pay_frame = tk.Frame(root, bg="#141414")
history_frame = tk.Frame(root, bg="#141414")
admin_frame = tk.Frame(root, bg="#141414")


def show(frame):
    menu_frame.place_forget()
    pay_frame.place_forget()
    history_frame.place_forget()
    admin_frame.place_forget()
    frame.place(x=15, y=15, width=1070, height=670)


# ================= MENU SCREEN =================
tk.Label(menu_frame, text="Polytechnic Vending Machine", bg="#141414", fg="white",
         font=("Arial", 18)).pack(pady=5)

snack_box = tk.LabelFrame(menu_frame, text="Snacks", bg="#1c1c1c", fg="white")
snack_box.pack(fill="x", padx=10, pady=5)
drink_box = tk.LabelFrame(menu_frame, text="Drinks", bg="#1c1c1c", fg="white")
drink_box.pack(fill="x", padx=10, pady=5)

product_images = []   # keep references so images don't disappear


def show_products():
    for box in (snack_box, drink_box):
        for w in box.winfo_children():
            w.destroy()
    for p in products:
        box = snack_box if p["type"] == "snack" else drink_box
        card = tk.Frame(box, bg="#0d0d0d", bd=1, relief="solid", width=170, height=190)
        card.pack(side="left", padx=5, pady=5)
        card.pack_propagate(False)
        tk.Label(card, text=p["id"], bg="#0d0d0d", fg="#64b5f6", font=("Arial", 14, "bold")).pack()
        img = load_image(p["image"], 100, 80)
        if img:
            product_images.append(img)
            tk.Label(card, image=img, bg="white").pack()
        else:
            tk.Label(card, text="No image", bg="white", width=14, height=4).pack()
        tk.Label(card, text=p["name"], bg="#0d0d0d", fg="white").pack()
        tk.Label(card, text="Price: Rs " + str(p["price"]), bg="#0d0d0d", fg="white").pack()
        tk.Label(card, text="Quantity: " + str(p["qty"]), bg="#0d0d0d", fg="white").pack()


order_frame = tk.Frame(menu_frame, bg="#1c1c1c")
order_frame.pack(fill="x", padx=10, pady=5)

tk.Label(order_frame, text="Product ID", bg="#1c1c1c", fg="white").grid(row=0, column=0, padx=5)
tk.Label(order_frame, text="Quantity", bg="#1c1c1c", fg="white").grid(row=0, column=1, padx=5)
id_entry = tk.Entry(order_frame, width=10)
id_entry.grid(row=1, column=0, padx=5, pady=5)
qty_entry = tk.Entry(order_frame, width=10)
qty_entry.grid(row=1, column=1, padx=5, pady=5)

message_label = tk.Label(menu_frame, text="", bg="#141414", fg="white", font=("Arial", 11))
message_label.pack()
cart_label = tk.Label(menu_frame, text="Your cart: nothing added yet.", bg="#141414", fg="white",
                      font=("Arial", 12), justify="left", wraplength=1000)
cart_label.pack(pady=5)


def find_product(pid):
    for p in products:
        if p["id"] == pid:
            return p
    return None


def cart_total():
    total = 0
    for pid in cart:
        total += find_product(pid)["price"] * cart[pid]
    return round(total)


def update_cart_label():
    if not cart:
        cart_label.config(text="Your cart: nothing added yet.")
        return
    text = "Your cart:\n"
    for pid in cart:
        p = find_product(pid)
        text += str(cart[pid]) + " x " + p["name"] + " - Rs " + str(p["price"] * cart[pid]) + "\n"
    text += "Total: Rs " + str(cart_total())
    cart_label.config(text=text)


def add_to_cart():
    try:
        pid = int(id_entry.get())
        q = int(qty_entry.get())
    except ValueError:
        message_label.config(text="Please enter numbers only.", fg="red")
        return
    p = find_product(pid)
    if p is None:
        message_label.config(text="Product not found.", fg="red")
        return
    if q < 1:
        message_label.config(text="Quantity must be at least 1.", fg="red")
        return
    already = cart.get(pid, 0)
    if already + q > p["qty"]:
        message_label.config(text="Only " + str(p["qty"]) + " " + p["name"] + " available.", fg="red")
        return
    cart[pid] = already + q
    message_label.config(text="Added " + str(q) + " x " + p["name"], fg="lightgreen")
    id_entry.delete(0, tk.END)
    qty_entry.delete(0, tk.END)
    update_cart_label()


def go_to_payment():
    global sale_done
    if not cart:
        message_label.config(text="Your cart is empty.", fg="red")
        return
    inserted.clear()
    sale_done = False
    show_payment_items()
    show(pay_frame)


def exit_cart():
    cart.clear()
    message_label.config(text="Cart cleared.", fg="lightgreen")
    update_cart_label()


tk.Button(order_frame, text="Add to cart", bg="#2e7d32", fg="white", command=add_to_cart).grid(row=1, column=2, padx=5)
tk.Button(order_frame, text="Proceed to payment", bg="#1565c0", fg="white", command=go_to_payment).grid(row=1, column=3, padx=5)
tk.Button(order_frame, text="Exit", bg="#b71c1c", fg="white", command=exit_cart).grid(row=1, column=4, padx=5)
tk.Button(menu_frame, text="Payment history", fg="#1565c0",
          command=lambda: (show_history(), show(history_frame))).place(x=940, y=8)
tk.Button(menu_frame, text="Admin", fg="#1565c0",
          command=lambda: (refresh_admin_table(), show(admin_frame))).place(x=860, y=8)

# ================= PAYMENT SCREEN =================
tk.Label(pay_frame, text="Payment", bg="#141414", fg="white", font=("Arial", 20)).pack(anchor="w", padx=10, pady=5)

left = tk.Frame(pay_frame, bg="#1c1c1c")
left.pack(side="left", fill="both", expand=True, padx=10, pady=5)
right = tk.Frame(pay_frame, bg="#1c1c1c")
right.pack(side="left", fill="both", expand=True, padx=10, pady=5)

tk.Label(left, text="Ordered items", bg="#1c1c1c", fg="white", font=("Arial", 13)).pack(anchor="w")
table = ttk.Treeview(left, columns=("name", "qty", "sub"), show="headings", height=8)
table.heading("name", text="Product")
table.heading("qty", text="Quantity")
table.heading("sub", text="Subtotal")
table.column("name", width=150)
table.column("qty", width=70)
table.column("sub", width=90)
table.pack(padx=5, pady=5)

totals_label = tk.Label(left, text="", bg="#1c1c1c", fg="white", font=("Arial", 11, "bold"))
totals_label.pack(anchor="w", padx=5)
result_label = tk.Label(left, text="", bg="#1c1c1c", fg="white", wraplength=400, justify="left")
result_label.pack(anchor="w", padx=5, pady=10)

tk.Label(right, text="Insert money", bg="#1c1c1c", fg="white", font=("Arial", 13)).pack(anchor="w")
money_buttons = []


def make_row(values, color):
    row = tk.Frame(right, bg="#1c1c1c")
    row.pack(pady=10)
    for v in values:
        b = tk.Button(row, text="Rs " + str(v), width=8, height=3, bg=color,
                      command=lambda v=v: insert_money(v))
        b.pack(side="left", padx=5)
        money_buttons.append(b)


make_row(coins, "#d3d7dc")
make_row(notes, "#81c784")

tk.Label(right, text="Scan to pay", bg="#1c1c1c", fg="white", font=("Arial", 13)).pack(anchor="w", pady=(20, 0))
qr_image = load_image("static/qr.png", 150, 150)
if qr_image:
    tk.Label(right, image=qr_image, bg="white").pack(pady=5)
else:
    tk.Label(right, text="QR code", bg="white", width=20, height=8).pack(pady=5)


def show_payment_items():
    for row in table.get_children():
        table.delete(row)
    for pid in cart:
        p = find_product(pid)
        table.insert("", "end", values=(p["name"], cart[pid], "Rs " + str(p["price"] * cart[pid])))
    result_label.config(text="", bg="#1c1c1c")
    cancel_button.config(state="normal")
    for b in money_buttons:
        b.config(state="normal")
    update_totals()


def update_totals():
    paid = sum(inserted)
    remaining = max(cart_total() - paid, 0)
    text = "Total to pay: Rs " + str(cart_total()) + "    Inserted: Rs " + str(paid)
    if not sale_done:
        text += "    Remaining: Rs " + str(remaining)
    totals_label.config(text=text)


def count_money(money_list):
    """turn [10, 10, 50] into {10: 2, 50: 1}"""
    counts = {}
    for m in money_list:
        counts[m] = counts.get(m, 0) + 1
    return counts


def money_text(counts):
    if not counts:
        return "None"
    parts = []
    for v in sorted(counts, reverse=True):
        parts.append(str(counts[v]) + " x Rs " + str(v))
    return ", ".join(parts)


def make_change(amount, stock):
    """give change starting from the biggest note/coin. returns None if not possible"""
    result = {}
    for v in sorted(stock, reverse=True):
        take = min(stock[v], amount // v)
        if take > 0:
            result[v] = take
            amount -= take * v
    if amount == 0:
        return result
    return None


def insert_money(value):
    inserted.append(value)
    update_totals()
    if sum(inserted) >= cart_total():
        finish_sale()


def finish_sale():
    global sale_done
    sale_done = True
    paid = sum(inserted)
    change = paid - cart_total()

    # money in the machine after the customer's money is added
    stock = dict(change_stock)
    for v in inserted:
        stock[v] += 1

    change_parts = make_change(change, stock)

    if change_parts is None:
        result_label.config(text="Sorry, no exact change available.\nRs " + str(paid) +
                            " is returned: " + money_text(count_money(inserted)), bg="#7f1d1d")
    else:
        for v in inserted:
            change_stock[v] += 1
        for v in change_parts:
            change_stock[v] -= change_parts[v]
        for pid in cart:
            find_product(pid)["qty"] -= cart[pid]
        save_products()
        history.append({
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "paid": paid,
            "inserted": money_text(count_money(inserted)),
            "change": change,
            "change_money": money_text(change_parts),
        })
        text = "Thank you! Enjoy your snacks and drinks."
        if change > 0:
            text += "\nYour change: Rs " + str(change) + " - " + money_text(change_parts)
        result_label.config(text=text, bg="#1b5e20")

    cancel_button.config(state="disabled")
    for b in money_buttons:
        b.config(state="disabled")
    update_totals()
    root.after(6000, back_to_menu)


def back_to_menu():
    cart.clear()
    inserted.clear()
    show_products()
    update_cart_label()
    message_label.config(text="")
    show(menu_frame)


def cancel_order():
    refund = sum(inserted)
    text = "Order cancelled."
    if refund > 0:
        text += " Rs " + str(refund) + " returned: " + money_text(count_money(inserted))
    cart.clear()
    inserted.clear()
    show_products()
    update_cart_label()
    message_label.config(text=text, fg="lightgreen")
    show(menu_frame)


cancel_button = tk.Button(left, text="Cancel order", fg="red", command=cancel_order)
cancel_button.pack(anchor="w", padx=5, pady=10)

# ================= HISTORY SCREEN =================
tk.Label(history_frame, text="Payment history", bg="#141414", fg="white", font=("Arial", 20)).pack(anchor="w", padx=10, pady=5)
tk.Button(history_frame, text="Back to vending machine", command=lambda: show(menu_frame)).pack(anchor="w", padx=10)

history_table = ttk.Treeview(history_frame, show="headings",
                             columns=("time", "paid", "inserted", "change", "change_money"))
history_table.heading("time", text="Date and time")
history_table.heading("paid", text="Amount inserted")
history_table.heading("inserted", text="Inserted notes/coins")
history_table.heading("change", text="Change returned")
history_table.heading("change_money", text="Change notes/coins")
history_table.column("time", width=150)
history_table.column("paid", width=110)
history_table.column("inserted", width=300)
history_table.column("change", width=110)
history_table.column("change_money", width=300)
history_table.pack(fill="both", expand=True, padx=10, pady=10)


def show_history():
    for row in history_table.get_children():
        history_table.delete(row)
    if not history:
        history_table.insert("", "end", values=("No payments have been recorded yet.", "", "", "", ""))
    for h in reversed(history):
        history_table.insert("", "end", values=(h["time"], "Rs " + str(h["paid"]), h["inserted"],
                                                "Rs " + str(h["change"]), h["change_money"]))


# ================= ADMIN SCREEN =================
tk.Label(admin_frame, text="Admin Panel", bg="#141414", fg="white", font=("Arial", 20)).pack(anchor="w", padx=10, pady=5)
tk.Button(admin_frame, text="Back to vending machine",
          command=lambda: (show_products(), show(menu_frame))).pack(anchor="w", padx=10)

admin_table = ttk.Treeview(admin_frame, columns=("id", "name", "price", "qty", "type", "image"),
                           show="headings", height=8)
for col, text, w in (("id", "ID", 50), ("name", "Name", 150), ("price", "Price", 70),
                     ("qty", "Quantity", 70), ("type", "Type", 80), ("image", "Image", 250)):
    admin_table.heading(col, text=text)
    admin_table.column(col, width=w)
admin_table.pack(fill="x", padx=10, pady=10)

form = tk.Frame(admin_frame, bg="#1c1c1c")
form.pack(fill="x", padx=10, pady=5)

admin_id_var = tk.StringVar()
name_var = tk.StringVar()
price_var = tk.StringVar()
qty_var = tk.StringVar()
type_var = tk.StringVar(value="snack")
image_var = tk.StringVar()

labels = ["Product ID", "Name", "Price", "Quantity", "Type", "Image"]
for i, text in enumerate(labels):
    tk.Label(form, text=text, bg="#1c1c1c", fg="white").grid(row=i, column=0, sticky="w", padx=10, pady=4)

tk.Entry(form, textvariable=admin_id_var, width=30).grid(row=0, column=1, pady=4)
tk.Entry(form, textvariable=name_var, width=30).grid(row=1, column=1, pady=4)
tk.Entry(form, textvariable=price_var, width=30).grid(row=2, column=1, pady=4)
tk.Entry(form, textvariable=qty_var, width=30).grid(row=3, column=1, pady=4)
ttk.Combobox(form, textvariable=type_var, values=["snack", "drink"],
             state="readonly", width=27).grid(row=4, column=1, pady=4)
tk.Entry(form, textvariable=image_var, width=30, state="readonly").grid(row=5, column=1, pady=4)


def refresh_admin_table():
    for row in admin_table.get_children():
        admin_table.delete(row)
    for p in products:
        admin_table.insert("", "end", values=(p["id"], p["name"], p["price"], p["qty"], p["type"], p["image"]))


def clear_form():
    admin_id_var.set("")
    name_var.set("")
    price_var.set("")
    qty_var.set("")
    type_var.set("snack")
    image_var.set("")


def select_row(event):
    selected = admin_table.selection()
    if not selected:
        return
    v = admin_table.item(selected[0])["values"]
    admin_id_var.set(v[0])
    name_var.set(v[1])
    price_var.set(v[2])
    qty_var.set(v[3])
    type_var.set(v[4])
    image_var.set(v[5])


admin_table.bind("<<TreeviewSelect>>", select_row)


def browse_image():
    path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg")])
    if not path:
        return
    if not os.path.exists("static"):
        os.mkdir("static")
    new_path = "static/" + os.path.basename(path)
    try:
        shutil.copy(path, new_path)
    except shutil.SameFileError:
        pass
    image_var.set(new_path)


def read_form():
    """check the form and return the values, or None if something is wrong"""
    try:
        pid = int(admin_id_var.get())
        price = float(price_var.get())
        qty = int(qty_var.get())
    except ValueError:
        messagebox.showerror("Error", "ID, price and quantity must be numbers.")
        return None
    if name_var.get().strip() == "":
        messagebox.showerror("Error", "Name cannot be empty.")
        return None
    if price < 0 or qty < 0:
        messagebox.showerror("Error", "Price and quantity cannot be negative.")
        return None
    if price.is_integer():
        price = int(price)
    return {"id": pid, "name": name_var.get().strip(), "price": price,
            "qty": qty, "type": type_var.get(), "image": image_var.get()}


def add_product():
    p = read_form()
    if p is None:
        return
    if find_product(p["id"]) is not None:
        messagebox.showerror("Error", "That Product ID already exists. Use Update instead.")
        return
    products.append(p)
    save_products()
    refresh_admin_table()
    clear_form()


def update_product():
    p = read_form()
    if p is None:
        return
    old = find_product(p["id"])
    if old is None:
        messagebox.showerror("Error", "Product not found. Use Add instead.")
        return
    old.update(p)
    save_products()
    refresh_admin_table()
    clear_form()


def delete_product():
    try:
        pid = int(admin_id_var.get())
    except ValueError:
        messagebox.showerror("Error", "Select a product first.")
        return
    p = find_product(pid)
    if p is None:
        messagebox.showerror("Error", "Product not found.")
        return
    if messagebox.askyesno("Delete", "Delete " + p["name"] + "?"):
        products.remove(p)
        cart.pop(pid, None)
        save_products()
        refresh_admin_table()
        clear_form()


tk.Button(form, text="Browse...", command=browse_image).grid(row=5, column=2, padx=5)

admin_buttons = tk.Frame(admin_frame, bg="#141414")
admin_buttons.pack(anchor="w", padx=10, pady=10)
tk.Button(admin_buttons, text="Add product", bg="#2e7d32", fg="white", command=add_product).pack(side="left", padx=5)
tk.Button(admin_buttons, text="Update selected", bg="#1565c0", fg="white", command=update_product).pack(side="left", padx=5)
tk.Button(admin_buttons, text="Delete selected", bg="#b71c1c", fg="white", command=delete_product).pack(side="left", padx=5)
tk.Button(admin_buttons, text="Clear form", command=clear_form).pack(side="left", padx=5)

# ---------- start ----------
show_products()
show(menu_frame)
root.mainloop()