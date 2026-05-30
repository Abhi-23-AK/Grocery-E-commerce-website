from django.db import models
from django.conf import settings
from orders.models import Order


class DeliveryBoy(models.Model):
    """A delivery person managed by the admin."""
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, blank=True)
    profile_picture = models.ImageField(upload_to='delivery_boys/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Delivery Boys"


class DeliveryAssignment(models.Model):
    """Links an order to a delivery boy who picked it up."""
    STATUS_CHOICES = [
        ('picked', 'Picked Up'),
        ('on_the_way', 'On the Way'),
        ('delivered', 'Delivered'),
    ]
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='delivery_assignment')
    delivery_boy = models.ForeignKey(DeliveryBoy, on_delete=models.CASCADE, related_name='assignments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='picked')
    picked_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.order.order_id} → {self.delivery_boy.name}"

    class Meta:
        ordering = ['-picked_at']


class Notification(models.Model):
    """In-app notification shown on the user's profile page."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.user.username}: {self.message[:50]}"

    class Meta:
        ordering = ['-created_at']
