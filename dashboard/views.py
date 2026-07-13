from django.shortcuts import render
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.models import User
from django.db.models import Sum, Count
from orders.models import Order, OrderItem
from food.models import FoodItem
from datetime import datetime, timedelta

def is_staff_or_admin(user):
    # Checks if user is_staff, is_superuser, or has a profile role of admin/staff
    if not user.is_authenticated:
        return False
    return user.is_staff or user.is_superuser or (hasattr(user, 'profile') and user.profile.role in ['admin', 'staff'])

@user_passes_test(is_staff_or_admin)
def admin_dashboard(request):
    total_sales = Order.objects.filter(status='delivered').aggregate(total=Sum('total_amount'))['total'] or 0
    total_orders = Order.objects.count()
    total_users = User.objects.count()
    total_food_items = FoodItem.objects.count()

    # Most ordered items based on OrderItem quantities
    most_ordered = OrderItem.objects.values('dish_name')\
        .annotate(total_qty=Sum('quantity'))\
        .order_by('-total_qty')[:5]

    # Sales metrics for the last 7 days
    today = datetime.now().date()
    sales_last_7_days = []
    labels_last_7_days = []
    
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_sales = Order.objects.filter(created_at__date=day, status='delivered').aggregate(total=Sum('total_amount'))['total'] or 0
        sales_last_7_days.append(float(day_sales))
        labels_last_7_days.append(day.strftime('%b %d'))

    # Order status count distribution
    status_counts = Order.objects.values('status').annotate(count=Count('id'))
    status_labels = [s['status'].capitalize() for s in status_counts]
    status_values = [s['count'] for s in status_counts]

    context = {
        'total_sales': total_sales,
        'total_orders': total_orders,
        'total_users': total_users,
        'total_food_items': total_food_items,
        'most_ordered': most_ordered,
        'sales_chart_labels': labels_last_7_days,
        'sales_chart_data': sales_last_7_days,
        'status_labels': status_labels,
        'status_values': status_values,
    }
    return render(request, 'dashboard/admin_dashboard.html', context)
