from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q, Value
from django.db.models.functions import Concat
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from accounts.models import Profile
from .forms import ItemReportForm
from .models import ClaimRequest, ItemReport

User = get_user_model()


def is_admin(user):
    return user.is_staff or user.is_superuser


def admin_required(view):
    @wraps(view)
    def check_admin(request, *args, **kwargs):
        if not is_admin(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return login_required(check_admin)


def _style_form(form):
    for field in form.fields.values():
        widget = field.widget
        existing = widget.attrs.get("class", "")
        css_class = "form-select" if widget.__class__.__name__ == "Select" else "form-control"
        widget.attrs["class"] = f"{existing} {css_class}".strip()
    return form


@admin_required
def admin_dashboard(request):
    reports = ItemReport.objects.select_related("reported_by")
    claims = ClaimRequest.objects.select_related("item", "claimant")
    context = {
        **_dashboard_stats(),
        "recent_reports": reports.order_by("-created_at")[:6],
        "recent_claims": claims.order_by("-created_at")[:6],
    }
    return render(request, "admin/dashboard.html", context)


def _dashboard_stats():
    reports = ItemReport.objects
    claims = ClaimRequest.objects
    return {
        "total_users": User.objects.count(),
        "total_lost": reports.filter(item_type=ItemReport.LOST).count(),
        "total_found": reports.filter(item_type=ItemReport.FOUND).count(),
        "total_claims": claims.count(),
        "pending_claims": claims.filter(status=ClaimRequest.PENDING).count(),
        "returned_items": reports.filter(status=ItemReport.RETURNED).count(),
    }


@admin_required
def admin_dashboard_stats(request):
    return JsonResponse(_dashboard_stats())


@admin_required
def admin_reports(request):
    reports = ItemReport.objects.select_related("reported_by")
    query = request.GET.get("q", "").strip()
    item_type = request.GET.get("type", "").strip()
    category = request.GET.get("category", "").strip()
    status = request.GET.get("status", "").strip()
    if query:
        reports = reports.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(category__icontains=query)
            | Q(location__icontains=query)
            | Q(reported_by__username__icontains=query)
        )
    if item_type in dict(ItemReport.TYPE_CHOICES):
        reports = reports.filter(item_type=item_type)
    if category:
        reports = reports.filter(category=category)
    if status in dict(ItemReport.STATUS_CHOICES):
        reports = reports.filter(status=status)
    context = {
        "reports": reports,
        "q": query,
        "kind": item_type,
        "selected_category": category,
        "selected_status": status,
        "categories": ItemReport.objects.order_by("category")
        .values_list("category", flat=True)
        .distinct(),
        "type_choices": ItemReport.TYPE_CHOICES,
        "status_choices": ItemReport.STATUS_CHOICES,
    }
    return render(request, "admin/reports.html", context)


@admin_required
def admin_report_detail(request, pk):
    report = get_object_or_404(
        ItemReport.objects.select_related("reported_by").prefetch_related("claims__claimant"),
        pk=pk,
    )
    return render(request, "admin/report_detail.html", {"report": report})


