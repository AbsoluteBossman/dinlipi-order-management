"""Sample data, the same buyers, orders, styles and figures as the prototype."""
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from . import models as m
from .services import pay_breakdown

BUYERS = ["Nordwind Retail (DE)", "Bluepeak Apparel (UK)", "Maison Lune (FR)", "Kestrel Outdoor (US)"]
EMPLOYEES = ["Rahima Khatun", "Sumon Mia", "Shilpi Akter", "Jahid Hasan", "Nasima Begum", "Kamrul Islam",
             "Rokeya Sultana", "Faruk Ahmed", "Morjina Akter", "Babul Hossain", "Salma Khatun",
             "Rubel Sheikh", "Parvin Akter", "Alamgir Kabir"]
ORDERS = [
    ("RF-ORD-2612-001", 0, "SS-27", "Tanvir Ahmed", "2026-11-02", "2027-01-28", "Running"),
    ("RF-ORD-2612-002", 1, "SS-27", "Nusrat Jahan", "2026-11-10", "2027-02-15", "Running"),
    ("RF-ORD-2612-003", 2, "SS-27", "Tanvir Ahmed", "2026-11-21", "2027-03-05", "Running"),
    ("RF-ORD-2612-004", 3, "AW-27", "Rakib Hasan", "2026-12-03", "2027-04-10", "New"),
    ("RF-ORD-2610-018", 0, "Holiday-26", "Nusrat Jahan", "2026-09-14", "2026-12-20", "Running"),
    ("RF-ORD-2609-011", 1, "AW-26", "Rakib Hasan", "2026-08-05", "2026-11-25", "Shipped"),
]
# order index, style no, description, item, fabric, qty, fob, colors, statuses (ob po prod docs), stage %
STYLES = [
    (0, "NW-TS-2701", "Men crew neck tee", "T-Shirt", "100% cotton single jersey 160 GSM", 12000, "3.85", "Navy, White, Grey Mel", "cp cp ip ip", (100, 72, 55, 40)),
    (0, "NW-PL-2702", "Men pique polo", "Polo Shirt", "100% cotton pique 200 GSM", 8000, "6.40", "Black, Sky", "cp cp ip ip", (65, 30, 10, 0)),
    (0, "NW-TK-2703", "Women tank top", "Tank Top", "95/5 cotton spandex 180 GSM", 6000, "2.95", "White, Coral", "ip ns ns ns", (0, 0, 0, 0)),
    (1, "BP-HD-2711", "Unisex pullover hoodie", "Hoodie", "80/20 CVC fleece 280 GSM", 5000, "11.20", "Charcoal, Olive", "cp ip ns ip", (0, 0, 0, 0)),
    (1, "BP-JG-2712", "Men jogger pant", "Jogger", "80/20 CVC fleece 280 GSM", 5000, "9.60", "Charcoal", "ns ns ns ns", (0, 0, 0, 0)),
    (2, "ML-DR-2721", "Women jersey dress", "Dress", "Viscose elastane jersey 190 GSM", 4200, "8.75", "Black, Rose", "cp ip ns ip", (0, 0, 0, 0)),
    (2, "ML-TS-2722", "Women boxy tee", "T-Shirt", "100% organic cotton 180 GSM", 7500, "3.60", "Ecru, Sage, Black", "ip ns ns ns", (0, 0, 0, 0)),
    (2, "ML-LG-2723", "Women leggings", "Leggings", "92/8 cotton elastane 220 GSM", 6000, "4.10", "Black", "ns ns ns ns", (0, 0, 0, 0)),
    (3, "KO-FL-2741", "Men half-zip fleece", "Fleece Top", "Polar fleece 260 GSM", 3600, "12.80", "Forest, Navy", "ns ns ns ns", (0, 0, 0, 0)),
    (3, "KO-TS-2742", "Men performance tee", "T-Shirt", "100% poly mesh 140 GSM", 9000, "3.20", "Royal, Black, Lime", "ns ns ns ns", (0, 0, 0, 0)),
    (4, "NW-SW-2681", "Kids xmas sweatshirt", "Sweatshirt", "Cotton fleece 240 GSM", 7200, "5.90", "Red, Green", "cp cp ip cp", (100, 100, 92, 85)),
    (4, "NW-PJ-2682", "Kids pyjama set", "Sleepwear", "100% cotton interlock 200 GSM", 6000, "6.75", "Red check", "cp cp ip cp", (100, 96, 80, 70)),
    (5, "BP-TS-2661", "Men graphic tee", "T-Shirt", "100% cotton 170 GSM", 10000, "3.45", "Black, White", "cp cp cp cp", (100, 100, 100, 100)),
    (5, "BP-LS-2662", "Men long sleeve tee", "T-Shirt", "100% cotton 180 GSM", 6500, "4.30", "Navy", "cp cp cp cp", (100, 100, 100, 100)),
]
KNIT_HEAVY = {"Hoodie", "Jogger", "Fleece Top", "Sweatshirt"}
OPS_HEAVY = [("Shoulder join", "OL 4T", "0.42"), ("Sleeve attach", "OL 4T", "0.85"), ("Side seam", "OL 4T", "0.95"),
             ("Hood make", "SNLS", "1.20"), ("Hood attach", "OL 4T", "0.70"), ("Pocket attach", "FL", "0.90"),
             ("Cuff + bottom rib", "OL 4T", "1.10"), ("Label attach", "SNLS", "0.35"),
             ("Trimming + QC", "Manual", "0.80"), ("Iron", "Iron", "0.60")]
