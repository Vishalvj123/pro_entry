from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from .models import GoodsBatch,Company, Category
from .serializers import LoginSerializer
from .models import GoodsEntry, GoodsLog, AppUser
from django.utils.timezone import now, localtime
from django.db.models import Count, Q, Max
import uuid
import base64
from django.core.files.base import ContentFile
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
import base64
import uuid
import json
from django.core.files.base import ContentFile
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required

# =========================
# JWT LOGIN
# =========================

@api_view(["POST"])
@permission_classes([AllowAny])
def api_login(request):

    serializer = LoginSerializer(data=request.data)

    if serializer.is_valid():
        user = serializer.validated_data["user"]

        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role

        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "username": user.username,
            "role": user.role,   # 🔥 important
        })

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# =========================
# CREATE USER (ADMIN ONLY)
# =========================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_user_api(request):

    if request.user.role != "admin":
        return Response(
            {"error": "Only admin can create users"},
            status=status.HTTP_403_FORBIDDEN
        )

    username = request.data.get("username")
    password = request.data.get("password")
    role = request.data.get("role", "staff")

    if not username or not password:
        return Response(
            {"error": "Username and password required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if AppUser.objects.filter(username=username).exists():
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = AppUser.objects.create_user(
        username=username,
        password=password,
        role=role
    )

    return Response({"success": True})


# =========================
# OFFLINE SYNC ENDPOINT
# =========================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def sync_goods(request):

    data = request.data.get("items", [])

    if not isinstance(data, list):
        return Response({"error": "Invalid format"}, status=400)

    created_objects = []

    # ✅ Create ONE batch per sync
    batch_id = uuid.uuid4()

    for item in data:
        try:
            company = item.get("company_name")
            name = item.get("item_name")
            count = int(item.get("count"))
            img_data = item.get("image")

            if not img_data:
                continue

            fmt, imgstr = img_data.split(";base64,")
            ext = fmt.split("/")[-1]

            file = ContentFile(
                base64.b64decode(imgstr),
                name=f"{uuid.uuid4()}.{ext}"
            )

            obj = GoodsEntry.objects.create(
                company_name=company,
                batch_id=batch_id,   # ✅ SAME BATCH
                item_name=name or None,
                count=count,
                status="pending",
                image=file,
                created_by=request.user
            )

            created_objects.append(obj.id)

        except Exception:
            continue

    return Response({
        "success": True,
        "created_ids": created_objects
    })


# =========================
# DASHBOARD STATS API
# =========================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def api_goods_recent(request):

    today = GoodsEntry.objects.filter(
        created_at__date=localtime().date()
    ).values("batch_id").distinct().count()

    pending = GoodsEntry.objects.filter(
        status="pending"
    ).values("batch_id").distinct().count()

    completed = GoodsEntry.objects.filter(
        status="received"
    ).values("batch_id").distinct().count()

    qs = (
        GoodsEntry.objects
        .values("batch__company__name", "batch_id")
        .annotate(
            last_time=Max("created_at"),
            pending_count=Count("id", filter=Q(status="pending"))
        )
        .order_by("-last_time")[:5]
    )

    entries = []

    for row in qs:

        status_value = "pending" if row["pending_count"] > 0 else "received"

        entries.append({
            "company": row["batch__company__name"],  # ✅ fixed
            "batch_id": row["batch_id"],
            "status": status_value,
            "date": localtime(row["last_time"]).strftime("%d-%m-%Y %I:%M %p"),
        })

    return Response({
        "stats": {
            "today": today,
            "pending": pending,
            "completed": completed,
        },
        "entries": entries
    })

# =========================
# JWT LOGOUT
# =========================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_logout(request):
    try:
        refresh_token = request.data.get("refresh")
        token = RefreshToken(refresh_token)
        token.blacklist()

        return Response({"success": True})

    except TokenError:
        return Response(
            {"error": "Invalid token"},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_item_check(request):

    item_id = request.data.get("item_id")

    if not item_id:
        return Response({"error": "Item ID missing"}, status=400)

    try:
        item = GoodsEntry.objects.get(id=item_id)
    except GoodsEntry.DoesNotExist:
        return Response({"error": "Item not found"}, status=404)

    # Toggle temporary check
    item.is_temp_checked = not item.is_temp_checked
    item.save()

    return Response({"success": True})



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_temp_check_item(request):

    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=400)

    try:
        data = request.data

        image_data = data.get("image")
        item_name = data.get("item_name")
        category_id = data.get("category_id")
        company_id = data.get("company_id")

        if not image_data:
            return JsonResponse({"error": "Image missing"}, status=400)

        if not category_id:
            return JsonResponse({"error": "Category missing"}, status=400)

        if not company_id:
            return JsonResponse({"error": "Company missing"}, status=400)

        # Decode base64 image
        format, imgstr = image_data.split(';base64,')
        ext = format.split('/')[-1]

        image_file = ContentFile(
            base64.b64decode(imgstr),
            name=f"{uuid.uuid4()}.{ext}"
        )

        company = get_object_or_404(Company, id=company_id)
        category = get_object_or_404(Category, id=category_id)

        # 🔥 SAFE BATCH FETCH
        batch = GoodsBatch.objects.filter(
            company=company,
            created_by=request.user,
            status="open"
        ).order_by("-created_at").first()

        # If no open batch → create new
        if not batch:
            batch = GoodsBatch.objects.create(
                company=company,
                created_by=request.user,
                status="open"
            )

        # Create item
        entry = GoodsEntry.objects.create(
            batch=batch,
            category=category,
            item_name=item_name,
            image=image_file,
            created_by=request.user
        )

        GoodsLog.objects.create(
            goods=entry,
            action="CREATED",
            user=request.user,
            note=f"Batch {batch.batch_id}"
        )

        return JsonResponse({"success": True})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_finalize_batch(request):

    data = request.data

    # ===============================
    # CASE 1: Finalize Existing Batch
    # ===============================
    batch_id = data.get("batch_id")

    if batch_id:
        try:
            batch = GoodsBatch.objects.get(batch_id=batch_id)
        except GoodsBatch.DoesNotExist:
            return Response({"error": "Batch not found"}, status=404)

        # Mark all items as received
        batch.items.update(status="received")

        return Response({"success": True})

    # ===============================
    # CASE 2: Create New Batch
    # ===============================
    company_id = data.get("company_id")
    items = data.get("items")

    if not company_id:
        return Response({"error": "Company ID missing"}, status=400)

    if not items:
        return Response({"error": "No items received"}, status=400)

    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return Response({"error": "Company not found"}, status=404)

    batch = GoodsBatch.objects.create(
        company=company,
        created_by=request.user,
        status="open"
    )

    for item in items:

        image_data = item.get("image")
        category_id = item.get("category_id")
        item_name = item.get("item_name")

        if not image_data:
            continue

        format, imgstr = image_data.split(';base64,')
        ext = format.split('/')[-1]

        image_file = ContentFile(
            base64.b64decode(imgstr),
            name=f"{uuid.uuid4()}.{ext}"
        )

        try:
            category = Category.objects.get(id=category_id)
        except Category.DoesNotExist:
            continue

        GoodsEntry.objects.create(
            batch=batch,
            category=category,
            item_name=item_name,
            image=image_file,
            created_by=request.user
        )

    return Response({"success": True})





@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def api_delete_batch(request, batch_id):

    if request.user.role != "admin":
        return Response({"error": "Only admin can delete"}, status=403)

    batch = get_object_or_404(GoodsBatch, batch_id=batch_id)

    batch.delete()

    return Response({"success": True})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_create_category(request):

    name = request.data.get("name")

    if not name:
        return Response({"error": "Name required"}, status=400)

    if Category.objects.filter(name__iexact=name).exists():
        return Response({"error": "Category already exists"}, status=400)

    category = Category.objects.create(name=name)

    return Response({
        "id": category.id,
        "name": category.name
    })