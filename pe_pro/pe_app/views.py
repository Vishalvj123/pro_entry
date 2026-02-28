from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils.timezone import now, localtime
from django.db.models import Count, Q, Max
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

import json
import base64
from collections import defaultdict
from django.core.files.base import ContentFile

from .forms import RegisterForm, LoginForm
from .models import (
    AppUser,
    Company,
    Category,
    GoodsBatch,
    GoodsEntry,
    GoodsLog
)

# ======================================================
# BASE / AUTH
# ======================================================

def base(request):
    return render(request, "base.html")


def register(request):
    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.set_password(form.cleaned_data["password"])
        user.save()
        messages.success(request, "User Created Successfully")
        return redirect("dashboard")

    return render(request, "register.html", {"form": form})


def login_view(request):
    """
    JWT Login Page Renderer
    Actual authentication handled by /api/login/
    """
    return render(request, "login.html")


def logout_view(request):
    return redirect("login")


# ======================================================
# DASHBOARD
# ======================================================


def dashboard(request):
    return render(request, "dashboard.html")


# ======================================================
# COMPANY LOCATION APIs
# ======================================================

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def company_location(request):

    company_id = request.GET.get("company_id")
    company_name = request.GET.get("company")

    try:
        if company_id:
            company = Company.objects.get(id=company_id)

        elif company_name:
            company = Company.objects.get(name__iexact=company_name.strip())

        else:
            return JsonResponse({"location": ""})

        return JsonResponse({
            "exists": True,
            "location": company.address or ""
        })

    except Company.DoesNotExist:
        return JsonResponse({
            "exists": False,
            "location": ""
        })
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def company_location_save(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=400)

    data = json.loads(request.body)

    Company.objects.update_or_create(
        name=data.get("company"),
        defaults={
            "address": data.get("location"),
            "latitude": data.get("lat"),
            "longitude": data.get("lon"),
        }
    )

    return JsonResponse({"success": True})



@api_view(["GET"])
@permission_classes([IsAuthenticated])
def company_autocomplete(request):

    query = request.GET.get("q", "").strip()

    if not query:
        return Response([])

    companies = Company.objects.filter(
        name__icontains=query
    ).order_by("name")[:10]

    data = [
        {
            "id": c.id,
            "name": c.name
        }
        for c in companies
    ]

    return Response(data)
# ======================================================
# GOODS ADD (NO QUANTITY)
# ======================================================

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
import json

def goods_add(request):

    # 🔥 AUTO CREATE DEFAULT CATEGORIES
    default_categories = [
        "Choli",
        "Chudidar",
        "Shirt",
        "Pant",
        "Jeans",
        "T-Shirt",
    ]

    for name in default_categories:
        Category.objects.get_or_create(name=name)

    # ==============================
    # POST (FINAL SUBMIT)
    # ==============================
    if request.method == "POST":

        company_id = request.POST.get("company")
        category_id = request.POST.get("category")
        new_category_name = request.POST.get("new_category")  # for +Add New
        items_json = request.POST.get("items_json")

        if not company_id or not items_json:
            return HttpResponse("Invalid data")

        # 🔥 HANDLE NEW CATEGORY
        if new_category_name:
            category, created = Category.objects.get_or_create(
                name=new_category_name.strip()
            )
        else:
            category = get_object_or_404(Category, id=category_id)

        try:
            items = json.loads(items_json)
        except:
            return HttpResponse("Invalid items format")

        company = get_object_or_404(Company, id=company_id)

        # CREATE BATCH
        batch = GoodsBatch.objects.create(
            company=company,
            category=category,
            created_by=request.user
        )

        for idx, item in enumerate(items):

            image = request.FILES.get(f"image_{idx}")
            item_name = item.get("item_name")

            if not image:
                continue

            entry = GoodsEntry.objects.create(
                batch=batch,
                category=category,
                item_name=item_name,
                image=image,
                created_by=request.user
            )

            GoodsLog.objects.create(
                goods=entry,
                action="CREATED",
                user=request.user,
                note=f"Batch {batch.batch_id}"
            )

        return redirect("goods_kanban")

    # ==============================
    # GET
    # ==============================
    companies = Company.objects.all()
    categories = Category.objects.all()

    return render(request, "goods_add.html", {
        "companies": companies,
        "categories": categories
    })


from django.views.decorators.csrf import csrf_exempt

@api_view(["POST"])
@permission_classes([IsAuthenticated])
@csrf_exempt
def create_category_api(request):
    if request.method == "POST":
        data = json.loads(request.body)
        name = data.get("name")

        if not name:
            return JsonResponse({"error": "Name required"}, status=400)

        category, created = Category.objects.get_or_create(
            name=name.strip()
        )

        return JsonResponse({
            "id": category.id,
            "name": category.name
        })
