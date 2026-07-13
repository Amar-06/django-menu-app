from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Q
from django.views.generic import ListView, DetailView, CreateView

from .models import Category, FoodItem, Review, Wishlist
from .forms import FoodForm

# ---------------- LIST VIEW (Menu Catalog with Search & Filter) ----------------

class FoodList_classview(ListView):
    model = FoodItem
    template_name = 'food/foodlist.html'
    context_object_name = 'food_list'
    paginate_by = 6

    def get_queryset(self):
        # Only show available food items
        queryset = FoodItem.objects.filter(is_available=True)
        
        # Filtering by category slug
        category_slug = self.request.GET.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
            
        # Search query
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(
                Q(dish__icontains=query) | Q(description__icontains=query)
            )
        return queryset.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['selected_category'] = self.request.GET.get('category', '')
        context['search_query'] = self.request.GET.get('q', '')
        return context


# ---------------- DETAIL VIEW (Food Item Details with Reviews) ----------------

class FoodDetail_classview(DetailView):
    model = FoodItem
    template_name = 'food/detail.html'
    context_object_name = 'food_details'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['reviews'] = self.object.reviews.all().order_by('-created_at')
        context['average_rating'] = self.object.average_rating
        
        # Check if item is in user's wishlist
        in_wishlist = False
        if self.request.user.is_authenticated:
            wishlist, created = Wishlist.objects.get_or_create(user=self.request.user)
            if self.object in wishlist.items.all():
                in_wishlist = True
        context['in_wishlist'] = in_wishlist
        return context


# ---------------- ADD FOOD (Class-based Creation) ----------------

class FoodCreateView(LoginRequiredMixin, CreateView):
    model = FoodItem
    form_class = FoodForm
    template_name = 'food/foodadd.html'

    def form_valid(self, form):
        form.instance.user_name = self.request.user
        messages.success(self.request, f"Food item '{form.instance.dish}' added successfully!")
        return super().form_valid(form)


# ---------------- UPDATE FOOD ----------------

@login_required
def update_food(request, pk):
    item = get_object_or_404(FoodItem, pk=pk)
    
    # Restrict editing to owners or staff
    if item.user_name != request.user and not request.user.is_staff:
        messages.error(request, "You do not have permission to edit this food item.")
        return redirect('food:Food_Detail', pk=pk)

    form = FoodForm(request.POST or None, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, f"Food item '{item.dish}' updated successfully.")
        return redirect('food:Food_Detail', pk=pk)

    return render(
        request,
        'food/foodupdate.html',
        {
            'form': form,
            'item': item
        }
    )


# ---------------- DELETE FOOD ----------------

@login_required
def delete_food(request, pk):
    item = get_object_or_404(FoodItem, pk=pk)
    
    # Restrict deletion to owners or staff
    if item.user_name != request.user and not request.user.is_staff:
        messages.error(request, "You do not have permission to delete this food item.")
        return redirect('food:Food_Detail', pk=pk)

    if request.method == 'POST':
        dish_name = item.dish
        item.delete()
        messages.success(request, f"Food item '{dish_name}' deleted successfully.")
        return redirect('food:Food_List')

    return render(
        request,
        'food/fooddelete.html',
        {'item': item}
    )


# ---------------- RATINGS AND REVIEWS ----------------

@login_required
def add_review(request, pk):
    if request.method == 'POST':
        food_item = get_object_or_404(FoodItem, pk=pk)
        try:
            rating = int(request.POST.get('rating', 5))
            comment = request.POST.get('comment', '').strip()
            
            if 1 <= rating <= 5 and comment:
                Review.objects.create(
                    food_item=food_item,
                    user=request.user,
                    rating=rating,
                    comment=comment
                )
                messages.success(request, "Your review has been posted successfully!")
            else:
                messages.error(request, "Please enter a valid rating (1-5) and write a comment.")
        except (ValueError, TypeError):
            messages.error(request, "Invalid rating value.")
            
    return redirect('food:Food_Detail', pk=pk)


# ---------------- WISHLIST ----------------

@login_required
def toggle_wishlist(request, pk):
    food_item = get_object_or_404(FoodItem, pk=pk)
    wishlist, created = Wishlist.objects.get_or_create(user=request.user)
    
    if food_item in wishlist.items.all():
        wishlist.items.remove(food_item)
        messages.success(request, f"Removed '{food_item.dish}' from your wishlist.")
    else:
        wishlist.items.add(food_item)
        messages.success(request, f"Added '{food_item.dish}' to your wishlist.")
        
    return redirect(request.META.get('HTTP_REFERER', 'food:Food_List'))

@login_required
def wishlist_detail(request):
    wishlist, created = Wishlist.objects.get_or_create(user=request.user)
    return render(request, 'food/wishlist.html', {'wishlist': wishlist})