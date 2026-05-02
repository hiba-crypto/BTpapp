from django.views.generic import ListView, TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import HttpResponse
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count
from django.db.models.functions import TruncHour
from .models import AuditLog
from apps.accounts.decorators import module_required
import csv
from openpyxl import Workbook
import json

def is_admin_or_auditor(user):
    return user.groups.filter(name__in=['Admin', 'Auditeur']).exists()

class AuditLogListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = AuditLog
    template_name = 'audit/audit_log.html'
    context_object_name = 'logs'
    paginate_by = 50

    def test_func(self):
        return is_admin_or_auditor(self.request.user)

    def get_queryset(self):
        queryset = super().get_queryset().order_by('-timestamp')
        
        # Filtres
        action = self.request.GET.get('action')
        date = self.request.GET.get('date')
        user_id = self.request.GET.get('user')

        if action:
            queryset = queryset.filter(action=action)
        if date:
            queryset = queryset.filter(timestamp__date=date)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
            
        return queryset

class SecurityDashboardView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'audit/security_dashboard.html'
    
    def test_func(self):
        return is_admin_or_auditor(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Tentatives échouées aujourd'hui
        context['failed_logins_today'] = AuditLog.objects.filter(
            action='LOGIN_FAIL', timestamp__gte=today_start
        ).count()
        
        # Accès refusés 403 aujourd'hui (Action READ/CREATE/etc with status blocked or specialized action)
        context['access_denied_today'] = AuditLog.objects.filter(
            action='ACCESS_DENIED', timestamp__gte=today_start
        ).count()
        
        # Transactions financières > 500 000 DZD ce mois
        # On peut filtrer sur module=finance, risk_level=high/critical
        # ou mieux : utiliser le message dans new_value si on stocke le montant.
        # Approximation via AuditLog :
        context['high_value_tx_month'] = AuditLog.objects.filter(
            module='finance', risk_level__in=['high', 'critical'], timestamp__gte=month_start
        ).count()
        
        # Activité par heure (dernières 24h)
        last_24h = now - timedelta(hours=24)
        hourly_activity = AuditLog.objects.filter(timestamp__gte=last_24h) \
            .annotate(hour=TruncHour('timestamp')) \
            .values('hour') \
            .annotate(count=Count('id')) \
            .order_by('hour')
            
        context['chart_labels'] = json.dumps([item['hour'].strftime('%H:%M') for item in hourly_activity])
        context['chart_data'] = json.dumps([item['count'] for item in hourly_activity])
        
        # Dernières 10 alertes critiques
        context['recent_critical'] = AuditLog.objects.filter(
            risk_level='critical'
        ).order_by('-timestamp')[:10]
        
        return context

class ExportAuditView(LoginRequiredMixin, UserPassesTestMixin, View):
    def test_func(self):
        return is_admin_or_auditor(self.request.user)
        
    def get(self, request):
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="audit_logs.xlsx"'

        wb = Workbook()
        ws = wb.active
        ws.title = "Audit Logs"
        
        columns = ['Date', 'Utilisateur', 'IP', 'Action', 'Module', 'Objet', 'Niveau de Risque', 'Statut']
        ws.append(columns)

        for log in AuditLog.objects.all()[:1000]:
            ws.append([
                log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                log.username_snapshot,
                log.ip_address,
                log.get_action_display(),
                log.module,
                log.object_repr,
                log.get_risk_level_display(),
                log.get_status_display()
            ])

        wb.save(response)
        return response
