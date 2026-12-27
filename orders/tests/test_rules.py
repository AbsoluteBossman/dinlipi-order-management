"""Business rule tests. Run with:  python manage.py test"""
import json
import shutil
import tempfile
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings

from orders import models as m
from orders.seed import seed_demo

MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA, DEMO_MODE=True, ENFORCE_STAGE_LIMITS=False)
class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.create_user("merchandiser", password="demo1234")
        seed_demo()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.client.login(username="merchandiser", password="demo1234")

    def call(self, method, url, data=None, ok=True):
        response = getattr(self.client, method)(url, json.dumps(data or {}), content_type="application/json")
        self.assertEqual(response.status_code, 200 if ok else 400, response.content[:300])
        return response.json()

    def post(self, url, data=None, ok=True):
        return self.call("post", url, data, ok)

    def style(self, no):
        return m.Style.objects.get(style_no=no)

    def order(self, tail):
        return m.Order.objects.get(ref__endswith=tail)

    def order_data(self, **change):
        return {"buyer": "Nordwind Retail (DE)", "season": "SS-27", "merch": "Tanvir Ahmed", "date": "2026-12-01",
                "ship": "2027-03-01", "currency": "USD", "pay": "LC at sight", "state": "New", "remarks": "", **change}

    def new_style(self, order, no="NEW-1", qty=100):
        self.post(f"/api/orders/{order.pk}/styles/",
                  {"no": no, "name": "Test tee", "item": "T-Shirt", "qty": qty, "fob": "3.5", "colors": "Navy, Red"})
        return self.style(no)

    def add_op(self, style, **change):
        data = {"op": "Shoulder join", "m": "OL 4T", "count": 2, "smv": "0.5", "rate": "0.45",
                "wdate": "2026-12-20", "line": "Line-1", "workers": [{"id": "E-101", "n": 2}]}
        ok = change.pop("ok", True)
        return self.post(f"/api/styles/{style.pk}/operations/", {**data, **change}, ok)


class SessionTests(Base):
    def test_api_needs_login(self):
        self.assertEqual(Client().get("/api/state/").status_code, 401)
        self.assertEqual(Client().get("/files/style/1/").status_code, 401)

    def test_wrong_password_is_refused(self):
        r = Client().post("/api/login/", json.dumps({"username": "merchandiser", "password": "x"}),
                          content_type="application/json")
        self.assertEqual(r.status_code, 401)

    def test_csrf_is_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.login(username="merchandiser", password="demo1234")
        self.assertEqual(client.post("/api/orders/", "{}", content_type="application/json").status_code, 403)

    def test_state_has_sample_data(self):
        state = self.client.get("/api/state/").json()["state"]
        self.assertEqual((len(state["orders"]), len(state["styles"]), len(state["emps"])), (6, 14, 14))
        self.assertTrue(state["nextRef"].endswith("-007"))


class OrderTests(Base):
    def test_reference_is_generated_and_new_order_listed_first(self):
        out = self.post("/api/orders/", self.order_data(ref="HACK-1"))
        self.assertRegex(out["state"]["orders"][0]["ref"], r"^RF-ORD-\d{4}-007$")
        out = self.post("/api/orders/", self.order_data())
        self.assertTrue(out["state"]["orders"][0]["ref"].endswith("-008"))

    def test_edit_keeps_reference(self):
        order = self.order("001")
        self.post(f"/api/orders/{order.pk}/", self.order_data(season="AW-99", ref="X", state="Running"))
        order.refresh_from_db()
        self.assertEqual((order.season, order.ref), ("AW-99", "RF-ORD-2612-001"))

    def test_required_fields_and_dates(self):
        self.post("/api/orders/", self.order_data(buyer=""), ok=False)
        self.post("/api/orders/", self.order_data(ship="2026-11-01"), ok=False)

    def test_buyer_is_not_duplicated_by_capitals(self):
        self.post("/api/orders/", self.order_data(buyer="nordwind retail (de)"))
        self.assertEqual(m.Buyer.objects.count(), 4)

    def test_currency_locked_once_accounting_exists(self):
        order = self.order("001")
        self.post(f"/api/orders/{order.pk}/", self.order_data(currency="BDT"), ok=False)


