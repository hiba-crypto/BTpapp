from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.db.models import Sum, Count
from apps.projects.models import Projet, SituationTravaux
from apps.finance.models import CompteBancaire, EcritureComptable
from apps.employees.models import Employe
from apps.fleet.models import Engin

class PublicLandingView(TemplateView):
    template_name = 'public/landing.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['projets_realises'] = Projet.objects.filter(statut='termine')[:6]
        return context

class DashboardRouterView(LoginRequiredMixin, TemplateView):
    """
    Redirects user to the correct dashboard based on their primary role/group.
    """
    def get(self, request, *args, **kwargs):
        groups = request.user.groups.values_list('name', flat=True)
        if 'dg' in groups or request.user.is_superuser:
            return redirect('dg_dashboard')
        elif 'rh' in groups:
            return redirect('rh_dashboard')
        elif 'comptable' in groups:
            return redirect('finance_dashboard')
        elif 'chef_projet' in groups:
            return redirect('projet_dashboard')
        return redirect('projet_dashboard') # Default

class DGDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard/dg_dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # KPI
        context['ca_total'] = SituationTravaux.objects.filter(statut='payee').aggregate(Sum('montant_periode_ht_dzd'))['montant_periode_ht_dzd__sum'] or 0
        context['tresorerie'] = CompteBancaire.objects.filter(is_active=True).aggregate(Sum('solde_dzd'))['solde_dzd__sum'] or 0
        context['projets_actifs'] = Projet.objects.filter(statut='en_cours').count()
        context['effectif'] = Employe.objects.filter(statut='ACTIF').count()

        # ---- Graphique Evolution CA par mois ----
        from django.db.models.functions import TruncMonth
        import json
        ca_par_mois = (
            SituationTravaux.objects
            .filter(statut__in=['payee', 'validee'])
            .values('mois', 'annee')
            .annotate(total=Sum('montant_periode_ht_dzd'))
            .order_by('annee', 'mois')
        )
        mois_labels = []
        mois_data = []
        MOIS = ['','Jan','Fév','Mar','Avr','Mai','Jun','Jul','Aoû','Sep','Oct','Nov','Déc']
        for entry in ca_par_mois:
            mois_labels.append(f"{MOIS[entry['mois']]} {entry['annee']}")
            mois_data.append(float(entry['total']))
        context['chart_ca_labels'] = json.dumps(mois_labels)
        context['chart_ca_data']   = json.dumps(mois_data)

        # ---- Graphique Répartition des Charges ----
        from apps.projects.models import RentabiliteProjet
        rent_stats = RentabiliteProjet.objects.aggregate(
            mo=Sum('cout_mo_dzd'),
            mat=Sum('cout_materiaux_dzd'),
            eng=Sum('cout_engins_dzd'),
            st=Sum('cout_sous_traitance_dzd'),
            fg=Sum('frais_generaux_dzd')
        )
        context['chart_budget_data'] = json.dumps([
            float(rent_stats['mo'] or 0),
            float(rent_stats['mat'] or 0),
            float(rent_stats['eng'] or 0),
            float(rent_stats['st'] or 0),
            float(rent_stats['fg'] or 0),
        ])

        # ---- Graphique Évaluation Fournisseurs (Top 5) ----
        from apps.suppliers.models import Fournisseur
        top_suppliers = Fournisseur.objects.filter(is_active=True, note_qualite__gt=0).order_by('-note_qualite')[:5]
        context['supplier_labels'] = json.dumps([s.raison_sociale[:20] for s in top_suppliers])
        context['supplier_notes']  = json.dumps([float(s.note_qualite) for s in top_suppliers])

        # Projets for progress bars
        context['projets'] = Projet.objects.filter(is_active=True)
        context['projets_json'] = json.dumps([
            {'ref': p.reference, 'pct': float(p.avancement_pct)} for p in context['projets']
        ])

        return context

class RHDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard/rh_dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['effectif_total'] = Employe.objects.filter(statut='ACTIF').count()
        # Add more RH specific KPIs here
        return context

class FinanceDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard/finance_dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comptes'] = CompteBancaire.objects.all()
        context['total_cash'] = context['comptes'].aggregate(Sum('solde_dzd'))['solde_dzd__sum'] or 0
        return context

class ProjetDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard/projet_dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['projets'] = Projet.objects.all()
        return context

class NotificationsListView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard/notifications.html'