OPS_LIGHT = [("Shoulder join", "OL 4T", "0.35"), ("Neck rib attach", "OL 4T", "0.42"), ("Neck top stitch", "FL", "0.38"),
             ("Sleeve attach", "OL 4T", "0.70"), ("Side seam", "OL 4T", "0.75"), ("Sleeve hem", "FL", "0.45"),
             ("Bottom hem", "FL", "0.50"), ("Label attach", "SNLS", "0.30"), ("Trimming + QC", "Manual", "0.60"),
             ("Iron", "Iron", "0.45")]
HEADS = [
    ("Export Proceeds", "Earning", ["Advance payment", "LC proceeds", "Final payment"]),
    ("Cash Incentive", "Earning", ["Export incentive", "Duty drawback"]),
    ("BTB LC", "Expenditure", ["LC opening charge", "LC margin", "Acceptance commission", "Interest"]),
    ("Commercial", "Expenditure", ["CNF cost", "Bank charge", "Insurance", "Courier", "Inspection fee"]),
    ("Fabric", "Expenditure", ["Body fabric", "Rib / collar", "Dyeing and finishing"]),
    ("Accessories", "Expenditure", ["Sewing thread", "Labels and tags", "Polybag", "Carton", "Print / embellishment"]),
]
SAMPLE_DOCS = [("Tech pack", "Tech pack {no}.pdf", "2.4 MB"), ("Approval", "Fit sample approval.pdf", "640 KB"),
               ("Lab test", "Fabric lab test report.pdf", "1.1 MB"), ("Artwork", "Print artwork.ai", "8.2 MB"),
               ("Shipping", "Packing list.xlsx", "90 KB")]
UPLOADERS = ["Tanvir Ahmed", "Nusrat Jahan", "Rakib Hasan"]


def clear_data():
    for stored in list(m.StyleDocument.objects.all()) + list(m.EntryDocument.objects.all()):
        if stored.file:
            stored.file.delete(save=False)
    for model in (m.AccountEntry, m.Order, m.AccountHead, m.Assignment, m.PayLine, m.Employee, m.Buyer, m.Counter):
        model.objects.all().delete()


