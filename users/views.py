from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.urls import reverse
import uuid

from .forms import registerform, UserUpdateForm, ProfileUpdateForm
from .models import Profile

def register(request):
    if request.method == 'POST':
        form = registerform(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False # Deactivate user until email is verified
            user.save()
            
            # Retrieve profile (created via post_save signal) and set token
            profile = user.profile
            token = str(uuid.uuid4())
            profile.verification_token = token
            profile.save()
            
            # Build and send email
            verify_url = request.build_absolute_uri(reverse('verify_email', args=[token]))
            subject = "Verify Your Account - Food Management System"
            message = f"Hello {user.username},\n\nThank you for registering. Please click the link below to verify your account:\n{verify_url}\n\nHave a great day!"
            
            send_mail(
                subject,
                message,
                'noreply@foodmanagementsystem.com',
                [user.email],
                fail_silently=False,
            )
            
            messages.success(request, f"Registration successful! Verification email sent to {user.email}. Please verify to log in.")
            return redirect('login')
    else:
        form = registerform()
    return render(request, "users/register.html", {'form': form})

def verify_email(request, token):
    profile = get_object_or_404(Profile, verification_token=token)
    user = profile.user
    user.is_active = True
    user.save()
    
    profile.is_verified = True
    profile.verification_token = None
    profile.save()
    
    messages.success(request, "Your email has been verified! You can now log in.")
    return redirect('login')

def logout_user(request):
    logout(request)
    return render(request, 'users/Logout.html')

@login_required
def profilepage(request):
    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, "Your profile details have been updated successfully.")
            return redirect('profilepage')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=request.user.profile)
        
    context = {
        'u_form': u_form,
        'p_form': p_form
    }
    return render(request, 'users/profile.html', context)
