from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from . import views

router = DefaultRouter()
router.register('foods', views.FoodItemViewSet, basename='food')
router.register('reviews', views.ReviewViewSet, basename='review')
router.register('orders', views.OrderViewSet, basename='order')

urlpatterns = [
    # Router endpoints
    path('', include(router.urls)),
    
    # Registration & profile
    path('register/', views.RegisterAPIView.as_view(), name='api_register'),
    path('profile/', views.ProfileAPIView.as_view(), name='api_profile'),
    
    # JWT authentication tokens
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