@transaction.atomic
def seed_demo():
    clear_data()
    today = timezone.localdate()
    buyers = [m.Buyer.objects.create(name=n) for n in BUYERS]
    employees = [m.Employee.objects.create(code=f"E-{101 + i}", name=n) for i, n in enumerate(EMPLOYEES)]
    orders = []
    for i, (ref, buyer, season, merch, ordered, ship, state) in enumerate(ORDERS):
        orders.append(m.Order.objects.create(
            ref=ref, buyer=buyers[buyer], season=season, merchandiser=merch, order_date=date.fromisoformat(ordered),
            ship_date=date.fromisoformat(ship), state=state, payment_terms="LC at sight", rank=len(ORDERS) - i))
    m.Counter.objects.create(name="order", value=len(ORDERS) + 1)

    roster_days = sorted({date(2026, 12, 9), date(2026, 12, 11), date(2026, 12, 13), today})
    styles = []
    for number, row in enumerate(STYLES, start=1):
        order_index, no, name, item, fabric, qty, fob, colors, statuses, percents = row
        ob, po, prod, docs = statuses.split()
        order = orders[order_index]
        style = m.Style.objects.create(
            order=order, style_no=no, description=name, item=item, fabric=fabric, quantity=qty, fob=Decimal(fob),
            colors=colors, ob_status=ob, po_status=po, prod_status=prod, docs_status=docs,
            operators=34 if item in KNIT_HEAVY else 28)
        styles.append(style)
        _seed_bulletin(style, number, ob, employees, roster_days)
        _seed_purchase_orders(style, number, po)
        _seed_production(style, percents)
        _seed_documents(style, docs)
    _seed_accounting(orders, styles)


def _seed_bulletin(style, number, status, employees, days):
    if status == "ns":
        return
    source = OPS_HEAVY if style.item in KNIT_HEAVY else OPS_LIGHT
    for j, (name, machine, smv) in enumerate(source[:5 if status == "ip" else 10]):
        count = 2 if name in ("Shoulder join", "Sleeve attach", "Side seam") else 1
        operation = m.Operation.objects.create(
            style=style, name=name, machine=machine, count=count, smv=Decimal(smv),
            rate=(Decimal(smv) * Decimal("0.9")).quantize(Decimal("0.01")))
        rows = []
        for day in days:
            for li, line in enumerate(m.LINES):
                # Whole-number counts: one worker per time the operation is done.
                for k in range(count):
                    worker = employees[(j * 2 + k + number + li * 3) % len(employees)]
                    rows.append(m.Assignment(operation=operation, work_date=day, line=line, employee=worker, count=1))
        m.Assignment.objects.bulk_create(rows)


def _seed_purchase_orders(style, number, status):
    if status == "ns":
        return
    colors = [c.strip() for c in style.colors.split(",")]
    if style.item == "Jogger":
        sizes = [f"{w} x {i}" for w in (30, 32, 34, 36, 38) for i in (30, 32)]
    elif style.item == "Sweatshirt":
        sizes = ["4", "6", "8", "10", "12"]
    elif style.item == "Fleece Top":
        sizes = ["38", "39", "40", "41", "42"]
    else:
        sizes = ["S", "M", "L", "XL", "XXL"]
    position = 0
    for i, color in enumerate(colors[:1] if status == "ip" else colors):
        per_color = round(style.quantity / len(colors))
        for size, share in zip(sizes, (0.15, 0.3, 0.3, 0.17, 0.08)):
            position += 1
            m.POLine.objects.create(
                style=style, po_number=f"PO-{style.style_no.split('-')[0]}-{4410 + i + number * 7}", lot=f"L{i + 1}",
                color=color, size=size, quantity=round(per_color * share), ship_date=style.order.ship_date,
                position=position)


