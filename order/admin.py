from django.contrib import admin
from django.utils.html import format_html

from .models import Snack, Drink, MoneyStock, PaymentLog

class ProductAdmin(admin.ModelAdmin):
    # One admin layout shared by Snack and Drink.
    list_display = ("picture", "product_id", "name", "price", "quantity")  # columns in the list page
    list_display_links = ('name',)                             # click the name to open the edit page
    list_editable = ('price', 'quantity')                      # edit price and stock straight in the list
    search_fields = ('product_id', 'name')                     # search box at the top

    def picture(self, obj):
        # Small picture column. obj is one row of the table.
        if obj.image:
            return format_html('<img src="{}" style="height:50px;" />', obj.image.url)
        return "No image"
    picture.short_description = "Image"                        # column title

class MoneyStockAdmin(admin.ModelAdmin):
    list_display = ("kind", "value", "quantity")               # columns in the list page
    list_display_links = ('value',)                            # click the value to open the edit page (upload a photo there)
    list_editable = ('quantity',)                              # restock coins and notes in the list


class PaymentLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "amount_inserted", "inserted_money", "change_amount", "change_money")
    readonly_fields = ("created_at", "amount_inserted", "inserted_money", "change_amount", "change_money")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

# Show the three tables in the admin site
admin.site.register(Snack, ProductAdmin)
admin.site.register(Drink, ProductAdmin)
admin.site.register(MoneyStock, MoneyStockAdmin)
admin.site.register(PaymentLog, PaymentLogAdmin)