from django.core import signing
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from .models import User

class BearerTokenAuthentication(BaseAuthentication):
    keyword = b'bearer'
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts: return None
        if parts[0].lower() != self.keyword: return None
        if len(parts) != 2: raise AuthenticationFailed('无效的认证令牌')
        try:
            payload = signing.loads(parts[1].decode(), salt='course-manager-auth', max_age=60 * 60 * 12)
            user = User.objects.get(pk=payload['uid'], is_active=True)
        except (signing.BadSignature, signing.SignatureExpired, User.DoesNotExist, KeyError, ValueError):
            raise AuthenticationFailed('登录已失效，请重新登录')
        return (user, None)
