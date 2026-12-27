"""JSON API used by the screens. Each change returns the fresh data."""
import json
from functools import wraps
from pathlib import Path

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import models as m
from . import services
from .seed import seed_demo
from .serializers import build_state

INLINE_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def api(*methods):
    """Logged-in JSON endpoint: validation problems come back as readable messages."""
    def decorate(view):
        @require_http_methods(list(methods))
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return error("Please sign in again.", 401)
            try:
                message = view(request, *args, **kwargs)
            except ValidationError as exc:
                return error(exc.messages[0])
            except Http404:
                return error("This record no longer exists. Refresh the page.", 404)
            except IntegrityError:
                return error("That would create a duplicate record.")
            extra = message if isinstance(message, dict) else {"message": message}
            return JsonResponse({"state": build_state(), **extra})
        return wrapper
    return decorate


def body(request):
    """Request data as a dict, whether sent as JSON or as a form with files."""
    if request.content_type == "application/json":
        try:
            data = json.loads(request.body or b"{}")
        except (ValueError, UnicodeDecodeError):
            raise ValidationError("The request could not be read.")
        if not isinstance(data, dict):
            raise ValidationError("The request could not be read.")
        return data
    return request.POST.dict()


def who(user):
    name = user.get_full_name() or user.get_username()
    return name[:1].upper() + name[1:]


def get_style(style_id):
    return get_object_or_404(m.Style, pk=style_id)


# ---------------------------------------------------------------- page and session
@ensure_csrf_cookie
@require_GET
def index(request):
    return render(request, "index.html", {"demo": settings.DEMO_MODE})


@require_GET
def me(request):
    if not request.user.is_authenticated:
        return JsonResponse({"user": None})
    return JsonResponse({"user": who(request.user), "state": build_state()})


@csrf_protect
@require_POST
def sign_in(request):
    try:
        data = body(request)
    except ValidationError as exc:
        return error(exc.messages[0])
    user = authenticate(request, username=str(data.get("username", "")).strip(),
                        password=str(data.get("password", "")))
    if user is None:
        return error("Wrong user name or password.", 401)
    login(request, user)
    return JsonResponse({"user": who(user), "state": build_state()})


@require_POST
def sign_out(request):
    logout(request)
    return JsonResponse({"ok": True})


@api("GET")
def state(request):
    return None


@api("POST")
def reset_demo(request):
    if not settings.DEMO_MODE:
        raise ValidationError("Reset is switched off.")
    seed_demo()
    return "Demo data reset"


# ---------------------------------------------------------------- orders and styles
@api("POST")
def order_create(request):
    order = services.save_order(body(request))
    return {"message": f"Order {order.ref} created", "id": f"o{order.pk}"}


@api("POST")
def order_update(request, order_id):
    services.save_order(body(request), get_object_or_404(m.Order, pk=order_id))
    return "Order saved"


@api("POST")
def style_create(request, order_id):
    order = get_object_or_404(m.Order, pk=order_id)
    style = services.add_style(order, body(request))
    return f"Style {style.style_no} added to {order.ref}"


@api("POST")
def module_status(request, style_id, module):
    services.set_module_status(get_style(style_id), module, body(request).get("status"))
    return None


# ---------------------------------------------------------------- operational bulletin
@api("POST")
def operation_create(request, style_id):
    operation = services.add_operation(get_style(style_id), body(request))
    n = operation.assignments.count()
    return f"Operation added with {n} employee{'' if n == 1 else 's'}"


@api("PATCH", "DELETE")
def operation_detail(request, operation_id):
    operation = get_object_or_404(m.Operation, pk=operation_id)
    if request.method == "DELETE":
        services.delete_operation(operation)
    else:
        data = body(request)
        services.update_operation(operation, data.get("field"), data.get("value"))
    return None


