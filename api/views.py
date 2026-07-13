from rest_framework import viewsets, generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from food.models import Category, FoodItem, Review
from orders.models import Order, OrderItem
from .serializers import (
    UserSerializer, RegisterSerializer, FoodItemSerializer,
    ReviewSerializer, OrderSerializer, ProfileSerializer
)

class RegisterAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        # Deactivate user until email is verified (matches standard web flow)
        user.is_active = False
        user.save()
        
        # Build token for verification
        import uuid
        profile = user.profile
        token = str(uuid.uuid4())
        profile.verification_token = token
        profile.save()
        
        # Send verification email in background (or mock)
        from django.core.mail import send_mail
        from django.urls import reverse
        verify_url = request.build_absolute_uri(reverse('verify_email', args=[token]))
        
        send_mail(
            "Verify Your API Account",
            f"Please click this link to verify your API account registration:\n{verify_url}",
            "noreply@foodmanagementsystem.com",
            [user.email],
            fail_silently=True
        )

        return Response({
            "message": "User registered successfully! A verification email has been sent to confirm the account.",
            "user": UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)

class ProfileAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

class FoodItemViewSet(viewsets.ModelViewSet):
    queryset = FoodItem.objects.filter(is_available=True)
    serializer_class = FoodItemSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        serializer.save(user_name=self.request.user)

class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer

    def get_permissions(self):
        if self.action in ['create']:
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Order.objects.all()
        return Order.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        # Expecting billing/shipping details and cart list
        shipping_address = request.data.get('shipping_address')
        phone_number = request.data.get('phone_number')
        items_data = request.data.get('items') # expected: [{"food_item_id": 1, "quantity": 2}, ...]

        if not shipping_address or not phone_number or not items_data:
            return Response(
                {"error": "shipping_address, phone_number, and items list are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        total_amount = 0
        order_items_to_create = []

        for item in items_data:
            food_id = item.get('food_item_id')
            qty = item.get('quantity', 1)
            food_item = get_object_or_404(FoodItem, id=food_id)
            
            if not food_item.is_available:
                return Response(
                    {"error": f"Item '{food_item.dish}' is currently out of stock."},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
            price = food_item.price
            total_amount += price * qty
            order_items_to_create.append((food_item, price, qty))

        # Create Order
        order = Order.objects.create(
            user=self.request.user,
            shipping_address=shipping_address,
            phone_number=phone_number,
            total_amount=total_amount
        )

        for food_item, price, qty in order_items_to_create:
            OrderItem.objects.create(
                order=order,
                food_item=food_item,
                dish_name=food_item.dish,
                price=price,
                quantity=qty
            )

        serializer = self.get_serializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
