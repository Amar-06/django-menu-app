import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings')
django.setup()

from food.models import Category, FoodItem
from django.utils.text import slugify

def seed_database():
    categories = ['Breakfast', 'Lunch', 'Dinner', 'Snacks']
    
    # 1. Create categories
    category_instances = {}
    for cat_name in categories:
        cat, created = Category.objects.get_or_create(
            name=cat_name,
            slug=slugify(cat_name)
        )
        category_instances[cat_name.lower()] = cat
        if created:
            print(f"Created category: {cat_name}")
            
    # 2. Assign default categories to existing items
    foods = FoodItem.objects.all()
    print(f"Found {foods.count()} dishes. Checking category linkings...")
    
    for item in foods:
        if not item.category:
            dish_lower = item.dish.lower()
            if any(w in dish_lower for w in ['egg', 'pancake', 'toast', 'tea', 'coffee', 'breakfast']):
                item.category = category_instances['breakfast']
            elif any(w in dish_lower for w in ['burger', 'pizza', 'rice', 'curry', 'pasta', 'lunch']):
                item.category = category_instances['lunch']
            elif any(w in dish_lower for w in ['steak', 'dinner', 'soup', 'roast']):
                item.category = category_instances['dinner']
            else:
                item.category = category_instances['snacks']
            item.save()
            print(f"Assigned category '{item.category.name}' to dish '{item.dish}'")

if __name__ == '__main__':
    seed_database()
