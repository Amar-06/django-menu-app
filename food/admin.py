# from django.contrib import admin
# from .models import food
# from .forms import addform
# # Register your models here.
# admin.site.register(food)



from django.contrib import admin
from .models import Category, FoodItem, Review, Wishlist

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ('dish', 'category', 'price', 'is_available', 'user_name')
    list_filter = ('category', 'is_available')
    search_fields = ('dish', 'description')

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('food_item', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user',)