from django.core.exceptions import PermissionDenied
from django.utils.deprecation import MiddlewareMixin
from apps.audit.utils import log_action

class AuditExceptionMiddleware(MiddlewareMixin):
    def process_exception(self, request, exception):
        if isinstance(exception, PermissionDenied):
            log_action(
                user=request.user if request.user.is_authenticated else None,
                action='ACCESS_DENIED',
                module='core',
                object_type='URL',
                object_repr=request.path,
                request=request,
                status='blocked',
                risk_level='high'
            )
        return None
