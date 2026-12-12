from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """Ensure authenticated user has one of the allowed roles."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('landing')
            if request.user.role not in allowed_roles:
                messages.error(request, 'Access denied: You do not have permission to view this page.')
                return redirect('dashboard_redirect')
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def class_incharge_required(view_func):
    """Ensure the logged-in staff member is authorized as a Class Incharge with an assigned class."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'STAFF':
            messages.error(request, 'Access denied: Staff privileges required.')
            return redirect('landing')
        staff = getattr(request.user, 'staff_profile', None)
        if not staff or not staff.is_class_incharge_authorized:
            messages.error(request, 'Access denied: You are not authorized as a Class Incharge.')
            return redirect('staff_dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped
