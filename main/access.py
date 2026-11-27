from functools import wraps

from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone

# Content types (normal / standard / pro) each subscription plan can open.
# No active subscription means the free tier.
CONTENT_TYPES_BY_PLAN = {
    None: ['normal'],
    'standard': ['normal', 'standard'],
    'pro': ['normal', 'standard', 'pro'],
}


def get_plan(user):
    """Return 'standard' or 'pro' for an active subscription, otherwise None."""
    premium_user = getattr(user, 'premium_user', None)
    if premium_user is None or premium_user.subscription_end < timezone.now():
        return None
    return premium_user.premium_type


def has_subscription(user):
    return get_plan(user) is not None


def allowed_types(user):
    return CONTENT_TYPES_BY_PLAN[get_plan(user)]


def restrict_content(model, type_field, redirect_to, kwarg='id', require_subscription=False):
    """Redirect to `redirect_to` unless the user's plan covers the requested object.

    `kwarg` is the URL keyword holding the object's primary key. With
    `require_subscription` the whole section is closed to the free tier.
    """
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            obj = get_object_or_404(model, pk=kwargs[kwarg])
            if require_subscription and not has_subscription(request.user):
                return redirect(redirect_to)
            if getattr(obj, type_field) not in allowed_types(request.user):
                return redirect(redirect_to)
            return view(request, *args, **kwargs)
        return wrapper
    return decorator
