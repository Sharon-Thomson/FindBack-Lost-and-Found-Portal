from django.conf import settings
from django.db import models
from django.core.validators import MinLengthValidator
class ItemReport(models.Model):
    LOST = "LOST"
    FOUND = "FOUND"
    TYPE_CHOICES = [(LOST, "Lost"), (FOUND, "Found")]
    OPEN = "OPEN"
    CLAIMED = "CLAIMED"
    RETURNED = "RETURNED"
    CLOSED = "CLOSED"
    STATUS_CHOICES = [(OPEN, "Open"), (CLAIMED, "Claimed"), (RETURNED, "Returned"), (CLOSED, "Closed")]
    title = models.CharField(max_length=120)
    item_type = models.CharField(max_length=5, choices=TYPE_CHOICES)
    category = models.CharField(max_length=60)
    description = models.TextField(validators=[MinLengthValidator(10)])
    location = models.CharField(max_length=180)
    event_date = models.DateField()
    contact_email = models.EmailField()
    image = models.ImageField(upload_to="item_photos/", blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=OPEN)
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="item_reports")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-created_at"]
    def __str__(self):
        return f"{self.get_item_type_display()}: {self.title}"
class ClaimRequest(models.Model):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CLAIM_CHOICES = [(PENDING, "Pending"), (APPROVED, "Approved"), (REJECTED, "Rejected")]
    item = models.ForeignKey(ItemReport, on_delete=models.CASCADE, related_name="claims")
    claimant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="claims")
    message = models.TextField()
    status = models.CharField(max_length=10, choices=CLAIM_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["item", "claimant"], name="unique_claim_per_user_item")]
    def __str__(self):
        return f"{self.claimant} → {self.item.title}"
