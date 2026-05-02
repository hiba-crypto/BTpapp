from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from apps.projects.models import Projet
from apps.employees.models import Employe, Poste
from apps.suppliers.models import Fournisseur
from apps.finance.models import EcritureComptable, CompteComptable
from apps.accounts.models import Wilaya

class Command(BaseCommand):
    help = 'Crée des données de démonstration pour la soutenance Master 1'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('--- Début de la génération des données de démonstration ---'))

        # 1. Projets
        wilaya, _ = Wilaya.objects.get_or_create(code='09', nom='Blida')
        
        p1, _ = Projet.objects.get_or_create(reference='PRJ-2026-001', defaults={
            'nom': 'Construction siège APC Biskra',
            'client': 'APC Biskra',
            'montant_marche_ttc_dzd': Decimal('45000000'),
            'date_debut': timezone.now().date() - timedelta(days=60),
            'wilaya': wilaya,
            'statut': 'en_cours'
        })
        p2, _ = Projet.objects.get_or_create(reference='PRJ-2026-002', defaults={
            'nom': 'Réhabilitation route nationale RN3 Blida',
            'client': 'DTP Blida',
            'montant_marche_ttc_dzd': Decimal('120000000'),
            'date_debut': timezone.now().date() - timedelta(days=120),
            'wilaya': wilaya,
            'statut': 'en_cours'
        })
        p3, _ = Projet.objects.get_or_create(reference='PRJ-2026-003', defaults={
            'nom': 'Réalisation 200 logements sociaux Oran',
            'client': 'OPGI Oran',
            'montant_marche_ttc_dzd': Decimal('280000000'),
            'date_debut': timezone.now().date() - timedelta(days=10),
            'wilaya': wilaya,
            'statut': 'en_cours'
        })
        self.stdout.write(self.style.SUCCESS('3 Projets créés.'))

        # 2. Fournisseurs
        Fournisseur.objects.get_or_create(code='F001', defaults={'raison_sociale': 'SARL Bati-Mat Alger', 'type_fournisseur': 'materiaux'})
        Fournisseur.objects.get_or_create(code='F002', defaults={'raison_sociale': 'EURL TransTP Oran', 'type_fournisseur': 'transport'})
        Fournisseur.objects.get_or_create(code='F003', defaults={'raison_sociale': 'SPA Acier Annaba', 'type_fournisseur': 'materiaux'})
        Fournisseur.objects.get_or_create(code='F004', defaults={'raison_sociale': 'SARL Electricité Pro Constantine', 'type_fournisseur': 'sous_traitant'})
        self.stdout.write(self.style.SUCCESS('4 Fournisseurs créés.'))

        # 3. Employés
        poste_ouvrier, _ = Poste.objects.get_or_create(titre='Ouvrier Qualifié', defaults={'categorie': 'Ouvrier', 'coefficient': 1, 'salaire_base_min': 20000, 'salaire_base_max': 40000})
        
        noms = [
            ("Kamel", "Benali"), ("Amina", "Boudokhane"), ("Youcef", "Meziane"),
            ("Fatima Zahra", "Hamdi"), ("Rachid", "Ouali"), ("Nadia", "Cherif"),
            ("Mohamed Amine", "Zidane"), ("Houria", "Belkacem")
        ]
        for i, (prenom, nom) in enumerate(noms):
            Employe.objects.get_or_create(matricule=f'MAT-{202600+i}', defaults={
                'nom': nom, 'prenom': prenom, 'date_naissance': '1990-01-01',
                'wilaya_naissance': wilaya, 'cni': f'123456789{i}', 'type_contrat': 'CDI',
                'date_embauche': '2024-01-01', 'poste': poste_ouvrier, 'wilaya_travail': wilaya,
                'salaire_base_crypt': '45000.00'
            })
        self.stdout.write(self.style.SUCCESS('8 Employés créés.'))

        self.stdout.write(self.style.SUCCESS('--- Génération terminée ✅ ---'))
