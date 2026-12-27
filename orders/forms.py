"""Field validation for data coming from the screens."""
from django import forms

from . import models as m


class OrderForm(forms.Form):
    buyer = forms.CharField(max_length=120, label="Buyer")
    season = forms.CharField(max_length=40, label="Season")
    merch = forms.CharField(max_length=80, label="Merchandiser")
    date = forms.DateField(label="Order date")
    ship = forms.DateField(label="Ship date")
    currency = forms.ChoiceField(choices=m.Order.CURRENCIES, label="Currency")
    pay = forms.CharField(max_length=120, required=False, label="Payment terms")
    state = forms.ChoiceField(choices=m.Order.State.choices, label="State")
    remarks = forms.CharField(required=False, label="Remarks")


class StyleForm(forms.Form):
    no = forms.CharField(max_length=40, label="Style no")
    name = forms.CharField(max_length=160, label="Description")
    item = forms.ChoiceField(choices=m.choices(m.ITEMS), label="Item")
    fabric = forms.CharField(max_length=160, required=False, label="Fabric")
    qty = forms.IntegerField(min_value=1, max_value=10_000_000, label="Order qty")
    fob = forms.DecimalField(min_value=0, max_digits=10, decimal_places=2, required=False, label="Target FOB")
    colors = forms.CharField(max_length=240, required=False, label="Colors")


class OperationForm(forms.Form):
    op = forms.CharField(max_length=120, label="Operation")
    m = forms.ChoiceField(choices=m.choices(m.MACHINES), label="Machine")
    count = forms.IntegerField(min_value=1, max_value=50, label="Count")
    smv = forms.DecimalField(min_value=0, max_digits=7, decimal_places=2, required=False, label="SMV")
    rate = forms.DecimalField(min_value=0, max_digits=8, decimal_places=2, required=False, label="Rate")


class WorkSlotForm(forms.Form):
    date = forms.DateField(label="Work date")
    line = forms.ChoiceField(choices=m.choices(m.LINES), label="Line")


class POForm(forms.Form):
    po = forms.CharField(max_length=40, label="PO number")
    ship = forms.DateField(label="Ship date")


class POLineForm(forms.Form):
    lot = forms.CharField(max_length=30, required=False, label="Lot")
    color = forms.CharField(max_length=60, required=False, label="Color")
    size = forms.CharField(max_length=30, required=False, label="Size")
    qty = forms.IntegerField(min_value=0, max_value=10_000_000, label="Quantity")


class ProductionForm(forms.Form):
    date = forms.DateField(label="Date")
    stage = forms.ChoiceField(choices=m.choices(m.STAGES), label="Stage")
    line = forms.ChoiceField(choices=m.choices(m.LINES), required=False, label="Line")
    qty = forms.IntegerField(min_value=1, max_value=10_000_000, label="Quantity")


class HeadForm(forms.Form):
    name = forms.CharField(max_length=80, label="Head name")
    type = forms.ChoiceField(choices=m.AccountHead.Type.choices, label="Classified under")
    subs = forms.CharField(required=False, label="Sub heads")


class EntryForm(forms.Form):
    head = forms.CharField(label="Head")
    sub = forms.CharField(max_length=80, label="Sub head")
    style = forms.CharField(required=False, label="Style")
    date = forms.DateField(label="Date of costing")
    ref = forms.CharField(max_length=80, required=False, label="Reference")
    amt = forms.DecimalField(min_value=0, max_digits=14, decimal_places=2, label="Amount")
    status = forms.ChoiceField(choices=m.AccountEntry.Status.choices, label="Status")
    remarks = forms.CharField(required=False, label="Remarks")
