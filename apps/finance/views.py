import json
from decimal import Decimal
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, CreateView, UpdateView, View, DetailView
from django.db.models import Sum, Q
from django.http import HttpResponse

import openpyxl

from .models import CompteBancaire, EcritureComptable, CompteComptable
from .forms import CompteBancaireForm, EcritureComptableForm, FiltreEcritureForm
from apps.audit.utils import log_action

def is_comptable_or_admin(user):
    return user.groups.filter(name__in=['Comptable', 'Admin']).exists()

def is_dg_or_admin(user):
    return user.groups.filter(name__in=['DG', 'Admin']).exists()

def is_finance_viewer(user):
    return user.groups.filter(name__in=['Comptable', 'DG', 'Admin']).exists()

class CompteBancaireListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = CompteBancaire
    template_name = 'finance/compte_bancaire_list.html'
    context_object_name = 'comptes'

    def test_func(self):
        return is_finance_viewer(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['can_create'] = is_comptable_or_admin(self.request.user)
        return context

class CompteBancaireCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = CompteBancaire
    form_class = CompteBancaireForm
    template_name = 'finance/compte_bancaire_form.html'
    success_url = reverse_lazy('finance:compte_list')

    def test_func(self):
        return is_comptable_or_admin(self.request.user)

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        
        # Log Audit
        log_action(
            user=self.request.user,
            action='CREATE',
            module='finance',
            object_type='CompteBancaire',
            object_id=str(self.object.pk),
            new_val=json.dumps({
                'banque': self.object.banque,
                'intitule': self.object.intitule,
                'solde_dzd': str(self.object.solde_dzd)
            }),
            request=self.request,
            risk_level='high'
        )
        messages.success(self.request, "Compte bancaire créé avec succès.")
        return response

class CompteBancaireUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = CompteBancaire
    form_class = CompteBancaireForm
    template_name = 'finance/compte_bancaire_form.html'
    success_url = reverse_lazy('finance:compte_list')

    def test_func(self):
        return is_comptable_or_admin(self.request.user)

    def form_valid(self, form):
        # Récupérer l'ancienne valeur pour le log
        old_instance = CompteBancaire.objects.get(pk=self.object.pk)
        old_val = {
            'banque': old_instance.banque,
            'intitule': old_instance.intitule,
            'solde_dzd': str(old_instance.solde_dzd)
        }
        
        response = super().form_valid(form)
        
        new_val = {
            'banque': self.object.banque,
            'intitule': self.object.intitule,
            'solde_dzd': str(self.object.solde_dzd)
        }
        
        # Log Audit
        log_action(
            user=self.request.user,
            action='UPDATE',
            module='finance',
            object_type='CompteBancaire',
            object_id=str(self.object.pk),
            old_val=json.dumps(old_val),
            new_val=json.dumps(new_val),
            request=self.request,
            risk_level='high'
        )
        messages.success(self.request, "Compte bancaire modifié avec succès.")
        return response

class EcritureComptableListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = EcritureComptable
    template_name = 'finance/ecriture_list.html'
    context_object_name = 'ecritures'

    def test_func(self):
        return is_finance_viewer(self.request.user)

    def get_queryset(self):
        queryset = super().get_queryset().order_by('-date_ecriture', '-created_at')
        form = FiltreEcritureForm(self.request.GET)
        if form.is_valid():
            if form.cleaned_data.get('date_debut'):
                queryset = queryset.filter(date_ecriture__gte=form.cleaned_data['date_debut'])
            if form.cleaned_data.get('date_fin'):
                queryset = queryset.filter(date_ecriture__lte=form.cleaned_data['date_fin'])
            if form.cleaned_data.get('compte'):
                c = form.cleaned_data['compte']
                queryset = queryset.filter(Q(compte_debit=c) | Q(compte_credit=c))
            if form.cleaned_data.get('statut'):
                queryset = queryset.filter(statut=form.cleaned_data['statut'])
            if form.cleaned_data.get('projet'):
                queryset = queryset.filter(projet=form.cleaned_data['projet'])
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = FiltreEcritureForm(self.request.GET)
        context['can_create'] = is_comptable_or_admin(self.request.user)
        context['can_validate'] = is_dg_or_admin(self.request.user)
        return context

class EcritureComptableCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = EcritureComptable
    form_class = EcritureComptableForm
    template_name = 'finance/ecriture_form.html'
    success_url = reverse_lazy('finance:ecriture_list')

    def test_func(self):
        return is_comptable_or_admin(self.request.user)

    def check_duplicate(self, compte_debit, compte_credit, montant, date):
        return EcritureComptable.objects.filter(
            compte_debit=compte_debit,
            compte_credit=compte_credit,
            montant_dzd=montant,
            date_ecriture=date,
            statut='valide'
        ).exists()

    def form_valid(self, form):
        # Auto reference: ECR-YYYY-XXXX
        year = form.cleaned_data['date_ecriture'].year
        count = EcritureComptable.objects.filter(date_ecriture__year=year).count() + 1
        form.instance.reference = f"ECR-{year}-{count:04d}"
        form.instance.statut = 'brouillon'
        form.instance.created_by = self.request.user

        compte_debit = form.cleaned_data['compte_debit']
        compte_credit = form.cleaned_data['compte_credit']
        montant = form.cleaned_data['montant_dzd']
        date = form.cleaned_data['date_ecriture']

        if self.check_duplicate(compte_debit, compte_credit, montant, date):
            messages.warning(self.request, "Attention: Un doublon potentiel a été détecté pour cette écriture.")
            log_action(user=self.request.user, action='CREATE', module='finance', object_type='EcritureComptable', risk_level='critical', new_val=json.dumps({'doublon_detecte': True}), request=self.request)

        if montant > Decimal('500000'):
            # TODO: Simuler l'envoi email au DG
            messages.info(self.request, "Le montant dépasse 500 000 DZD. Le DG sera notifié (Simulation).")

        response = super().form_valid(form)

        log_action(
            user=self.request.user,
            action='CREATE',
            module='finance',
            object_type='EcritureComptable',
            object_id=str(self.object.pk),
            new_val=json.dumps({'montant': str(montant), 'libelle': self.object.libelle}),
            request=self.request,
            risk_level='high'
        )
        messages.success(self.request, "Écriture comptable brouillon créée avec succès.")
        return response

class EcritureValidateView(LoginRequiredMixin, UserPassesTestMixin, View):
    def test_func(self):
        return is_dg_or_admin(self.request.user)

    def post(self, request, pk):
        ecriture = get_object_or_404(EcritureComptable, pk=pk)
        if ecriture.statut != 'brouillon':
            messages.error(request, "Seules les écritures en brouillon peuvent être validées.")
            return redirect('finance:ecriture_list')

        # Mise à jour des soldes bancaires si applicable
        banque_debit = CompteBancaire.objects.filter(numero_compte=ecriture.compte_debit.numero).first()
        if not banque_debit:
             # Match intitule maybe? Or user links it properly. 
             # On se base sur le fait que le compte comptable de type banque a un intitule proche ou numero specifique.
             # Dans notre modèle, on a pas de FK de CompteComptable vers CompteBancaire.
             # Règle simplifiée : si le compte débiteur appartient à la classe 5 (512x)
             if ecriture.compte_debit.numero.startswith('512'):
                 # On cherche un compte bancaire lié ou on met à jour tous ?
                 # La logique stricte voudrait un lien. On suppose qu'on le trouve par intitule.
                 cb = CompteBancaire.objects.filter(intitule__icontains=ecriture.compte_debit.intitule).first()
                 if cb:
                     cb.solde_dzd += ecriture.montant_dzd
                     cb.save()

        if ecriture.compte_credit.numero.startswith('512'):
            cb = CompteBancaire.objects.filter(intitule__icontains=ecriture.compte_credit.intitule).first()
            if cb:
                cb.solde_dzd -= ecriture.montant_dzd
                cb.save()

        ecriture.statut = 'valide'
        ecriture.save()

        log_action(
            user=request.user,
            action='VALIDATE',
            module='finance',
            object_type='EcritureComptable',
            object_id=str(ecriture.pk),
            new_val=json.dumps({'statut': 'valide'}),
            request=request,
            risk_level='critical'
        )
        messages.success(request, f"L'écriture {ecriture.reference} a été validée.")
        return redirect('finance:ecriture_list')

class GrandLivreView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    template_name = 'finance/grand_livre.html'
    context_object_name = 'mouvements'

    def test_func(self):
        return is_finance_viewer(self.request.user)

    def get_queryset(self):
        # Logique simplifiée pour le Grand Livre
        form = FiltreEcritureForm(self.request.GET)
        if form.is_valid() and form.cleaned_data.get('compte'):
            compte = form.cleaned_data['compte']
            ecritures = EcritureComptable.objects.filter(
                Q(compte_debit=compte) | Q(compte_credit=compte),
                statut='valide'
            ).order_by('date_ecriture')
            
            # Application dates
            if form.cleaned_data.get('date_debut'):
                ecritures = ecritures.filter(date_ecriture__gte=form.cleaned_data['date_debut'])
            if form.cleaned_data.get('date_fin'):
                ecritures = ecritures.filter(date_ecriture__lte=form.cleaned_data['date_fin'])
                
            return ecritures
        return []

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = FiltreEcritureForm(self.request.GET)
        return context

class ExportFinanceExcelView(LoginRequiredMixin, UserPassesTestMixin, View):
    def test_func(self):
        return is_finance_viewer(self.request.user)

    def get(self, request):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Ecritures_Comptables"
        ws.append(['Référence', 'Date', 'Libellé', 'Compte Débit', 'Compte Crédit', 'Montant DZD', 'Statut'])

        ecritures = EcritureComptable.objects.all().order_by('-date_ecriture')
        for e in ecritures:
            ws.append([
                e.reference, 
                e.date_ecriture.strftime('%Y-%m-%d'), 
                e.libelle, 
                e.compte_debit.numero, 
                e.compte_credit.numero, 
                float(e.montant_dzd), 
                e.statut
            ])

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename=ecritures_finance.xlsx'
        wb.save(response)

        log_action(
            user=request.user,
            action='EXPORT',
            module='finance',
            object_type='EcritureComptable',
            request=request,
            risk_level='high'
        )
        return response
