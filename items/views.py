from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseForbidden
from .models import ItemReport, ClaimRequest
from .forms import ItemReportForm, ClaimRequestForm

def home(request):
    reports = ItemReport.objects.filter(status=ItemReport.OPEN)[:6]
    return render(request, "items/home.html", {"reports": reports, "lost_count": ItemReport.objects.filter(item_type="LOST", status="OPEN").count(), "found_count": ItemReport.objects.filter(item_type="FOUND", status="OPEN").count()})

def item_list(request):
    qs = ItemReport.objects.select_related("reported_by").all()
    q = request.GET.get("q", "").strip()
    kind = request.GET.get("type", "")
    category = request.GET.get("category", "").strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(location__icontains=q))
    if kind in ("LOST", "FOUND"):
        qs = qs.filter(item_type=kind)
    if category:
        qs = qs.filter(category__icontains=category)
    return render(request, "items/item_list.html", {"reports": qs, "q": q, "kind": kind, "category": category})

def item_detail(request, pk):
    report = get_object_or_404(ItemReport.objects.select_related("reported_by"), pk=pk)
    return render(request, "items/item_detail.html", {"report": report, "claim_form": ClaimRequestForm()})

@login_required
def item_create(request):
    form = ItemReportForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.reported_by = request.user
        report.save()
        messages.success(request, "Your report has been published.")
        return redirect("item_detail", pk=report.pk)
    return render(request, "items/item_form.html", {"form": form, "heading": "Report an item"})

@login_required
def item_edit(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    if report.reported_by != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You can only edit your own reports.")
    form = ItemReportForm(request.POST or None, request.FILES or None, instance=report)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Report updated.")
        return redirect("item_detail", pk=pk)
    return render(request, "items/item_form.html", {"form": form, "heading": "Edit report"})

@login_required
def item_delete(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    if report.reported_by != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You can only delete your own reports.")
    if request.method == "POST":
        report.delete()
        messages.success(request, "Report deleted.")
        return redirect("item_list")
    return render(request, "items/confirm_delete.html", {"report": report})

@login_required
def claim_create(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    if report.reported_by == request.user:
        messages.error(request, "You cannot claim your own report.")
        return redirect("item_detail", pk=pk)
    form = ClaimRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        claim = form.save(commit=False)
        claim.item = report
        claim.claimant = request.user
        try:
            claim.save()
            messages.success(request, "Claim request sent to the reporter.")
        except Exception:
            messages.error(request, "You have already submitted a claim for this item.")
        return redirect("item_detail", pk=pk)
    return render(request, "items/claim_form.html", {"form": form, "report": report})

@login_required
def my_claims(request):
    claims = ClaimRequest.objects.filter(Q(claimant=request.user) | Q(item__reported_by=request.user)).select_related("item", "claimant")
    return render(request, "items/my_claims.html", {"claims": claims})

@login_required
def claim_decision(request, pk, decision):
    claim = get_object_or_404(ClaimRequest.objects.select_related("item"), pk=pk)
    if claim.item.reported_by != request.user and not request.user.is_staff:
        return HttpResponseForbidden("Only the item reporter or an administrator can review this claim.")
    if claim.status != ClaimRequest.PENDING:
        messages.error(request, "This claim has already been reviewed.")
        return redirect("my_claims")
    if request.method == "POST" and decision in ("approve", "reject"):
        claim.status = ClaimRequest.APPROVED if decision == "approve" else ClaimRequest.REJECTED
        claim.save()
        if decision == "approve":
            claim.item.status = ItemReport.CLAIMED
            claim.item.save()
        messages.success(request, "Claim decision saved.")
    return redirect("my_claims")
