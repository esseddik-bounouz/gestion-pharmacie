import mysql.connector
from mysql.connector import Error
import random
from datetime import datetime, timedelta

# Configuration MySQL
MYSQL_CONFIG = {
    'host': 'localhost',
    'database': 'gestion_pharmacie',
    'user': 'root',
    'password': 'Pipo50cent@'
}

# Liste de 50 produits pharmaceutiques réalistes
produits = [
    # ANALGÉSIQUES ET ANTIDOULEURS (10 produits)
    {"nom": "Paracétamol 500mg", "code_barre": "3400930528641", "dci": "Paracétamol", "categorie": "medicament", "prix_achat": 1.20, "prix_vente": 2.50, "stock_actuel": 50, "stock_minimal": 10},
    {"nom": "Ibuprofène 400mg", "code_barre": "3400930528658", "dci": "Ibuprofène", "categorie": "medicament", "prix_achat": 1.80, "prix_vente": 3.20, "stock_actuel": 45, "stock_minimal": 8},
    {"nom": "Aspirine 500mg", "code_barre": "3400930528665", "dci": "Acide acétylsalicylique", "categorie": "medicament", "prix_achat": 1.50, "prix_vente": 2.80, "stock_actuel": 60, "stock_minimal": 12},
    {"nom": "Doliprane 1000mg", "code_barre": "3400930528672", "dci": "Paracétamol", "categorie": "medicament", "prix_achat": 2.50, "prix_vente": 4.50, "stock_actuel": 35, "stock_minimal": 8},
    {"nom": "Spasfon Lyoc", "code_barre": "3400930528689", "dci": "Phloroglucinol", "categorie": "medicament", "prix_achat": 3.20, "prix_vente": 6.00, "stock_actuel": 25, "stock_minimal": 5},
    {"nom": "Efferalgan 500mg", "code_barre": "3400930528696", "dci": "Paracétamol", "categorie": "medicament", "prix_achat": 2.80, "prix_vente": 5.20, "stock_actuel": 40, "stock_minimal": 10},
    {"nom": "Advil 400mg", "code_barre": "3400930528702", "dci": "Ibuprofène", "categorie": "medicament", "prix_achat": 2.20, "prix_vente": 4.80, "stock_actuel": 30, "stock_minimal": 6},
    {"nom": "Nurofen 200mg", "code_barre": "3400930528719", "dci": "Ibuprofène", "categorie": "medicament", "prix_achat": 1.90, "prix_vente": 3.90, "stock_actuel": 55, "stock_minimal": 12},
    {"nom": "Dafalgan Caps 500mg", "code_barre": "3400930528726", "dci": "Paracétamol", "categorie": "medicament", "prix_achat": 2.10, "prix_vente": 4.20, "stock_actuel": 42, "stock_minimal": 9},
    {"nom": "Antarène 500mg", "code_barre": "3400930528733", "dci": "Acide acétylsalicylique", "categorie": "medicament", "prix_achat": 1.70, "prix_vente": 3.40, "stock_actuel": 28, "stock_minimal": 7},
    
    # ANTIBIOTIQUES (5 produits)
    {"nom": "Amoxicilline 500mg", "code_barre": "3400930528740", "dci": "Amoxicilline", "categorie": "medicament", "prix_achat": 4.50, "prix_vente": 8.90, "stock_actuel": 22, "stock_minimal": 5},
    {"nom": "Clamoxyl 500mg", "code_barre": "3400930528757", "dci": "Amoxicilline", "categorie": "medicament", "prix_achat": 5.20, "prix_vente": 10.50, "stock_actuel": 18, "stock_minimal": 4},
    {"nom": "Augmentin 1g", "code_barre": "3400930528764", "dci": "Amoxicilline/Acide clavulanique", "categorie": "medicament", "prix_achat": 6.80, "prix_vente": 13.20, "stock_actuel": 15, "stock_minimal": 3},
    {"nom": "Ciflox 500mg", "code_barre": "3400930528771", "dci": "Ciprofloxacine", "categorie": "medicament", "prix_achat": 5.90, "prix_vente": 11.80, "stock_actuel": 12, "stock_minimal": 3},
    {"nom": "Zithromax 500mg", "code_barre": "3400930528788", "dci": "Azithromycine", "categorie": "medicament", "prix_achat": 7.50, "prix_vente": 14.90, "stock_actuel": 10, "stock_minimal": 2},
    
    # GASTRO-ENTÉROLOGIE (5 produits)
    {"nom": "Inexium 20mg", "code_barre": "3400930528795", "dci": "Esoméprazole", "categorie": "medicament", "prix_achat": 8.20, "prix_vente": 16.40, "stock_actuel": 20, "stock_minimal": 4},
    {"nom": "Mopral 20mg", "code_barre": "3400930528801", "dci": "Oméprazole", "categorie": "medicament", "prix_achat": 6.50, "prix_vente": 12.90, "stock_actuel": 25, "stock_minimal": 5},
    {"nom": "Smecta", "code_barre": "3400930528818", "dci": "Diosmectite", "categorie": "medicament", "prix_achat": 3.80, "prix_vente": 7.20, "stock_actuel": 35, "stock_minimal": 8},
    {"nom": "Imodium", "code_barre": "3400930528825", "dci": "Lopéramide", "categorie": "medicament", "prix_achat": 4.20, "prix_vente": 8.40, "stock_actuel": 30, "stock_minimal": 6},
    {"nom": "Gaviscon", "code_barre": "3400930528832", "dci": "Alginate de sodium", "categorie": "medicament", "prix_achat": 3.50, "prix_vente": 6.90, "stock_actuel": 40, "stock_minimal": 10},
    
    # VITAMINES ET COMPLÉMENTS (8 produits)
    {"nom": "Vitamine C 500mg", "code_barre": "3400930528849", "dci": "Acide ascorbique", "categorie": "parapharmacie", "prix_achat": 4.80, "prix_vente": 9.50, "stock_actuel": 45, "stock_minimal": 12},
    {"nom": "Vitamine D3 1000UI", "code_barre": "3400930528856", "dci": "Cholécalciférol", "categorie": "parapharmacie", "prix_achat": 5.20, "prix_vente": 10.20, "stock_actuel": 38, "stock_minimal": 10},
    {"nom": "Magnésium Marin", "code_barre": "3400930528863", "dci": "Magnésium", "categorie": "parapharmacie", "prix_achat": 6.80, "prix_vente": 13.20, "stock_actuel": 32, "stock_minimal": 8},
    {"nom": "Fer Vitamine B9", "code_barre": "3400930528870", "dci": "Fer/Folates", "categorie": "parapharmacie", "prix_achat": 7.50, "prix_vente": 14.80, "stock_actuel": 28, "stock_minimal": 6},
    {"nom": "Multivitamines Adultes", "code_barre": "3400930528887", "dci": "Complexe vitaminique", "categorie": "parapharmacie", "prix_achat": 9.20, "prix_vente": 18.40, "stock_actuel": 22, "stock_minimal": 5},
    {"nom": "Spiruline Bio", "code_barre": "3400930528894", "dci": "Spiruline", "categorie": "parapharmacie", "prix_achat": 12.50, "prix_vente": 24.90, "stock_actuel": 18, "stock_minimal": 4},
    {"nom": "Oméga 3 1000mg", "code_barre": "3400930528900", "dci": "Acides gras oméga-3", "categorie": "parapharmacie", "prix_achat": 8.90, "prix_vente": 17.80, "stock_actuel": 26, "stock_minimal": 6},
    {"nom": "Probiotiques Flore", "code_barre": "3400930528917", "dci": "Probiotiques", "categorie": "parapharmacie", "prix_achat": 11.20, "prix_vente": 22.40, "stock_actuel": 15, "stock_minimal": 3},
    
    # DERMATOLOGIE (6 produits)
    {"nom": "Crème Hydratante Visage", "code_barre": "3400930528924", "dci": "", "categorie": "cosmetique", "prix_achat": 3.80, "prix_vente": 7.50, "stock_actuel": 40, "stock_minimal": 10},
    {"nom": "Bepanthen Pommade", "code_barre": "3400930528931", "dci": "Dexpanthenol", "categorie": "cosmetique", "prix_achat": 4.50, "prix_vente": 8.90, "stock_actuel": 35, "stock_minimal": 8},
    {"nom": "Cicalfate Crème", "code_barre": "3400930528948", "dci": "", "categorie": "cosmetique", "prix_achat": 6.20, "prix_vente": 12.40, "stock_actuel": 28, "stock_minimal": 6},
    {"nom": "Écran Solaire SPF50", "code_barre": "3400930528955", "dci": "", "categorie": "cosmetique", "prix_achat": 8.50, "prix_vente": 16.90, "stock_actuel": 25, "stock_minimal": 5},
    {"nom": "Gel Douche Hydratant", "code_barre": "3400930528962", "dci": "", "categorie": "hygiene", "prix_achat": 2.80, "prix_vente": 5.60, "stock_actuel": 60, "stock_minimal": 15},
    {"nom": "Shampooing Antipelliculaire", "code_barre": "3400930528979", "dci": "", "categorie": "hygiene", "prix_achat": 3.20, "prix_vente": 6.40, "stock_actuel": 45, "stock_minimal": 12},
    
    # ALLERGIE ET RHUME (5 produits)
    {"nom": "Aérius 5mg", "code_barre": "3400930528986", "dci": "Desloratadine", "categorie": "medicament", "prix_achat": 5.80, "prix_vente": 11.60, "stock_actuel": 30, "stock_minimal": 6},
    {"nom": "Zyrtecset 10mg", "code_barre": "3400930528993", "dci": "Cétirizine", "categorie": "medicament", "prix_achat": 4.90, "prix_vente": 9.80, "stock_actuel": 35, "stock_minimal": 8},
    {"nom": "Humex Rhume", "code_barre": "3400930529006", "dci": "Paracétamol/Pseudoéphédrine", "categorie": "medicament", "prix_achat": 3.60, "prix_vente": 7.20, "stock_actuel": 42, "stock_minimal": 10},
    {"nom": "Actifed Rhume", "code_barre": "3400930529013", "dci": "Triprolidine/Pseudoéphédrine", "categorie": "medicament", "prix_achat": 4.20, "prix_vente": 8.40, "stock_actuel": 38, "stock_minimal": 9},
    {"nom": "Dolirhume", "code_barre": "3400930529020", "dci": "Paracétamol/Pseudoéphédrine", "categorie": "medicament", "prix_achat": 3.80, "prix_vente": 7.60, "stock_actuel": 33, "stock_minimal": 7},
    
    # HYGIÈNE BUCCO-DENTAIRE (4 produits)
    {"nom": "Dentifrice Fluor", "code_barre": "3400930529037", "dci": "", "categorie": "hygiene", "prix_achat": 1.80, "prix_vente": 3.60, "stock_actuel": 75, "stock_minimal": 20},
    {"nom": "Brosse à Dents Souple", "code_barre": "3400930529044", "dci": "", "categorie": "hygiene", "prix_achat": 1.20, "prix_vente": 2.40, "stock_actuel": 80, "stock_minimal": 25},
    {"nom": "Bain de Bouche", "code_barre": "3400930529051", "dci": "", "categorie": "hygiene", "prix_achat": 2.50, "prix_vente": 4.90, "stock_actuel": 50, "stock_minimal": 12},
    {"nom": "Fil Dentaire", "code_barre": "3400930529068", "dci": "", "categorie": "hygiene", "prix_achat": 1.50, "prix_vente": 2.90, "stock_actuel": 65, "stock_minimal": 15},
    
    # PREMIERS SECOURS (4 produits)
    {"nom": "Pansements Adhésifs", "code_barre": "3400930529075", "dci": "", "categorie": "parapharmacie", "prix_achat": 2.20, "prix_vente": 4.40, "stock_actuel": 55, "stock_minimal": 15},
    {"nom": "Compresses Stériles", "code_barre": "3400930529082", "dci": "", "categorie": "parapharmacie", "prix_achat": 3.50, "prix_vente": 6.90, "stock_actuel": 40, "stock_minimal": 10},
    {"nom": "Antiseptique Cutané", "code_barre": "3400930529099", "dci": "Chlorhexidine", "categorie": "parapharmacie", "prix_achat": 4.80, "prix_vente": 9.60, "stock_actuel": 32, "stock_minimal": 8},
    {"nom": "Thermomètre Digital", "code_barre": "3400930529105", "dci": "", "categorie": "parapharmacie", "prix_achat": 8.90, "prix_vente": 17.80, "stock_actuel": 18, "stock_minimal": 4},
    
    # MATERIEL MEDICAL (3 produits)
    {"nom": "Masques Chirurgicaux", "code_barre": "3400930529112", "dci": "", "categorie": "parapharmacie", "prix_achat": 0.80, "prix_vente": 1.60, "stock_actuel": 200, "stock_minimal": 50},
    {"nom": "Gants Latex", "code_barre": "3400930529129", "dci": "", "categorie": "parapharmacie", "prix_achat": 1.20, "prix_vente": 2.40, "stock_actuel": 150, "stock_minimal": 30},
    {"nom": "Seringues 10ml", "code_barre": "3400930529136", "dci": "", "categorie": "parapharmacie", "prix_achat": 0.50, "prix_vente": 1.00, "stock_actuel": 180, "stock_minimal": 40}
]

