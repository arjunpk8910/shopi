from .models import ShopiUser

def user_context(request):
    """
    Makes `current_user` and `shopi_username` available in all templates.
    """
    username = request.session.get('shopi_username')
    user = None
    if username:
        user = ShopiUser.objects.filter(username=username).first()
    return {
        'current_user': user,
        'shopi_username': username,
    }