@api("POST")
def operation_assign(request, operation_id):
    operation = get_object_or_404(m.Operation, pk=operation_id)
    data = body(request)
    n = services.assign_workers(operation, data)
    return f"{n} employee{'' if n == 1 else 's'} assigned to {operation.name} on {data.get('line')}"


@api("POST")
def copy_previous(request, style_id):
    previous = services.copy_previous_day(get_style(style_id), body(request))
    return f"Copied employees of all lines from {previous:%d %b %Y}"


# ---------------------------------------------------------------- purchase orders
@api("POST", "DELETE")
def po(request, style_id):
    style, data = get_style(style_id), body(request)
    if request.method == "DELETE":
        services.remove_po(style, data.get("po"))
        return "PO removed"
    services.add_po(style, data)
    return f"PO {str(data.get('po', '')).strip()} added"


@api("POST")
def po_edit(request, style_id):
    data = body(request)
    services.edit_po(get_style(style_id), data.get("old"), data)
    return "PO saved"


@api("POST")
def po_add_lot(request, style_id):
    services.add_lot(get_style(style_id), body(request).get("po"))
    return None


@api("PATCH", "DELETE")
def po_line(request, line_id):
    line = get_object_or_404(m.POLine, pk=line_id)
    if request.method == "DELETE":
        services.delete_po_line(line)
    else:
        data = body(request)
        services.update_po_line(line, data.get("field"), data.get("value"))
    return None


# ---------------------------------------------------------------- production
@api("POST", "DELETE")
def production(request, style_id):
    style, data = get_style(style_id), body(request)
    if request.method == "DELETE":
        services.remove_production(style, data.get("date"), data.get("stage"))
        return "Entries removed"
    entry = services.add_production(style, data, who(request.user))
    unassigned = entry.pay_lines.filter(employee=None).exists()
    return ("Output recorded. Some operations have no worker on this date"
            if unassigned else "Output recorded")


# ---------------------------------------------------------------- documents
@api("POST")
def document_upload(request, style_id):
    n = services.upload_documents(get_style(style_id), request.POST.get("category"),
                                  request.FILES.getlist("files"), who(request.user))
    return f"{n} file(s) uploaded"


@api("DELETE")
def document_delete(request, doc_id):
    services.delete_document(get_object_or_404(m.StyleDocument, pk=doc_id))
    return "Document deleted"


def _send_file(request, doc):
    if not request.user.is_authenticated:
        return error("Please sign in again.", 401)
    if not doc.file or not doc.file.storage.exists(doc.file.name):
        raise Http404("No file")
    kind = INLINE_TYPES.get(Path(doc.name).suffix.lower())
    inline = kind is not None and request.GET.get("download") != "1"
    # Only PDF and images open in the browser; everything else is downloaded.
    response = FileResponse(doc.file.open("rb"), as_attachment=not inline, filename=doc.name,
                            content_type=kind or "application/octet-stream")
    response["X-Content-Type-Options"] = "nosniff"
    return response


@require_GET
def style_file(request, doc_id):
    return _send_file(request, get_object_or_404(m.StyleDocument, pk=doc_id))


@require_GET
def entry_file(request, doc_id):
    return _send_file(request, get_object_or_404(m.EntryDocument, pk=doc_id))


# ---------------------------------------------------------------- accounting
@api("POST")
def head_create(request):
    head = services.add_head(body(request))
    return f"{head.name} added under {head.type}"


@api("POST")
def entry_create(request, order_id):
    order = get_object_or_404(m.Order, pk=order_id)
    entry = services.save_entry(order, body(request), request.FILES.getlist("docs"))
    return f"Entry added under {entry.head.name}"


@api("POST", "DELETE")
def entry_detail(request, entry_id):
    entry = get_object_or_404(m.AccountEntry, pk=entry_id)
    if request.method == "DELETE":
        services.delete_entry(entry)
        return "Entry deleted"
    services.save_entry(entry.order, body(request), request.FILES.getlist("docs"),
                        request.POST.getlist("rmdoc"), entry)
    return "Entry saved"