def ajouter_produits():
    """Ajoute les 50 produits dans la base de données"""
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = conn.cursor()
        
        # Vérifier si la table existe
        cursor.execute("SHOW TABLES LIKE 'medicament'")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            print("❌ La table 'medicament' n'existe pas!")
            return
        
        # Compter les produits existants
        cursor.execute("SELECT COUNT(*) FROM medicament")
        count_avant = cursor.fetchone()[0]
        print(f"📊 Produits existants dans la base: {count_avant}")
        
        # Insérer les nouveaux produits
        produits_ajoutes = 0
        for produit in produits:
            try:
                # Vérifier si le produit existe déjà (par code barre)
                cursor.execute("SELECT id FROM medicament WHERE code_barre = %s", (produit['code_barre'],))
                existe = cursor.fetchone()
                
                if not existe:
                    # Insérer le nouveau produit
                    cursor.execute('''
                        INSERT INTO medicament 
                        (code_barre, nom, dci, categorie, prix_achat, prix_vente, 
                         stock_actuel, stock_minimal, taux_tva, date_creation)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                    ''', (
                        produit['code_barre'],
                        produit['nom'],
                        produit['dci'],
                        produit['categorie'],
                        produit['prix_achat'],
                        produit['prix_vente'],
                        produit['stock_actuel'],
                        produit['stock_minimal'],
                        5.5  # TVA par défaut
                    ))
                    produits_ajoutes += 1
                    print(f"✅ Ajouté: {produit['nom']}")
                else:
                    print(f"⚠️  Déjà existant: {produit['nom']}")
                    
            except Error as e:
                print(f"❌ Erreur avec {produit['nom']}: {e}")
                continue
        
        conn.commit()
        
        # Compter les produits après insertion
        cursor.execute("SELECT COUNT(*) FROM medicament")
        count_apres = cursor.fetchone()[0]
        
        print(f"\n🎉 RÉSUMÉ DE L'IMPORTATION:")
        print(f"📦 Produits avant: {count_avant}")
        print(f"📦 Produits après: {count_apres}")
        print(f"🆕 Nouveaux produits ajoutés: {produits_ajoutes}")
        print(f"📈 Total produits dans la base: {count_apres}")
        
        conn.close()
        
    except Error as e:
        print(f"❌ Erreur de connexion à la base de données: {e}")

if __name__ == "__main__":
    print("🚀 Début de l'ajout des 50 produits...")
    ajouter_produits()
    print("\n✅ Opération terminée!")