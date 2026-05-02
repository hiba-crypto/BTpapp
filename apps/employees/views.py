import io
from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, FileResponse
from django.views.generic import ListView, DetailView, TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
import openpyxl
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

from .models import Employe, Contrat, Presence, BulletinPaie
from .utils import calculer_irg

class DashboardRHView(LoginRequiredMixin, TemplateView):
    template_name = 'employees/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        
        # 1. Masse salariale du mois
        masse_salariale = BulletinPaie.objects.filter(
            mois=now.month, annee=now.year
        ).aggregate(Sum('salaire_net'))['salaire_net__sum'] or 0
        context['masse_salariale'] = masse_salariale
        
        # 2. Nombre d'absences aujourd'hui
        context['absences_today'] = Presence.objects.filter(
            date=now.date(), statut='absent'
        ).count()
        
        # 3. CDD expirant dans 30 jours
        thirty_days = now.date() + timedelta(days=30)
        context['cdd_expiring'] = Employe.objects.filter(
            type_contrat='CDD', statut='actif', date_fin_contrat__lte=thirty_days, date_fin_contrat__gte=now.date()
        ).count()
        
        # 4. Effectif par catégorie
        categories = Employe.objects.filter(statut='actif').values('poste__categorie').annotate(total=Count('id'))
        context['chart_labels'] = [c['poste__categorie'] for c in categories]
        context['chart_data'] = [c['total'] for c in categories]
        
        return context

class EmployeListView(LoginRequiredMixin, ListView):
    model = Employe
    template_name = 'employees/employee_list.html'
    context_object_name = 'employes'
    
    def get_queryset(self):
        qs = super().get_queryset()
        statut = self.request.GET.get('statut')
        if statut:
            qs = qs.filter(statut=statut)
        return qs

class EmployeDetailView(LoginRequiredMixin, DetailView):
    model = Employe
    template_name = 'employees/employee_detail.html'
    context_object_name = 'employe'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['contrats'] = self.object.contrats.all().order_by('-date_debut')
        context['presences'] = self.object.presences.filter(date__month=timezone.now().month).order_by('-date')
        context['bulletins'] = self.object.bulletins.all().order_by('-annee', '-mois')
        return context

class ExportEmployeExcelView(LoginRequiredMixin, View):
    def get(self, request):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Employes"
        ws.append(['Matricule', 'Nom', 'Prénom', 'Poste', 'Statut'])

        for e in Employe.objects.all():
            ws.append([e.matricule, e.nom, e.prenom, e.poste.titre if e.poste else '', e.get_statut_display()])

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename=employes.xlsx'
        wb.save(response)
        return response

class BulletinPaiePDFView(LoginRequiredMixin, View):
    def get(self, request, pk, mois, annee):
        employe = get_object_or_404(Employe, pk=pk)
        
        # Calcul Automatique
        salaire_base = employe.salaire_base
        
        # Prime ancienneté (1% par an, max 25%)
        annees_anciennete = (timezone.now().date() - employe.date_embauche).days // 365
        pct_anciennete = min(Decimal(str(annees_anciennete * 0.01)), Decimal('0.25'))
        prime_anciennete = salaire_base * pct_anciennete
        
        indemnite_repas = Decimal('4000.00') # Forfait
        
        salaire_brut = salaire_base + prime_anciennete + indemnite_repas
        cnas = salaire_brut * Decimal('0.09')
        
        salaire_imposable = salaire_brut - cnas
        irg = calculer_irg(salaire_imposable)
        
        salaire_net = salaire_brut - cnas - irg
        
        # Generate PDF
        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=A4)
        
        p.setFont("Helvetica-Bold", 16)
        p.drawString(100, 800, f"Bulletin de Paie : {employe.nom} {employe.prenom}")
        p.setFont("Helvetica", 12)
        p.drawString(100, 770, f"Mois: {mois} / {annee}")
        p.drawString(100, 750, f"Matricule: {employe.matricule}")
        p.drawString(100, 730, f"Poste: {employe.poste.titre}")
        
        p.drawString(100, 680, f"Salaire de base: {salaire_base} DZD")
        p.drawString(100, 660, f"Prime Ancienneté: {prime_anciennete:.2f} DZD")
        p.drawString(100, 640, f"Indemnité Repas: {indemnite_repas} DZD")
        p.drawString(100, 620, f"Salaire Brut: {salaire_brut:.2f} DZD")
        
        p.setFillColor(colors.red)
        p.drawString(100, 580, f"Retenue CNAS (9%): {cnas:.2f} DZD")
        p.drawString(100, 560, f"Retenue IRG: {irg:.2f} DZD")
        
        p.setFillColor(colors.green)
        p.setFont("Helvetica-Bold", 14)
        p.drawString(100, 500, f"Net à payer: {salaire_net:.2f} DZD")
        
        p.showPage()
        p.save()
        buffer.seek(0)
        
        return FileResponse(buffer, as_attachment=True, filename=f"bulletin_{employe.matricule}_{mois}_{annee}.pdf")
