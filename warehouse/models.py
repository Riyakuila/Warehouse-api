from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        AUDITOR = "AUDITOR", "Auditor"
        TECHNICIAN = "TECHNICIAN", "Technician"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.TECHNICIAN,
    )

    def __str__(self):
        return f"{self.username} ({self.role})"


class StorageLocation(models.Model):
    code = models.CharField(max_length=2, unique=True)  # e.g., A1, B2, E5
    row = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    col = models.CharField(max_length=1)  # A-E
    is_transfer_point = models.BooleanField(default=False)

    class Meta:
        ordering = ["row", "col"]

    def __str__(self):
        return self.code


class Pallet(models.Model):
    pallet_number = models.CharField(max_length=50, unique=True)
    barcode = models.CharField(max_length=100, unique=True)
    item_name = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    location = models.OneToOneField(
        StorageLocation,
        on_delete=models.PROTECT,
        related_name="pallet",
    )
    loaded_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="loaded_pallets",
    )
    loaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pallet_number} @ {self.location.code}"


class Shuttle(models.Model):
    class Status(models.TextChoices):
        IDLE = "IDLE", "Idle"
        ACTIVE = "ACTIVE", "Active"
        CHARGING = "CHARGING", "Charging"
        MAINTENANCE = "MAINTENANCE", "Maintenance"

    identifier = models.CharField(max_length=50, unique=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.IDLE,
    )
    battery_percentage = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.identifier} ({self.status}, {self.battery_percentage}%)"


class OccupancyHistory(models.Model):
    date = models.DateField(unique=True)
    occupied_count = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(24)]
    )
    free_count = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(24)]
    )

    class Meta:
        ordering = ["date"]

    def __str__(self):
        return f"{self.date}: {self.occupied_count}/24 occupied"