class StyleTests(Base):
    def test_adding_style_moves_new_order_to_running(self):
        order = self.order("004")
        self.assertEqual(order.state, "New")
        style = self.new_style(order)
        order.refresh_from_db()
        self.assertEqual(order.state, "Running")
        self.assertEqual({style.ob_status, style.po_status, style.prod_status, style.docs_status}, {"ns"})

    def test_style_number_unique_and_quantity_positive(self):
        order = self.order("001")
        base = {"name": "x", "item": "T-Shirt", "qty": 5}
        self.post(f"/api/orders/{order.pk}/styles/", {**base, "no": "nw-ts-2701"}, ok=False)
        self.post(f"/api/orders/{order.pk}/styles/", {**base, "no": "Q-0", "qty": 0}, ok=False)

    def test_manual_status(self):
        style = self.style("NW-TK-2703")
        self.post(f"/api/styles/{style.pk}/status/po/", {"status": "cp"})
        self.post(f"/api/styles/{style.pk}/status/po/", {"status": "zz"}, ok=False)
        style.refresh_from_db()
        self.assertEqual(style.po_status, "cp")


class BulletinTests(Base):
    def setUp(self):
        super().setUp()
        self.s = self.new_style(self.order("004"))

    def test_add_operation_starts_module(self):
        self.add_op(self.s)
        self.s.refresh_from_db()
        self.assertEqual(self.s.ob_status, "ip")

    def test_operation_rules(self):
        self.add_op(self.s, workers=[], ok=False)
        self.add_op(self.s, workers=[{"id": "E-101", "n": 3}], ok=False)
        self.add_op(self.s, op="  ", ok=False)
        self.add_op(self.s, smv="-1", ok=False)
        self.add_op(self.s, workers=[{"id": "E-101", "n": 0.5}], ok=False)
        self.assertFalse(self.s.operations.exists())

    def test_new_employee_gets_next_code(self):
        self.add_op(self.s, workers=[], newemp="Mitu", newn=2)
        self.assertEqual(m.Employee.objects.get(name="Mitu").code, "E-115")

    def test_new_employee_not_saved_when_count_too_high(self):
        self.add_op(self.s, newemp="Mitu", newn=1, ok=False)
        self.assertFalse(m.Employee.objects.filter(name="Mitu").exists())

    def test_count_cannot_drop_below_assigned(self):
        self.add_op(self.s)
        op = self.s.operations.get()
        self.call("patch", f"/api/operations/{op.pk}/", {"field": "count", "value": "1"}, ok=False)
        self.call("patch", f"/api/operations/{op.pk}/", {"field": "count", "value": "3"})
        self.call("patch", f"/api/operations/{op.pk}/", {"field": "op", "value": ""}, ok=False)
        self.call("patch", f"/api/operations/{op.pk}/", {"field": "rate", "value": "-2"}, ok=False)

    def test_removing_last_operation_resets_status(self):
        self.add_op(self.s)
        self.call("delete", f"/api/operations/{self.s.operations.get().pk}/")
        self.s.refresh_from_db()
        self.assertEqual(self.s.ob_status, "ns")

    def test_copy_previous_day(self):
        self.add_op(self.s)
        self.post(f"/api/styles/{self.s.pk}/copy-previous/", {"date": "2026-12-20"}, ok=False)
        self.post(f"/api/styles/{self.s.pk}/copy-previous/", {"date": "2026-12-22"})
        self.assertEqual(m.Assignment.objects.filter(operation__style=self.s, work_date="2026-12-22").count(), 1)

    def test_seeded_assignment_saves_without_error(self):
        """The prototype's 0.5 sample counts could not be saved; sample counts are whole now."""
        op = self.style("NW-TS-2701").operations.get(name="Neck rib attach")
        worker = op.assignments.filter(work_date="2026-12-13", line="Line-1").get()
        self.post(f"/api/operations/{op.pk}/assign/",
                  {"date": "2026-12-13", "line": "Line-1", "workers": [{"id": worker.employee.code, "n": worker.count}]})


