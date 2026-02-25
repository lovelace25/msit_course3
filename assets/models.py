from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models import Sum
from simple_history.models import HistoricalRecords

# TOPIC 1: Custom User Models
class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Administrator'),
        ('MANAGER', 'Manager'),
        ('EMPLOYEE', 'Employee'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='EMPLOYEE')

    @property
    def is_manager_or_admin(self):
        return self.role in ['ADMIN', 'MANAGER'] or self.is_superuser

# TOPIC 2: Abstract Base Classes (Code Reuse)
class TimeStampedModel(models.Model):
    """
    An abstract base class model that provides self-updating
    'created' and 'modified' fields.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class Asset(TimeStampedModel):
    """
    Concrete model inheriting from TimeStampedModel.
    """
    ASSET_TYPES = (
        ('LAPTOP', 'Laptop'),
        ('MONITOR', 'Monitor'),
        ('PHONE', 'Phone'),
        ('FURNITURE', 'Furniture'),
    )

    name = models.CharField(max_length=100)
    asset_type = models.CharField(max_length=20, choices=ASSET_TYPES)
    # DecimalField is best practice for currency/value
    cost = models.DecimalField(max_digits=10, decimal_places=2) 
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assets')

    history = HistoricalRecords()
    
    def __str__(self):
        return f"{self.name} ({self.get_asset_type_display()})"

# New MaintenanceLog model
class MaintenanceLog(models.Model):
    """
    Model to track maintenance and repair history for assets.
    """
    asset = models.ForeignKey(
        Asset, 
        on_delete=models.CASCADE, 
        related_name='maintenance_logs',
        help_text="The asset that received maintenance"
    )
    service_date = models.DateField(
        help_text="Date when the maintenance was performed"
    )
    description = models.TextField(
        help_text="Detailed description of the repair or maintenance work performed"
    )
    cost = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Cost of the repair or maintenance"
    )
    
    # Add timestamp fields to track when the log was created/updated
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-service_date', '-created_at']  # Most recent maintenance first
        verbose_name = "Maintenance Log"
        verbose_name_plural = "Maintenance Logs"

    def __str__(self):
        return f"Maintenance for {self.asset.name} on {self.service_date} (${self.cost})"