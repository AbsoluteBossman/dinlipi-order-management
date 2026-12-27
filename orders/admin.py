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


register_view_only(m.Order, list_display=["ref", "buyer", "state", "ship_date"], list_filter=["state"],
                   search_fields=["ref"])
register_view_only(m.Style, list_display=["style_no", "order", "item", "quantity"], search_fields=["style_no"])
register_view_only(m.Operation, list_display=["name", "style", "machine", "count", "smv", "rate"])
register_view_only(m.POLine, list_display=["po_number", "style", "lot", "color", "size", "quantity"])
register_view_only(m.ProductionEntry, list_display=["date", "style", "stage", "line", "quantity", "created_by"],
                   list_filter=["stage", "date"])
register_view_only(m.StyleDocument, list_display=["name", "style", "category", "uploaded_by", "uploaded_on"])
register_view_only(m.AccountEntry, list_display=["date", "order", "head", "sub_head", "amount", "status"],
                   list_filter=["status", "head"])
