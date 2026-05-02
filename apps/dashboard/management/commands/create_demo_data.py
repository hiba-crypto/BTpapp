from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from django.apps import apps

Employe = apps.get_model('employees', 'Employe')
Poste = apps.get_model('employees', 'Poste')
Contrat = apps.get_model('employees', 'Contrat')
Wilaya = apps.get_model('accounts', 'Wilaya')
Client = apps.get_model('projects', 'Client')
Projet = apps.get_model('projects', 'Projet')
SituationTravaux = apps.get_model('projects', 'SituationTravaux')
Fournisseur = apps.get_model('suppliers', 'Fournisseur')
DomaineActivite = apps.get_model('suppliers', 'DomaineActivite')
Engin = apps.get_model('fleet', 'Engin')
TypeEngin = apps.get_model('fleet', 'TypeEngin')
from decimal import Decimal
import datetime

class Command(BaseCommand):
    help = 'Génère des données de démonstration réalistes pour BTP Algeria'

    def handle(self, *args, **options):
        self.stdout.write("Génération des données démo...")
        
        # 1. Wilayas (assume loaded)
        alger = Wilaya.objects.get(code='16')
        blida = Wilaya.objects.get(code='09')
        
        # 2. Postes
        p_ing = Poste.objects.get_or_create(titre="Ingénieur Civil", categorie="Cadre", salaire_base_min=80000, salaire_base_max=150000, coefficient=400)[0]
        p_cond = Poste.objects.get_or_create(titre="Conducteur de Travaux", categorie="Maîtrise", salaire_base_min=65000, salaire_base_max=100000, coefficient=300)[0]
        p_ouv = Poste.objects.get_or_create(titre="Maçon Qualifié", categorie="Exécution", salaire_base_min=45000, salaire_base_max=70000, coefficient=200)[0]

        # 3. Employés
        names = [
            ("Amine", "Berrabah"), ("Yacine", "Hamidi"), ("Kamel", "Meziani"),
            ("Zohra", "Latreche"), ("Noureddine", "Zebboudj"), ("Karim", "Boussaid")
        ]
        employes = []
        for i, (fn, ln) in enumerate(names):
            user = User.objects.get_or_create(username=ln.lower(), email=f"{ln.lower()}@btp.dz")[0]
            emp, created = Employe.objects.get_or_create(
                user=user,
                defaults={
                    'nom': ln, 'prenom': fn,
                    'matricule': f"EMP{202400+i}",
                    'date_naissance': datetime.date(1985 + i, 5, 20),
                    'wilaya_naissance': alger,
                    'commune_naissance': "Alger Centre",
                    'cni': f"1234567890{i}",
                    'num_cnas': f"160000000{i}",
                    'nif_fiscal': f"000000000{i}",
                    'adresse': "Cité des 500 logements, Alger",
                    'telephone': "0550000000",
                    'rib_bancaire': "00100000000000000000",
                    'situation_familiale': "marie" if i % 2 == 0 else "celibataire",
                    'type_contrat': "CDI",
                    'date_embauche': datetime.date(2023, 1, 1),
                    'poste': p_ing if i==0 else p_ouv,
                    'salaire_base_crypt': "85000" if i==0 else "50000",
                    'mode_paiement': "virement_cpa",
                    'wilaya_travail': alger,
                    'statut': "actif"
                }
            )
            employes.append(emp)

        # 4. Clients
        c1 = Client.objects.get_or_create(nom="Direction de l'Urbanisme Alger", type="wilaya", wilaya=alger)[0]
        c2 = Client.objects.get_or_create(nom="APC de Blida", type="commune", wilaya=blida)[0]
        
        # 5. Projets
        prj = Projet.objects.get_or_create(
            reference="PRJ-2024-001",
            intitule="Construction 100 Logements LPL",
            reference_marche="M-2023-45/DUA",
            client=c1,
            type_travaux="batiment",
            wilaya_chantier=alger,
            commune_chantier="Birtouta",
            montant_marche_ht_dzd=Decimal('150000000.00'),
            budget_previsionnel_dzd=Decimal('120000000.00'),
            taux_tva=Decimal('19.00'),
            date_ordre_service=datetime.date(2024, 1, 15),
            delai_execution_jours=540,
            chef_projet=employes[0],
            statut="en_cours"
        )[0]

        # 6. Situations
        SituationTravaux.objects.get_or_create(
            projet=prj, numero=1, mois=2, annee=2024,
            montant_cumul_ht_dzd=Decimal('12000000.00'),
            montant_periode_ht_dzd=Decimal('12000000.00'),
            statut="payee"
        )

        # 7. Fournisseurs
        dom = DomaineActivite.objects.get_or_create(nom="Gros Œuvre")[0]
        f1 = Fournisseur.objects.get_or_create(
            raison_sociale="SARL MATERIAUX DZ",
            forme_juridique="SARL",
            wilaya=alger,
            email="contact@materiaux.dz",
            statut="actif"
        )[0]
        f1.domaines.add(dom)

        # 8. Engins
        t_pelle = TypeEngin.objects.get_or_create(nom="Pelle Hydraulique", consommation_ref_lh=12.5)[0]
        Engin.objects.get_or_create(
            designation="Pelle CAT 320",
            type_engin=t_pelle,
            marque="Caterpillar",
            modele="320D",
            numero_serie="CAT320D-987654",
            annee_fabrication=2021,
            annee_mise_en_service=2022,
            valeur_achat_dzd=Decimal('18500000.00'),
            taux_amortissement_annuel=Decimal('10.00'),
            etat="en_service"
        )

        self.stdout.write(self.style.SUCCESS("Données démo générées avec succès."))
