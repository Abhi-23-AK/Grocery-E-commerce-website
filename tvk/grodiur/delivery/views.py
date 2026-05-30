from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import authenticate, login as auth_login
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from .models import DeliveryBoy, DeliveryAssignment, Notification
from orders.models import Order
import json


# ─── Helper: Check if user is admin/staff ─────────────────────────────────────
def is_admin(user):
    return user.is_staff or user.is_superuser


# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN PANEL VIEWS
# ═══════════════════════════════════════════════════════════════════════════════

def admin_login_view(request):
    """Admin login page - separate from customer login."""
    if request.user.is_authenticated and is_admin(request.user):
        return redirect('admin_panel')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)

        if user and is_admin(user):
            auth_login(request, user)
            return redirect('admin_panel')
        else:
            messages.error(request, "Invalid admin credentials.")

    return render(request, 'delivery/admin_login.html')


@login_required
@user_passes_test(is_admin, login_url='/delivery/admin-login/')
def admin_panel_view(request):
    """Main admin dashboard showing delivery boys and all orders."""
    delivery_boys = DeliveryBoy.objects.all()
    orders = Order.objects.all().order_by('-created_at')[:50]
    return render(request, 'delivery/admin_panel.html', {
        'delivery_boys': delivery_boys,
        'orders': orders,
    })


@login_required
@user_passes_test(is_admin, login_url='/delivery/admin-login/')
def add_delivery_boy(request):
    """Admin adds a new delivery boy."""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        picture = request.FILES.get('profile_picture')

        if not name:
            messages.error(request, "Delivery boy name is required.")
            return redirect('admin_panel')

        DeliveryBoy.objects.create(
            name=name,
            phone=phone,
            profile_picture=picture,
        )
        messages.success(request, f"Delivery boy '{name}' added successfully! 🚀")
    return redirect('admin_panel')


@login_required
@user_passes_test(is_admin, login_url='/delivery/admin-login/')
def remove_delivery_boy(request, boy_id):
    """Admin removes a delivery boy."""
    boy = get_object_or_404(DeliveryBoy, id=boy_id)
    name = boy.name
    boy.delete()
    messages.success(request, f"Delivery boy '{name}' removed.")
    return redirect('admin_panel')


# ═══════════════════════════════════════════════════════════════════════════════
# DELIVERY BOY DASHBOARD VIEWS
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
@user_passes_test(is_admin, login_url='/delivery/admin-login/')
def delivery_dashboard(request):
    """Dashboard showing all pending orders that delivery boys can pick."""
    delivery_boys = DeliveryBoy.objects.filter(is_active=True)
    # Orders that are confirmed/processing but NOT yet assigned to any delivery boy
    unassigned_orders = Order.objects.filter(
        status__in=['confirmed', 'processing']
    ).exclude(
        delivery_assignment__isnull=False
    ).order_by('-created_at')

    # Orders that are currently assigned (active deliveries)
    active_assignments = DeliveryAssignment.objects.filter(
        status__in=['picked', 'on_the_way']
    ).select_related('order', 'delivery_boy')

    # Completed deliveries
    completed = DeliveryAssignment.objects.filter(
        status='delivered'
    ).select_related('order', 'delivery_boy').order_by('-delivered_at')[:20]

    return render(request, 'delivery/dashboard.html', {
        'delivery_boys': delivery_boys,
        'unassigned_orders': unassigned_orders,
        'active_assignments': active_assignments,
        'completed': completed,
    })


@login_required
@user_passes_test(is_admin, login_url='/delivery/admin-login/')
def assign_order(request):
    """A delivery boy picks/claims an order. Sends notification to the user."""
    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        boy_id = request.POST.get('delivery_boy_id')

        order = get_object_or_404(Order, id=order_id)
        boy = get_object_or_404(DeliveryBoy, id=boy_id)

        # Check if order is already assigned
        if hasattr(order, 'delivery_assignment'):
            messages.error(request, "This order is already assigned.")
            return redirect('delivery_dashboard')

        # Create the assignment
        DeliveryAssignment.objects.create(order=order, delivery_boy=boy, status='picked')

        # Update order status
        order.status = 'out_for_delivery'
        order.save()

        # Send notification to the customer
        Notification.objects.create(
            user=order.user,
            message=f"🚴 Your order #{order.order_id} has been picked up by {boy.name} and is on its way!"
        )

        messages.success(request, f"Order #{order.order_id} assigned to {boy.name}!")
    return redirect('delivery_dashboard')


@login_required
@user_passes_test(is_admin, login_url='/delivery/admin-login/')
def mark_delivered(request, assignment_id):
    """Mark an order as delivered."""
    assignment = get_object_or_404(DeliveryAssignment, id=assignment_id)
    assignment.status = 'delivered'
    assignment.delivered_at = timezone.now()
    assignment.save()

    # Update the order status too
    assignment.order.status = 'delivered'
    assignment.order.save()

    # Notify the customer
    Notification.objects.create(
        user=assignment.order.user,
        message=f"✅ Your order #{assignment.order.order_id} has been delivered by {assignment.delivery_boy.name}. Enjoy your groceries!"
    )

    messages.success(request, f"Order #{assignment.order.order_id} marked as delivered!")
    return redirect('delivery_dashboard')


# ═══════════════════════════════════════════════════════════════════════════════
# USER NOTIFICATION API
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def user_notifications_api(request):
    """API endpoint returning unread notifications for the logged-in user."""
    notifications = Notification.objects.filter(user=request.user, is_read=False)
    data = [{
        'id': n.id,
        'message': n.message,
        'created_at': n.created_at.strftime('%b %d, %I:%M %p'),
    } for n in notifications]
    return JsonResponse({'notifications': data, 'count': len(data)})


@login_required
def mark_notification_read(request, notif_id):
    """Mark a notification as read."""
    Notification.objects.filter(id=notif_id, user=request.user).update(is_read=True)
    return JsonResponse({'success': True})


@login_required
def mark_all_read(request):
    """Mark all notifications as read for current user."""
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return JsonResponse({'success': True})
