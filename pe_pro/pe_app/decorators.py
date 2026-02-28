from django.shortcuts import redirect

def admin_only(view_func):
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'admin':
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def staff_only(view_func):
    def wrapper(request, *args, **kwargs):
        if request.user.role not in ['admin','staff']:
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper
