from django.db.models.signals import post_save
from django.contrib.auth.models import User
from django.dispatch import receiver
from .models import Profile
from orders.models import Cart

@receiver(post_save,sender=User)
def build_profile(sender,instance,created,**kwargs):
    if created:
        role = 'admin' if instance.is_superuser else 'customer'
        Profile.objects.create(user=instance, role=role)
        Cart.objects.get_or_create(user=instance)

@receiver(post_save,sender=User)
def save_profile(sender, instance, **kwargs):
    instance.profile.save()