class PurchaseOrderTests(Base):
    def setUp(self):
        super().setUp()
        self.s = self.new_style(self.order("004"))
        self.url = f"/api/styles/{self.s.pk}/po/"
        self.post(self.url, {"po": "PO-1", "ship": "2027-03-01"})

    def test_add_po(self):
        self.s.refresh_from_db()
        line = self.s.po_lines.get()
        self.assertEqual((self.s.po_status, line.lot, line.color, line.quantity), ("ip", "Lot-1", "Navy", 0))
        self.post(self.url, {"po": "po-1", "ship": "2027-03-01"}, ok=False)

    def test_lot_numbers_never_repeat(self):
        self.post(self.url + "lot/", {"po": "PO-1"})
        self.post(self.url + "lot/", {"po": "PO-1"})
        self.call("delete", f"/api/po-lines/{self.s.po_lines.get(lot='Lot-2').pk}/")
        self.post(self.url + "lot/", {"po": "PO-1"})
        lots = [x.lot for x in self.s.po_lines.all()]
        self.assertEqual(len(lots), len(set(lots)))

    def test_edit_and_line_rules(self):
        self.post(self.url + "edit/", {"old": "PO-1", "po": "PO-9", "ship": "2027-04-01"})
        line = self.s.po_lines.get()
        self.assertEqual((line.po_number, line.ship_date), ("PO-9", date(2027, 4, 1)))
        self.call("patch", f"/api/po-lines/{line.pk}/", {"field": "qty", "value": "-5"}, ok=False)
        self.call("patch", f"/api/po-lines/{line.pk}/", {"field": "qty", "value": "40"})

    def test_removing_every_line_resets_status(self):
        self.call("delete", f"/api/po-lines/{self.s.po_lines.get().pk}/")
        self.s.refresh_from_db()
        self.assertEqual(self.s.po_status, "ns")

    def test_remove_po(self):
        self.call("delete", self.url, {"po": "PO-1"})
        self.assertFalse(self.s.po_lines.exists())


class ProductionTests(Base):
    def setUp(self):
        super().setUp()
        self.s = self.new_style(self.order("004"))
        self.url = f"/api/styles/{self.s.pk}/production/"

    def produce(self, stage, qty, line="", day="2026-12-20", ok=True):
        return self.post(self.url, {"date": day, "stage": stage, "line": line, "qty": qty}, ok)

    def test_sewing_needs_line_operations_and_full_staff(self):
        self.produce("Sewing", 10, "", ok=False)
        self.produce("Sewing", 10, "Line-1", ok=False)
        self.add_op(self.s, workers=[{"id": "E-101", "n": 1}])
        out = self.produce("Sewing", 10, "Line-1", ok=False)
        self.assertIn("Shoulder join", out["error"])

    def test_pay_is_pieces_times_rate_times_count_and_frozen(self):
        self.add_op(self.s)
        self.produce("Sewing", 100, "Line-1")
        pay = m.PayLine.objects.get(entry__style=self.s)
        self.assertEqual((pay.pieces, pay.amount), (Decimal("200"), Decimal("90.00")))
        op = self.s.operations.get()
        self.call("patch", f"/api/operations/{op.pk}/", {"field": "rate", "value": "9"})
        pay.refresh_from_db()
        self.assertEqual(pay.amount, Decimal("90.00"))

    def test_status_follows_packing(self):
        def status():
            self.s.refresh_from_db()
            return self.s.prod_status
        self.produce("Cutting", 100, "—")
        self.assertEqual(status(), "ip")
        self.produce("Packing", 100, day="2026-12-21")
        self.assertEqual(status(), "cp")
        self.call("delete", self.url, {"date": "2026-12-21", "stage": "Packing"})
        self.assertEqual(status(), "ip")
        self.call("delete", self.url, {"date": "2026-12-20", "stage": "Cutting"})
        self.assertEqual(status(), "ns")

    def test_quantity_positive(self):
        self.produce("Cutting", 0, ok=False)

    @override_settings(ENFORCE_STAGE_LIMITS=True)
    def test_optional_stage_limits(self):
        self.produce("Cutting", 101, ok=False)
        self.produce("Cutting", 50)
        self.produce("Finishing", 1, ok=False)


