from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, Http404
from food.models import FoodItem
from .models import Cart, CartItem, Order, OrderItem
from .forms import CheckoutForm
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

# PDF Generation Imports
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

@login_required
def cart_detail(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    return render(request, 'orders/cart_detail.html', {'cart': cart})

@login_required
def add_to_cart(request, food_id):
    food_item = get_object_or_404(FoodItem, id=food_id)
    if not food_item.is_available:
        messages.warning(request, f"Sorry, {food_item.dish} is currently unavailable.")
        return redirect('food:Food_List')
    
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart_item, item_created = CartItem.objects.get_or_create(cart=cart, food_item=food_item)
    
    if not item_created:
        cart_item.quantity += 1
        cart_item.save()
        messages.success(request, f"Updated quantity of {food_item.dish} in your cart.")
    else:
        messages.success(request, f"Added {food_item.dish} to your cart.")
        
    return redirect('orders:cart_detail')

@login_required
def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    dish_name = cart_item.food_item.dish
    cart_item.delete()
    messages.success(request, f"Removed {dish_name} from your cart.")
    return redirect('orders:cart_detail')

@login_required
def update_cart_quantity(request, item_id):
    if request.method == 'POST':
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        try:
            quantity = int(request.POST.get('quantity', 1))
            if quantity > 0:
                cart_item.quantity = quantity
                cart_item.save()
                messages.success(request, f"Updated quantity of {cart_item.food_item.dish}.")
            else:
                cart_item.delete()
                messages.success(request, f"Removed {cart_item.food_item.dish} from your cart.")
        except ValueError:
            messages.error(request, "Invalid quantity entered.")
    return redirect('orders:cart_detail')

@login_required
def checkout(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    if not cart.items.exists():
        messages.warning(request, "Your cart is empty. Add items before checking out.")
        return redirect('food:Food_List')
        
    form = CheckoutForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        order = Order.objects.create(
            user=request.user,
            shipping_address=form.cleaned_data['shipping_address'],
            phone_number=form.cleaned_data['phone_number'],
            total_amount=cart.total_price
        )
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                food_item=item.food_item,
                dish_name=item.food_item.dish,
                price=item.food_item.price,
                quantity=item.quantity
            )
        cart.items.all().delete()
        messages.success(request, "Order placed successfully!")
        return redirect('orders:order_detail', order_id=order.id)
        
    return render(request, 'orders/checkout.html', {'form': form, 'cart': cart})

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'orders/order_history.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    # Check permissions: user can view their own, or admin/staff can view any
    if order.user != request.user and not request.user.is_staff:
        raise Http404("You do not have permission to view this order.")
    return render(request, 'orders/order_detail.html', {'order': order})

@login_required
def generate_invoice_pdf(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if order.user != request.user and not request.user.is_staff:
        raise Http404("Unauthorized to generate invoice for this order.")
        
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    
    # Theme settings (Dark Slate blue styling)
    primary_color = colors.HexColor('#2c3e50')
    secondary_color = colors.HexColor('#7f8c8d')
    line_color = colors.HexColor('#bdc3c7')
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=primary_color,
        spaceAfter=15
    )
    normal_style = ParagraphStyle(
        'InvoiceNormal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=primary_color,
        leading=14
    )
    bold_style = ParagraphStyle(
        'InvoiceBold',
        parent=normal_style,
        fontName='Helvetica-Bold'
    )
    
    elements = []
    
    # Title & Metadata
    elements.append(Paragraph(f"INVOICE - ORDER #{order.id}", title_style))
    elements.append(Paragraph(f"<b>Date:</b> {order.created_at.strftime('%Y-%m-%d %H:%M:%S')}", normal_style))
    elements.append(Paragraph(f"<b>Customer Username:</b> {order.user.username}", normal_style))
    elements.append(Paragraph(f"<b>Customer Email:</b> {order.user.email}", normal_style))
    elements.append(Paragraph(f"<b>Phone:</b> {order.phone_number}", normal_style))
    elements.append(Paragraph(f"<b>Shipping Address:</b> {order.shipping_address}", normal_style))
    elements.append(Paragraph(f"<b>Status:</b> {order.get_status_display()}", normal_style))
    elements.append(Spacer(1, 20))
    
    # Table headers and contents
    data = [['Item Name', 'Unit Price', 'Quantity', 'Total']]
    for item in order.items.all():
        data.append([
            item.dish_name,
            f"${item.price:.2f}",
            str(item.quantity),
            f"${item.total_price:.2f}"
        ])
    data.append(['', '', 'Total Amount:', f"${order.total_amount:.2f}"])
    
    table = Table(data, colWidths=[240, 100, 100, 100])
    
    t_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), primary_color),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 1), (0, -1), 'LEFT'), # Left align item names
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -2), colors.HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -2), 0.5, line_color),
        ('LINEBELOW', (0, -1), (-1, -1), 1.5, primary_color),
        ('FONTNAME', (2, -1), (3, -1), 'Helvetica-Bold'),
        ('TOPPADDING', (0, -1), (-1, -1), 10),
    ])
    table.setStyle(t_style)
    elements.append(table)
    
    # Build Document
    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Invoice_Order_{order.id}.pdf"'
    response.write(pdf)
    return response

@login_required
def export_orders_excel(request):
    # Fetch orders based on authorization levels
    if request.user.is_staff:
        orders = Order.objects.all()
    else:
        orders = Order.objects.filter(user=request.user)
        
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Order History"
    
    # Styles
    title_font = Font(name='Segoe UI', size=14, bold=True, color='2C3E50')
    header_font = Font(name='Segoe UI', size=11, bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='2C3E50', end_color='2C3E50', fill_type='solid')
    center_align = Alignment(horizontal='center', vertical='center')
    left_align = Alignment(horizontal='left', vertical='center')
    
    ws.append([]) # spacer line
    ws.cell(row=2, column=2, value="FOOD MANAGEMENT SYSTEM - ORDER EXPORTS").font = title_font
    ws.append([]) # spacer line
    
    headers = ["Order ID", "Customer", "Phone Number", "Total Amount", "Status", "Date Created", "Shipping Address"]
    ws.append(headers)
    
    # Format header row
    header_row = ws[4]
    for cell in header_row:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        
    for order in orders:
        ws.append([
            order.id,
            order.user.username,
            order.phone_number,
            float(order.total_amount),
            order.get_status_display(),
            order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            order.shipping_address
        ])
        
    # Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            # Check row count to bypass header margins
            if cell.row < 4 or cell.value is None:
                continue
            max_len = max(max_len, len(str(cell.value)))
        if max_len > 0:
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)
            
    # Save spreadsheet to HTTP response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="Order_Export.xlsx"'
    wb.save(response)
    return response