@admin_required
def admin_report_edit(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    form = ItemReportForm(request.POST or None, request.FILES or None, instance=report)
    _style_form(form)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Report details updated.")
            return redirect("admin_report_detail", pk=report.pk)
        messages.error(request, "Please correct the errors below.")
    return render(
        request,
        "admin/report_form.html",
        {"form": form, "report": report},
    )


@admin_required
@require_POST
def admin_report_status(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    status = request.POST.get("status", "")
    if status not in dict(ItemReport.STATUS_CHOICES):
        messages.error(request, "Choose a valid report status.")
    else:
        report.status = status
        report.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Report status changed to {report.get_status_display()}.")
    return redirect("admin_reports")


@admin_required
@require_http_methods(["GET", "POST"])
def admin_report_delete(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    if request.method == "POST":
        report.delete()
        messages.success(request, "Report and its related claims were deleted.")
        return redirect("admin_reports")
    return render(request, "admin/report_confirm_delete.html", {"report": report})


@admin_required
def admin_claims(request):
    claims = ClaimRequest.objects.select_related("item", "claimant")
    status = request.GET.get("status", "").strip()
    if status in dict(ClaimRequest.CLAIM_CHOICES):
        claims = claims.filter(status=status)
    return render(
        request,
        "admin/claims.html",
        {"claims": claims, "selected_status": status, "status_choices": ClaimRequest.CLAIM_CHOICES},
    )


@admin_required
def admin_claim_detail(request, pk):
    claim = get_object_or_404(
        ClaimRequest.objects.select_related("item", "item__reported_by", "claimant"),
        pk=pk,
    )
    return render(request, "admin/claim_detail.html", {"claim": claim})


@admin_required
@require_http_methods(["GET", "POST"])
def admin_claim_decision(request, pk, decision):
    if decision not in ("approve", "reject"):
        raise Http404
    claim = get_object_or_404(
        ClaimRequest.objects.select_related("item", "claimant"), pk=pk
    )
    if claim.status != ClaimRequest.PENDING:
        messages.error(request, "This claim has already been reviewed.")
        return redirect("admin_claim_detail", pk=claim.pk)
    if request.method == "POST":
        with transaction.atomic():
            claim = ClaimRequest.objects.select_for_update().select_related("item").get(pk=pk)
            if claim.status != ClaimRequest.PENDING:
                messages.error(request, "This claim has already been reviewed.")
                return redirect("admin_claim_detail", pk=claim.pk)
            claim.status = (
                ClaimRequest.APPROVED if decision == "approve" else ClaimRequest.REJECTED
            )
            claim.save(update_fields=["status"])
            if decision == "approve":
                claim.item.status = ItemReport.CLAIMED
                claim.item.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Claim {claim.get_status_display().lower()}.")
        return redirect("admin_claim_detail", pk=claim.pk)
    return render(
        request,
        "admin/claim_confirm.html",
        {"claim": claim, "decision": decision},
    )


def _with_profile_phone(users):
    profiles = {
        profile.user_id: profile
        for profile in Profile.objects.filter(user__in=users).only("user_id", "phone")
    }
    for user in users:
        user.admin_phone = profiles[user.pk].phone if user.pk in profiles else ""
    return users


@admin_required
def admin_users(request):
    users = User.objects.all()
    query = request.GET.get("q", "").strip()
    role = request.GET.get("role", "").strip()
    if query:
        users = users.annotate(
            full_name=Concat("first_name", Value(" "), "last_name")
        ).filter(
            Q(username__icontains=query)
            | Q(full_name__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
        )
    if role == "admin":
        users = users.filter(Q(is_staff=True) | Q(is_superuser=True))
    elif role == "user":
        users = users.filter(is_staff=False, is_superuser=False)
    users = users.order_by("username")
    return render(
        request,
        "admin/users.html",
        {"users": _with_profile_phone(users), "q": query, "selected_role": role},
    )


@admin_required
def admin_user_detail(request, pk):
    user = get_object_or_404(User, pk=pk)
    profile = Profile.objects.filter(user=user).first()
    return render(
        request,
        "admin/user_detail.html",
        {
            "account": user,
            "profile": profile,
            "report_count": ItemReport.objects.filter(reported_by=user).count(),
            "claim_count": ClaimRequest.objects.filter(claimant=user).count(),
        },
    )


@admin_required
@require_http_methods(["GET", "POST"])
def admin_user_delete(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.pk == request.user.pk:
        messages.error(request, "You cannot delete your own account.")
        return redirect("admin_users")
    if is_admin(user):
        messages.error(request, "Administrator accounts cannot be deleted here.")
        return redirect("admin_users")
    if request.method == "POST":
        username = user.username
        user.delete()
        messages.success(request, f'User account "{username}" deleted.')
        return redirect("admin_users")
    return render(request, "admin/user_confirm_delete.html", {"account": user})