class DocumentTests(Base):
    def setUp(self):
        super().setUp()
        self.s = self.new_style(self.order("004"))

    def upload(self, name, content=b"data", category="Tech pack"):
        return self.client.post(f"/api/styles/{self.s.pk}/documents/",
                                {"category": category, "files": SimpleUploadedFile(name, content)})

    def test_upload_download_delete(self):
        self.assertEqual(self.upload("pack.pdf").status_code, 200)
        doc = self.s.documents.get()
        self.s.refresh_from_db()
        self.assertEqual((self.s.docs_status, doc.uploaded_by), ("ip", "Merchandiser"))
        r = self.client.get(f"/files/style/{doc.pk}/")
        self.assertEqual((r.status_code, r["Content-Type"]), (200, "application/pdf"))
        self.assertEqual(b"".join(r.streaming_content), b"data")
        self.call("delete", f"/api/documents/{doc.pk}/")
        self.s.refresh_from_db()
        self.assertEqual(self.s.docs_status, "ns")

    def test_web_pages_are_downloaded_not_opened(self):
        self.upload("x.html", b"<script>alert(1)</script>")
        r = self.client.get(f"/files/style/{self.s.documents.get().pk}/")
        self.assertTrue(r["Content-Disposition"].startswith("attachment"))

    @override_settings(MAX_UPLOAD_MB=0)
    def test_size_limit(self):
        self.assertEqual(self.upload("big.pdf").status_code, 400)


class AccountingTests(Base):
    def entry_data(self, **change):
        head = m.AccountHead.objects.get(name="Commercial")
        return {"head": f"h{head.pk}", "sub": "cnf COST", "style": "", "date": "2026-12-20", "ref": "V-1",
                "amt": "150.50", "status": "Pending", "remarks": "", **change}

    def test_create_edit_delete_entry_with_files(self):
        order = self.order("001")
        r = self.client.post(f"/api/orders/{order.pk}/entries/",
                             {**self.entry_data(), "docs": SimpleUploadedFile("bill.pdf", b"1")})
        self.assertEqual(r.status_code, 200, r.content)
        entry = m.AccountEntry.objects.last()
        self.assertEqual((entry.sub_head, entry.amount), ("CNF cost", Decimal("150.50")))
        doc = entry.documents.get()
        r = self.client.post(f"/api/entries/{entry.pk}/", {**self.entry_data(status="Settled"), "rmdoc": str(doc.pk)})
        self.assertEqual(r.status_code, 200, r.content)
        entry.refresh_from_db()
        self.assertEqual((entry.status, entry.documents.count()), ("Settled", 0))
        self.call("delete", f"/api/entries/{entry.pk}/")
        self.assertFalse(m.AccountEntry.objects.filter(pk=entry.pk).exists())

    def test_entry_rules(self):
        order = self.order("001")
        url = f"/api/orders/{order.pk}/entries/"
        other = self.style("BP-HD-2711")
        for bad in ({"amt": "-1"}, {"sub": ""}, {"style": f"s{other.pk}"}, {"head": "h999"}):
            self.assertEqual(self.client.post(url, self.entry_data(**bad)).status_code, 400, bad)

    def test_head_names_unique(self):
        self.post("/api/heads/", {"name": "Freight", "type": "Expenditure", "subs": "Sea, Air, sea"})
        self.assertEqual(m.AccountHead.objects.get(name="Freight").subheads.count(), 2)
        self.post("/api/heads/", {"name": "freight", "type": "Earning"}, ok=False)


class ResetTests(Base):
    def test_reset_restores_sample_data(self):
        self.post("/api/orders/", self.order_data())
        self.post("/api/reset/")
        self.assertEqual(m.Order.objects.count(), 6)

    @override_settings(DEMO_MODE=False)
    def test_reset_can_be_switched_off(self):
        self.post("/api/reset/", ok=False)