# ======================================================
# KANBAN VIEW
# Flow: Pending → Category → Brand → Batch
# ======================================================


from django.db.models import Count, Q
from django.contrib.auth.decorators import login_required


def goods_kanban(request):

    batches = (
        GoodsBatch.objects
        .select_related("company")
        .prefetch_related("items__category")
        .annotate(
            total=Count("items"),
            received=Count(
                "items",
                filter=Q(items__status="received")
            )
        )
        .order_by("-created_at")
    )

    pending = []
    completed = []

    for batch in batches:

        if batch.total == 0:
            continue

        categories = []
        for item in batch.items.all():
            if item.category and item.category.name not in categories:
                categories.append(item.category.name)

        batch_data = {
            "batch_id": batch.batch_id,
            "company": batch.company,
            "created_at": batch.created_at,
            "total": batch.total,
            "received": batch.received,
            "categories": categories,
        }

        if batch.received == batch.total:
            completed.append(batch_data)
        else:
            pending.append(batch_data)

    return render(request, "goods_kanban.html", {
        "pending": pending,
        "completed": completed
    })

# ======================================================
# BATCH ITEMS PAGE
# ======================================================

from collections import defaultdict
from django.contrib.auth.decorators import login_required


def batch_items(request, batch_id):

    batch = GoodsBatch.objects.get(batch_id=batch_id)

    items = batch.items.select_related("category")

    grouped_items = defaultdict(list)

    for item in items:
        category_name = item.category.name if item.category else "Uncategorized"
        grouped_items[category_name].append(item)

    total_count = items.count()
    checked_count = items.filter(is_temp_checked=True).count()

    # 🔥 Calculate completion dynamically
    completed_mode = (
        total_count > 0 and
        items.filter(status="received").count() == total_count
    )

    return render(request, "company_items.html", {
        "company": batch.company.name,
        "batch_id": batch.batch_id,
        "grouped_items": dict(grouped_items),
        "checked_count": checked_count,
        "total_count": total_count,
        "completed_mode": completed_mode
    })
# ======================================================
# MARK ITEM RECEIVED
# ======================================================
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_received(request, id):

    item = get_object_or_404(GoodsEntry, id=id)

    item.status = "received"
    item.checked_at = now()
    item.checked_by = request.user
    item.save()

    GoodsLog.objects.create(
        goods=item,
        action="CHECKED",
        user=request.user,
        note="Marked as received"
    )

    return redirect("goods_kanban")


# ======================================================
# LOG LIST
# ======================================================

@login_required
def log_list(request):

    items = (
        GoodsEntry.objects
        .select_related("batch__company", "created_by", "checked_by")
        .prefetch_related("logs")
        .order_by("-created_at")
    )

    return render(request, "log_list.html", {
        "items": items
    })


# ======================================================
# DASHBOARD STATS API
# ======================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def goods_recent(request):

    today_batches = GoodsBatch.objects.filter(
        created_at__date=localtime().date()
    ).count()

    annotated_batches = GoodsBatch.objects.annotate(
        total=Count("items"),
        received=Count("items", filter=Q(items__status="received"))
    )

    pending = annotated_batches.filter(received__lt=Count("items")).count()
    completed = annotated_batches.filter(received=Count("items")).count()

    return JsonResponse({
        "today": today_batches,
        "pending": pending,
        "completed": completed,
    })


@login_required
def completed_records(request):
    return render(request, "completed_records.html")



from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .models import Company

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_company_api(request):
    try:
        data = json.loads(request.body)
        name = data.get("name")

        if not name:
            return JsonResponse({"error": "Name required"}, status=400)

        # Prevent duplicate
        company, created = Company.objects.get_or_create(
            name=name,
            defaults={
                "address": "",
                "city": "",
                "state": "",
                "pincode": ""
            }
        )

        return JsonResponse({
            "success": True,
            "id": company.id,
            "name": company.name
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
    



from django.db.models.functions import TruncDate
from collections import defaultdict
from .models import GoodsEntry

def gallery_view(request):

    items = (
        GoodsEntry.objects
        .filter(image__isnull=False)
        .select_related("batch", "batch__company", "category")
        .annotate(date=TruncDate("created_at"))
        .order_by("-created_at")
    )

    grouped = defaultdict(list)
    categories = set()

    for item in items:
        grouped[item.date].append(item)

        if item.category:
            categories.add(item.category.name)

    context = {
        "grouped_items": dict(grouped),
        "categories": sorted(categories)   # 🔥 unique category list
    }

    return render(request, "gallery.html", context)