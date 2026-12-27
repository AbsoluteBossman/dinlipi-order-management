"""Database tables of the Order Management module."""
from django.core.validators import MinValueValidator
from django.db import models

LINES = ["Line-1", "Line-2", "Line-3", "Line-4"]
STAGES = ["Cutting", "Sewing", "Finishing", "Packing"]
MACHINES = ["SNLS", "OL 4T", "OL 5T", "FL", "Bartack", "Button", "Manual", "Iron"]
ITEMS = ["T-Shirt", "Polo Shirt", "Tank Top", "Hoodie", "Sweatshirt", "Jogger",
         "Dress", "Leggings", "Fleece Top", "Sleepwear"]
DOC_CATEGORIES = ["Tech pack", "Approval", "Lab test", "Artwork", "Shipping", "Other"]


def choices(values):
    return [(v, v) for v in values]


class ModuleStatus(models.TextChoices):
    NOT_STARTED = "ns", "Not Started"
    IN_PROGRESS = "ip", "In Progress"
    COMPLETED = "cp", "Completed"


class Counter(models.Model):
    """Running numbers, such as the next order reference."""

    name = models.CharField(max_length=20, unique=True)
    value = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.name}: {self.value}"


class Buyer(models.Model):
    name = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Order(models.Model):
    class State(models.TextChoices):
        NEW = "New"
        RUNNING = "Running"
        SHIPPED = "Shipped"

    CURRENCIES = choices(["USD", "EUR", "GBP", "BDT"])

    ref = models.CharField(max_length=30, unique=True, editable=False)
    buyer = models.ForeignKey(Buyer, on_delete=models.PROTECT, related_name="orders")
    season = models.CharField(max_length=40)
    merchandiser = models.CharField(max_length=80)
    order_date = models.DateField()
    ship_date = models.DateField()
    currency = models.CharField(max_length=3, choices=CURRENCIES, default="USD")
    payment_terms = models.CharField(max_length=120, blank=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.NEW)
    remarks = models.TextField(blank=True)
    rank = models.IntegerField(default=0, editable=False)  # newest orders are listed first

    class Meta:
        ordering = ["-rank", "id"]

    def __str__(self):
        return self.ref


class Style(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="styles")
    style_no = models.CharField(max_length=40, unique=True)
    description = models.CharField(max_length=160)
    item = models.CharField(max_length=30, choices=choices(ITEMS))
    fabric = models.CharField(max_length=160, blank=True)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    fob = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    colors = models.CharField(max_length=240, blank=True)

    ob_status = models.CharField(max_length=2, choices=ModuleStatus.choices, default="ns")
    po_status = models.CharField(max_length=2, choices=ModuleStatus.choices, default="ns")
    prod_status = models.CharField(max_length=2, choices=ModuleStatus.choices, default="ns")
    docs_status = models.CharField(max_length=2, choices=ModuleStatus.choices, default="ns")

    # Line settings used by the operational bulletin capacity figures.
    operators = models.PositiveIntegerField(default=28)
    efficiency = models.PositiveIntegerField(default=60)
    hours = models.PositiveIntegerField(default=10)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.style_no


class Employee(models.Model):
    code = models.CharField(max_length=12, unique=True)
    name = models.CharField(max_length=80)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Operation(models.Model):
    """One row of a style's operational bulletin (OB)."""

    style = models.ForeignKey(Style, on_delete=models.CASCADE, related_name="operations")
    name = models.CharField(max_length=120)
    machine = models.CharField(max_length=20, choices=choices(MACHINES))
    count = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    smv = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    rate = models.DecimalField(max_digits=8, decimal_places=2, default=0)  # Taka per time

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.style} - {self.name}"


class Assignment(models.Model):
    """A worker assigned to an operation for one date and line."""

    operation = models.ForeignKey(Operation, on_delete=models.CASCADE, related_name="assignments")
    work_date = models.DateField()
    line = models.CharField(max_length=10, choices=choices(LINES))
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="assignments")
    count = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(
            fields=["operation", "work_date", "line", "employee"], name="one_assignment_per_worker")]


class POLine(models.Model):
    """One lot / colour / size line. Lines with the same po_number form one PO."""

    style = models.ForeignKey(Style, on_delete=models.CASCADE, related_name="po_lines")
    po_number = models.CharField(max_length=40)
    lot = models.CharField(max_length=30, blank=True)
    color = models.CharField(max_length=60, blank=True)
    size = models.CharField(max_length=30, blank=True)
    quantity = models.PositiveIntegerField(default=0)
    ship_date = models.DateField()
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "PO line"


class ProductionEntry(models.Model):
    style = models.ForeignKey(Style, on_delete=models.CASCADE, related_name="production")
    date = models.DateField()
    stage = models.CharField(max_length=12, choices=choices(STAGES))
    line = models.CharField(max_length=10, choices=choices(LINES), blank=True)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    created_by = models.CharField(max_length=150, blank=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "production entries"


class PayLine(models.Model):
    """Worker pay frozen at the moment a sewing entry is saved."""

    entry = models.ForeignKey(ProductionEntry, on_delete=models.CASCADE, related_name="pay_lines")
    employee = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.PROTECT)
    operation_name = models.CharField(max_length=120)
    line = models.CharField(max_length=10, blank=True)
    pieces = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        ordering = ["id"]


class StyleDocument(models.Model):
    style = models.ForeignKey(Style, on_delete=models.CASCADE, related_name="documents")
    category = models.CharField(max_length=20, choices=choices(DOC_CATEGORIES))
    name = models.CharField(max_length=200)
    file = models.FileField(upload_to="style_docs/%Y/%m", blank=True)
    size_label = models.CharField(max_length=20)
    uploaded_by = models.CharField(max_length=150)
    uploaded_on = models.DateField()

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return self.name


class AccountHead(models.Model):
    class Type(models.TextChoices):
        EARNING = "Earning"
        EXPENDITURE = "Expenditure"

    name = models.CharField(max_length=80, unique=True)
    type = models.CharField(max_length=12, choices=Type.choices)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class SubHead(models.Model):
    head = models.ForeignKey(AccountHead, on_delete=models.CASCADE, related_name="subheads")
    name = models.CharField(max_length=80)

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["head", "name"], name="unique_subhead")]

    def __str__(self):
        return f"{self.head} / {self.name}"


class AccountEntry(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending"
        SETTLED = "Settled"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="entries")
    head = models.ForeignKey(AccountHead, on_delete=models.PROTECT, related_name="entries")
    sub_head = models.CharField(max_length=80)
    style = models.ForeignKey(Style, null=True, blank=True, on_delete=models.SET_NULL, related_name="entries")
    date = models.DateField()
    reference = models.CharField(max_length=80, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "account entries"


class EntryDocument(models.Model):
    entry = models.ForeignKey(AccountEntry, on_delete=models.CASCADE, related_name="documents")
    name = models.CharField(max_length=200)
    file = models.FileField(upload_to="entry_docs/%Y/%m", blank=True)
    size_label = models.CharField(max_length=20)

    class Meta:
        ordering = ["id"]
