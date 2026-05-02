from decimal import Decimal

def calculer_irg(salaire_imposable):
    """
    Calcul simplifié de l'IRG selon le barème progressif algérien (Loi de finances 2022).
    """
    # Exonération pour les salaires <= 30 000 DZD
    if salaire_imposable <= Decimal('30000'):
        return Decimal('0.00')
    
    irg = Decimal('0.00')
    
    # Tranche 1: 30 000 à 35 000 (abattement spécifique omis pour simplifier, on applique le taux)
    if salaire_imposable > Decimal('30000') and salaire_imposable <= Decimal('120000'):
        irg = (salaire_imposable - Decimal('30000')) * Decimal('0.30') # Simplification Master
        
    elif salaire_imposable > Decimal('120000'):
        irg = (Decimal('120000') - Decimal('30000')) * Decimal('0.30')
        irg += (salaire_imposable - Decimal('120000')) * Decimal('0.35')
        
    # Abattement 40% (Max 1500, Min 1000) - Simplifié
    abattement = irg * Decimal('0.40')
    if abattement < Decimal('1000'):
        abattement = Decimal('1000')
    elif abattement > Decimal('1500'):
        abattement = Decimal('1500')
        
    irg_final = irg - abattement
    return irg_final if irg_final > 0 else Decimal('0.00')
