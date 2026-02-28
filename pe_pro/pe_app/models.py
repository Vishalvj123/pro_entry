from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.auth import get_user_model
import uuid


# =====================================================
# CUSTOM USER
# =====================================================

class AppUser(AbstractUser):

    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('staff', 'Staff'),
        ('viewer', 'Viewer'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='staff'
    )

    def __str__(self):
        return self.username


User = get_user_model()


# =====================================================
# CATEGORY
# =====================================================

class Category(models.Model):
    name = models.CharField(max_length=200, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


# =====================================================
# COMPANY (Brand + Location)
# =====================================================

class Company(models.Model):
    name = models.CharField(max_length=200, unique=True)

    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


# =====================================================
# GOODS BATCH
# =====================================================

class GoodsBatch(models.Model):

    batch_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True
    )

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="batches"
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="batches"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="batches_created"
    )
    status = models.CharField(max_length=20, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.company.name} - {self.batch_id}"


# =====================================================
# GOODS ENTRY (1 Image = 1 Item)
# =====================================================

class GoodsEntry(models.Model):

    STATUS = (
        ('pending', 'Pending'),
        ('received', 'Received'),
        ('rejected', 'Rejected'),
    )

    batch = models.ForeignKey(
        GoodsBatch,
        on_delete=models.CASCADE,
        related_name="items"
    )

    item_name = models.CharField(
        max_length=200,
        null=True,
        blank=True
    )

    image = models.ImageField(upload_to='goods/')

    status = models.CharField(
        max_length=20,
        choices=STATUS,
        default='pending'
    )
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    is_temp_checked = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    checked_at = models.DateTimeField(null=True, blank=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="goods_created"
    )

    checked_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="goods_checked"
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        company_name = self.batch.company.name if self.batch else "No Company"
        return f"{company_name} - {self.item_name or 'Item'}"


# =====================================================
# GOODS LOG
# =====================================================

class GoodsLog(models.Model):

    ACTIONS = (
        ("CREATED", "Created"),
        ("CHECKED", "Checked"),
        ("REJECTED", "Rejected"),
    )

    goods = models.ForeignKey(
        GoodsEntry,
        on_delete=models.CASCADE,
        related_name="logs"
    )

    action = models.CharField(
        max_length=50,
        choices=ACTIONS
    )

    user = models.ForeignKey(
        AppUser,
        on_delete=models.SET_NULL,
        null=True
    )

    time = models.DateTimeField(auto_now_add=True)

    note = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ["time"]

    def __str__(self):
        return f"{self.goods} - {self.action}"