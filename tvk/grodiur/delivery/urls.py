from django.urls import path
from . import views

urlpatterns = [
    # Admin
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('admin-panel/', views.admin_panel_view, name='admin_panel'),
    path('add-delivery-boy/', views.add_delivery_boy, name='add_delivery_boy'),
    path('remove-delivery-boy/<int:boy_id>/', views.remove_delivery_boy, name='remove_delivery_boy'),

    # Delivery Dashboard
    path('dashboard/', views.delivery_dashboard, name='delivery_dashboard'),
    path('assign-order/', views.assign_order, name='assign_order'),
    path('mark-delivered/<int:assignment_id>/', views.mark_delivered, name='mark_delivered'),

    # User Notifications
    path('api/notifications/', views.user_notifications_api, name='user_notifications_api'),
    path('api/notifications/<int:notif_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('api/notifications/read-all/', views.mark_all_read, name='mark_all_notifications_read'),
]
