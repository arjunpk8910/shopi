class NoCacheMiddleware:
    """
    Requirement 6: Send Cache-Control: no-store on private pages and API responses
    so the browser back button after logout doesn't show old session or cart data.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        path = request.path_info

        # Apply no-store to private endpoints and data APIs
        if (
            path.startswith('/api/') or
            path.startswith('/account/') or
            path.startswith('/cart/') or
            path.startswith('/wishlist/') or
            path.startswith('/auth/') or
            path.startswith('/login/') or
            path.startswith('/logout/')
        ):
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'

        return response
