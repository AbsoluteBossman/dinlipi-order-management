"""Django admin.

Master data (buyers, employees, account heads) can be edited here. Transaction
records are view-only so that the business rules in services.py cannot be bypassed.
"""
from django.contrib import admin

from . import models as m


class ViewOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


def register_view_only(model, **options):
    admin.site.register(model, type(f"{model.__name__}Admin", (ViewOnlyAdmin,), options))


class SubHeadInline(admin.TabularInline):
    model = m.SubHead
    extra = 0


@admin.register(m.Buyer)
class BuyerAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.register(m.Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ["code", "name"]
    search_fields = ["code", "name"]


@admin.register(m.AccountHead)
class AccountHeadAdmin(admin.ModelAdmin):
    list_display = ["name", "type"]
    inlines = [SubHeadInline]


register_view_only(
    m.Order, list_display=["ref", "buyer", "season", "merchandiser", "state", "order_date", "ship_date"],
    list_filter=["state", "buyer", "season"], search_fields=["ref", "buyer__name", "merchandiser"],
    date_hierarchy="ship_date")
register_view_only(
    m.Style, list_display=["style_no", "description", "order", "item", "quantity",
                           "ob_status", "po_status", "prod_status", "docs_status"],
    list_filter=["item", "prod_status"], search_fields=["style_no", "description", "order__ref"])
register_view_only(
    m.Operation, list_display=["name", "style", "machine", "count", "smv", "rate"],
    list_filter=["machine"], search_fields=["name", "style__style_no"])
register_view_only(
    m.POLine, list_display=["po_number", "style", "lot", "color", "size", "quantity", "ship_date"],
    list_filter=["color"], search_fields=["po_number", "style__style_no"])
register_view_only(
    m.ProductionEntry, list_display=["date", "style", "stage", "line", "quantity", "created_by"],
    list_filter=["stage", "line", "date"], search_fields=["style__style_no"])
register_view_only(
    m.StyleDocument, list_display=["name", "style", "category", "uploaded_by", "uploaded_on"],
    list_filter=["category"], search_fields=["name", "style__style_no"])
register_view_only(
    m.AccountEntry, list_display=["date", "order", "style", "head", "sub_head", "amount", "status"],
    list_filter=["status", "head"], search_fields=["order__ref", "sub_head", "reference"])