def _seed_production(style, percents):
    for i, (stage, percent) in enumerate(zip(m.STAGES, percents)):
        if not percent:
            continue
        total = round(style.quantity * percent / 100)
        first, second = round(total * 0.35), round(total * 0.4)
        for k, qty in enumerate((first, second, total - first - second)):
            day = date(2026, 12, 8 + k * 2 + i % 2)
            line = f"Line-{1 + k % 3}" if stage == "Sewing" else ""
            entry = m.ProductionEntry.objects.create(style=style, date=day, stage=stage, line=line, quantity=qty)
            if stage == "Sewing":
                rows = pay_breakdown(style, day, qty, line)
                for row in rows:
                    row.entry = entry
                m.PayLine.objects.bulk_create(rows)


def _seed_documents(style, status):
    count = {"ns": 0, "ip": 2}.get(status, 5)
    # Newest is listed first, so create in reverse order.
    for i, (category, name, size) in reversed(list(enumerate(SAMPLE_DOCS[:count]))):
        m.StyleDocument.objects.create(
            style=style, category=category, name=name.format(no=style.style_no), size_label=size,
            uploaded_by=UPLOADERS[i % 3], uploaded_on=date(2026, 11 if i % 2 else 12, 3 + i * 4))


def _seed_accounting(orders, styles):
    heads = []
    for name, kind, subs in HEADS:
        head = m.AccountHead.objects.create(name=name, type=kind)
        m.SubHead.objects.bulk_create(m.SubHead(head=head, name=s) for s in subs)
        heads.append(head)
    export, incentive, btb, commercial, fabric, accessories = heads

    for order in orders:
        own = [s for s in styles if s.order_id == order.pk]
        value = sum(s.quantity * s.fob for s in own)
        tail, shipped = order.ref[-3:], order.state == "Shipped"

        def add(head, sub, style, day, amount, status, ref, doc=None, size=""):
            entry = m.AccountEntry.objects.create(
                order=order, head=head, sub_head=sub, style=style, date=day, reference=ref,
                amount=Decimal(amount).quantize(Decimal("1")), status=status)
            if doc:
                m.EntryDocument.objects.create(entry=entry, name=doc, size_label=size)

        after = lambda days: order.order_date + timedelta(days=days)
        add(btb, "LC opening charge", None, after(4), value * Decimal("0.006"), "Settled", f"BTB-{tail}",
            "LC application.pdf", "210 KB")
        if order.state == "New":
            continue
        add(export, "Advance payment", None, after(9), value * Decimal("0.3"), "Settled", f"RCV-{tail}A")
        if shipped:
            add(export, "Final payment", None, order.ship_date + timedelta(days=10), value * Decimal("0.7"), "Settled", f"RCV-{tail}B")
            add(incentive, "Export incentive", None, order.ship_date + timedelta(days=35), value * Decimal("0.04"), "Settled", f"INC-{tail}")
        else:
            add(export, "LC proceeds", None, order.ship_date, value * Decimal("0.7"), "Pending", f"RCV-{tail}B")
        for i, style in enumerate(own):
            worth = style.quantity * style.fob
            code = style.style_no[-4:]
            add(fabric, "Body fabric", style, after(12 + i), worth * Decimal("0.34"), "Settled", f"FAB-{code}",
                f"Fabric invoice {style.style_no}.pdf", "380 KB")
            add(accessories, "Labels and tags", style, after(20 + i), worth * Decimal("0.03"),
                "Settled" if shipped or i % 2 == 0 else "Pending", f"ACC-{code}")
            add(accessories, "Carton", style, after(24 + i), worth * Decimal("0.02"),
                "Settled" if shipped else "Pending", f"CTN-{code}")
        add(commercial, "CNF cost", None, order.ship_date - timedelta(days=2), value * Decimal("0.012"),
            "Settled" if shipped else "Pending", f"CNF-{tail}", "CNF bill.pdf" if shipped else None, "150 KB")
        add(commercial, "Bank charge", None, after(30), value * Decimal("0.004"), "Settled", f"BNK-{tail}")
        add(btb, "Interest", None, after(45), value * Decimal("0.011"), "Settled" if shipped else "Pending",
            f"BTB-{tail}I")
