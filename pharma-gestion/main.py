from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash
from utils.helpers import generate_vente_number, calculate_age
from utils.export import export_ventes_csv, export_stock_excel, generate_vente_pdf
from datetime import datetime, date
import os
import sqlite3

app = Flask(__name__)
app.secret_key = 'votre_cle_secrete_pharma_gestion_2024'
app.config['TEMPLATES_AUTO_RELOAD'] = True

# Configuration MySQL
MYSQL_CONFIG = {
    'host': 'localhost',
    'database': 'gestion_pharmacie',
    'user': 'root',
    'password': 'Pipo50cent@'
}

def get_db_connection():
    """Connexion à la base de données MySQL"""
    try:
        connection = mysql.connector.connect(**MYSQL_CONFIG)
        return connection
    except Error as e:
        print(f"Erreur de connexion à MySQL: {e}")
        return None

def get_db_connection_dict():
    """Connexion à la base de données MySQL avec retour en dictionnaire"""
    try:
        connection = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = connection.cursor(dictionary=True)
        return connection, cursor
    except Error as e:
        print(f"Erreur de connexion à MySQL: {e}")
        return None, None

# Initialisation de la base de données SQLite (pour les users)
def init_sqlite_db():
    conn = sqlite3.connect('pharma.db')
    cursor = conn.cursor()
    
    # Table utilisateurs
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        nom TEXT NOT NULL,
        prenom TEXT NOT NULL,
        role TEXT DEFAULT 'utilisateur',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Vérifier si l'utilisateur admin existe
    cursor.execute('SELECT * FROM users WHERE username = ?', ('admin',))
    admin_exists = cursor.fetchone()
    
    if not admin_exists:
        hashed_password = generate_password_hash('admin123')
        cursor.execute('''
        INSERT INTO users (username, password, nom, prenom, role)
        VALUES (?, ?, ?, ?, ?)
        ''', ('admin', hashed_password, 'Administrateur', 'Systeme', 'admin'))
    
    conn.commit()
    conn.close()

# Route de connexion
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('pharma.db')
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
            user = cursor.fetchone()
            
            if user and check_password_hash(user[2], password):
                session['user_id'] = user[0]
                session['username'] = user[1]
                session['nom_complet'] = f"{user[3]} {user[4]}"
                session['role'] = user[5]
                
                flash('Connexion réussie!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Identifiants incorrects', 'error')
                
        except Exception as e:
            flash(f'Erreur de connexion: {str(e)}', 'error')
        finally:
            conn.close()
    
    return render_template('login.html')

# Route de déconnexion
@app.route('/logout')
def logout():
    session.clear()
    flash('Vous avez été déconnecté avec succès', 'info')
    return redirect(url_for('login'))

# Tableau de bord - UNE SEULE DÉFINITION
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if conn is None:
        flash('Erreur de connexion à la base de données', 'error')
        return render_template('dashboard.html', stats={}, ventes_recentes=[], stocks_critiques=[])
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # 1. VENTES DU JOUR
        cursor.execute('SELECT COUNT(*) as count FROM vente WHERE DATE(date_vente) = CURDATE()')
        ventes_du_jour = cursor.fetchone()['count']
        
        # 2. CHIFFRE D'AFFAIRES DU JOUR (somme de tous les montants des ventes du jour)
        cursor.execute('SELECT SUM(montant_total) as total FROM vente WHERE DATE(date_vente) = CURDATE()')
        result_ca = cursor.fetchone()
        ca_du_jour = result_ca['total'] if result_ca['total'] is not None else 0.0
        
        # 3. TOTAL DES MÉDICAMENTS
        cursor.execute('SELECT COUNT(*) as count FROM medicament')
        total_medicaments = cursor.fetchone()['count']
        
        # 4. MÉDICAMENTS EN RUPTURE DE STOCK (stock_actuel <= stock_minimal)
        cursor.execute('SELECT COUNT(*) as count FROM medicament WHERE stock_actuel <= stock_minimal')
        ruptures_stock = cursor.fetchone()['count']
        
        # 5. TOTAL CLIENTS
        cursor.execute('SELECT COUNT(*) as count FROM client')
        total_clients = cursor.fetchone()['count']
        
        # 6. DERNIÈRES VENTES (5 dernières)
        cursor.execute('''
            SELECT v.id, v.numero, v.date_vente, v.montant_total, 
                   CONCAT(COALESCE(c.prenom, ''), ' ', COALESCE(c.nom, 'Anonyme')) as client_nom
            FROM vente v 
            LEFT JOIN client c ON v.client_id = c.id 
            ORDER BY v.date_vente DESC 
            LIMIT 5
        ''')
        ventes_recentes = cursor.fetchall()
        
        # 7. STOCKS CRITIQUES
        cursor.execute('''
            SELECT nom, stock_actuel, stock_minimal 
            FROM medicament 
            WHERE stock_actuel <= stock_minimal 
            ORDER BY stock_actuel ASC 
            LIMIT 5
        ''')
        stocks_critiques = cursor.fetchall()
        
        conn.close()
        
        # Créer l'objet stats attendu par le template
        stats = {
            'total_produits': total_medicaments,
            'total_ventes': ventes_du_jour,
            'total_clients': total_clients,
            'produits_critiques': ruptures_stock,
            'ca_du_jour': ca_du_jour
        }
        
        return render_template('dashboard.html',
                             stats=stats,
                             ventes_recentes=ventes_recentes,
                             stocks_critiques=stocks_critiques)
                             
    except Error as e:
        print(f"Erreur SQL dashboard: {e}")
        flash(f'Erreur de base de données: {e}', 'error')
        return render_template('dashboard.html', stats={}, ventes_recentes=[], stocks_critiques=[])
    
# Route pour voir les ventes du jour en détail
@app.route('/debug/ventes-du-jour')
def debug_ventes_du_jour():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if conn is None:
        return "Erreur de connexion DB"
    
    cursor = conn.cursor(dictionary=True)
    
    # Ventes du jour avec détails
    cursor.execute('''
        SELECT * FROM vente 
        WHERE DATE(date_vente) = CURDATE() 
        ORDER BY date_vente DESC
    ''')
    ventes = cursor.fetchall()
    
    # Total du jour
    cursor.execute('SELECT SUM(montant_total) as total FROM vente WHERE DATE(date_vente) = CURDATE()')
    total = cursor.fetchone()
    
    conn.close()
    
    result = f"<h1>Ventes du jour - Total: {total['total'] if total['total'] else 0} €</h1>"
    for vente in ventes:
        result += f"""
        <p>
            <strong>N°:</strong> {vente['numero']} | 
            <strong>Montant:</strong> {vente['montant_total']} € | 
            <strong>Date:</strong> {vente['date_vente']} | 
            <strong>Client ID:</strong> {vente['client_id']}
        </p>
        """
    
    return result

# Gestion des produits
@app.route('/produits')
def produits():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if conn is None:
        flash('Erreur de connexion à la base de données', 'error')
        return render_template('produits.html', produits=[])
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM medicament ORDER BY nom')
        produits = cursor.fetchall()
        conn.close()
        
        return render_template('produits.html', produits=produits)
    except Error as e:
        print(f"Erreur SQL: {e}")
        flash(f'Erreur de base de données: {e}', 'error')
        return render_template('produits.html', produits=[])

# Gestion du stock
@app.route('/stock')
def stock():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if conn is None:
        flash('Erreur de connexion à la base de données', 'error')
        return render_template('stock.html', stock=[], stats={})
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM medicament ORDER BY stock_actuel ASC')
        stock = cursor.fetchall()
        
        # Statistiques
        cursor.execute('SELECT COUNT(*) as count FROM medicament WHERE stock_actuel <= stock_minimal')
        critiques = cursor.fetchone()['count']
        
        cursor.execute('''
            SELECT COUNT(*) as count FROM medicament 
            WHERE stock_actuel > stock_minimal AND stock_actuel <= stock_minimal * 2
        ''')
        faibles = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM medicament WHERE stock_actuel > stock_minimal * 2')
        normaux = cursor.fetchone()['count']
        
        total = critiques + faibles + normaux
        pourcentage_critique = (critiques / total * 100) if total > 0 else 0
        pourcentage_faible = (faibles / total * 100) if total > 0 else 0
        pourcentage_normal = (normaux / total * 100) if total > 0 else 0
        
        conn.close()
        
        return render_template('stock.html', 
                             stock=stock,
                             stats={
                                 'critiques': critiques,
                                 'faibles': faibles,
                                 'normaux': normaux,
                                 'pourcentage_critique': pourcentage_critique,
                                 'pourcentage_faible': pourcentage_faible,
                                 'pourcentage_normal': pourcentage_normal
                             })
    except Error as e:
        print(f"Erreur SQL: {e}")
        flash(f'Erreur de base de données: {e}', 'error')
        return render_template('stock.html', stock=[], stats={})




# Gestion des ventes
@app.route('/ventes')
def ventes():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if conn is None:
        flash('Erreur de connexion à la base de données', 'error')
        return render_template('ventes.html', ventes=[], stats={}, clients=[])
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Récupérer les ventes avec les informations des clients
        cursor.execute('''
            SELECT v.*, CONCAT(c.prenom, " ", c.nom) as client_nom
            FROM vente v 
            LEFT JOIN client c ON v.client_id = c.id 
            ORDER BY v.date_vente DESC
        ''')
        ventes = cursor.fetchall()
        
        # Récupérer les clients pour le formulaire
        cursor.execute('SELECT id, nom, prenom FROM client ORDER BY nom, prenom')
        clients = cursor.fetchall()
        
        conn.close()
        
        return render_template('ventes.html', ventes=ventes, clients=clients, stats={})
    except Error as e:
        print(f"Erreur SQL: {e}")
        flash(f'Erreur de base de données: {e}', 'error')
        return render_template('ventes.html', ventes=[], clients=[], stats={})
# API pour la recherche de produits
@app.route('/api/search-products')
def api_search_products():
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    query = request.args.get('q', '')
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Erreur de connexion'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('''
            SELECT * FROM medicament 
            WHERE nom LIKE %s OR code_barre LIKE %s OR dci LIKE %s
            ORDER BY nom LIMIT 10
        ''', (f'%{query}%', f'%{query}%', f'%{query}%'))
        products = cursor.fetchall()
        conn.close()
        
        return jsonify(products)
    except Error as e:
        return jsonify({'error': str(e)}), 500

# API pour obtenir un produit spécifique
@app.route('/api/get-product/<int:product_id>')
def api_get_product(product_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Erreur de connexion'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM medicament WHERE id = %s', (product_id,))
        product = cursor.fetchone()
        conn.close()
        
        if product:
            return jsonify(product)
        else:
            return jsonify({'error': 'Produit non trouvé'}), 404
    except Error as e:
        return jsonify({'error': str(e)}), 500

# API pour créer une vente
@app.route('/api/create-sale', methods=['POST'])
def api_create_sale():
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    data = request.get_json()
    print("Données reçues pour la vente:", data)  # Debug
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Erreur de connexion à la base de données'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Générer un numéro de vente correct
        from datetime import datetime
        cursor.execute('SELECT COUNT(*) as count FROM vente WHERE DATE(date_vente) = CURDATE()')
        count_result = cursor.fetchone()
        today_count = count_result['count']
        
        vente_number = f"VNT-{datetime.now().strftime('%Y%m%d')}-{today_count + 1:04d}"
        
        # Utiliser l'ID de l'utilisateur connecté comme employe_id
        employe_id = session.get('user_id', 1)
        
        # Créer la vente
        cursor.execute('''
            INSERT INTO vente (numero, date_vente, montant_total, mode_paiement, client_id, employe_id)
            VALUES (%s, NOW(), %s, %s, %s, %s)
        ''', (vente_number, data['total'], data['payment_method'], data.get('client_id'), employe_id))
        
        vente_id = cursor.lastrowid
        print(f"Vente créée avec ID: {vente_id}")  # Debug
        
        # Ajouter les lignes de vente et mettre à jour le stock
        for item in data['items']:
            print(f"Traitement de l'article: {item}")  # Debug
            
            # Vérifier le stock disponible
            cursor.execute('SELECT stock_actuel, nom FROM medicament WHERE id = %s', (item['id'],))
            product = cursor.fetchone()
            
            if not product:
                conn.rollback()
                return jsonify({'success': False, 'message': f'Produit non trouvé: ID {item["id"]}'}), 400
            
            current_stock = product['stock_actuel']
            product_name = product['nom']
            
            if current_stock < item['quantity']:
                conn.rollback()
                return jsonify({'success': False, 'message': f'Stock insuffisant pour {product_name}. Stock disponible: {current_stock}'}), 400
            
            # Calculer la TVA
            tva_amount = item['prix_vente'] * item['quantity'] * 0.055  # TVA 5.5%
            
            # Ajouter la ligne de vente
            cursor.execute('''
                INSERT INTO ligne_vente (vente_id, medicament_id, quantite, prix_unitaire, tva)
                VALUES (%s, %s, %s, %s, %s)
            ''', (vente_id, item['id'], item['quantity'], item['prix_vente'], tva_amount))
            
            print(f"Ligne vente ajoutée pour {product_name}")  # Debug
            
            # Mettre à jour le stock
            cursor.execute('''
                UPDATE medicament 
                SET stock_actuel = stock_actuel - %s 
                WHERE id = %s
            ''', (item['quantity'], item['id']))
            
            print(f"Stock mis à jour pour {product_name}")  # Debug
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'vente_id': vente_id, 
            'numero': vente_number,
            'message': 'Vente enregistrée avec succès'
        })
        
    except Error as e:
        print(f"Erreur lors de la création de la vente: {e}")  # Debug
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'Erreur base de données: {str(e)}'}), 500
    

# API pour créer un produit
@app.route('/api/create-product', methods=['POST'])
def api_create_product():
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    data = request.get_json()
    print("Données reçues pour le produit:", data)
    
    # Validation des données
    if not data.get('code_barre') or not data.get('nom'):
        return jsonify({'success': False, 'message': 'Le code barre et le nom sont obligatoires'}), 400
    
    if not data.get('prix_achat') or float(data.get('prix_achat', 0)) <= 0:
        return jsonify({'success': False, 'message': 'Le prix d\'achat doit être supérieur à 0'}), 400
    
    if not data.get('prix_vente') or float(data.get('prix_vente', 0)) <= 0:
        return jsonify({'success': False, 'message': 'Le prix de vente doit être supérieur à 0'}), 400
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Erreur de connexion à la base de données'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Vérifier si le code barre existe déjà
        cursor.execute('SELECT id FROM medicament WHERE code_barre = %s', (data['code_barre'],))
        existing_product = cursor.fetchone()
        
        if existing_product:
            return jsonify({'success': False, 'message': 'Un produit avec ce code barre existe déjà'}), 400
        
        # Insérer le nouveau produit
        cursor.execute('''
            INSERT INTO medicament (
                code_barre, nom, dci, categorie, prix_achat, prix_vente, 
                taux_tva, stock_actuel, stock_minimal, date_creation
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
        ''', (
            data['code_barre'],
            data['nom'],
            data.get('dci', ''),
            data.get('categorie', ''),
            float(data['prix_achat']),
            float(data['prix_vente']),
            float(data.get('taux_tva', 5.5)),
            int(data.get('stock_actuel', 0)),
            int(data.get('stock_minimal', 10))
        ))
        
        conn.commit()
        product_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'success': True, 
            'product_id': product_id,
            'message': 'Produit ajouté avec succès'
        })
        
    except Error as e:
        print(f"Erreur lors de la création du produit: {e}")
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'Erreur base de données: {str(e)}'}), 500
    
# API pour supprimer un produit
@app.route('/api/delete-product/<int:product_id>', methods=['DELETE'])
def api_delete_product(product_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Erreur de connexion à la base de données'}), 500
    
    try:
        cursor = conn.cursor()
        
        # Vérifier si le produit existe
        cursor.execute('SELECT id FROM medicament WHERE id = %s', (product_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'Produit non trouvé'}), 404
        
        # Supprimer le produit
        cursor.execute('DELETE FROM medicament WHERE id = %s', (product_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Produit supprimé avec succès'})
        
    except Error as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'Erreur: {str(e)}'}), 500

# API pour ajuster le stock
@app.route('/api/adjust-stock', methods=['POST'])
def api_adjust_stock():
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    data = request.get_json()
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Erreur de connexion à la base de données'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Récupérer le stock actuel
        cursor.execute('SELECT stock_actuel, nom FROM medicament WHERE id = %s', (data['product_id'],))
        product = cursor.fetchone()
        
        if not product:
            return jsonify({'success': False, 'message': 'Produit non trouvé'}), 404
        
        new_stock = product['stock_actuel']
        
        # Appliquer l'ajustement
        if data['type'] == 'add':
            new_stock += data['quantity']
        elif data['type'] == 'remove':
            new_stock -= data['quantity']
        elif data['type'] == 'set':
            new_stock = data['quantity']
        
        # Vérifier que le stock n'est pas négatif
        if new_stock < 0:
            return jsonify({'success': False, 'message': 'Le stock ne peut pas être négatif'}), 400
        
        # Mettre à jour le stock
        cursor.execute('UPDATE medicament SET stock_actuel = %s WHERE id = %s', 
                      (new_stock, data['product_id']))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Stock ajusté avec succès'})
        
    except Error as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'Erreur: {str(e)}'}), 500

# API pour les retours de produits
@app.route('/api/process-return', methods=['POST'])
def api_process_return():
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    data = request.get_json()
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Erreur de connexion à la base de données'}), 500
    
    try:
        cursor = conn.cursor()
        
        # Pour chaque produit retourné, augmenter le stock
        for product in data['products']:
            cursor.execute('''
                UPDATE medicament 
                SET stock_actuel = stock_actuel + %s 
                WHERE id = %s
            ''', (product['quantity'], product['id']))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Retour traité avec succès'})
        
    except Error as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'Erreur: {str(e)}'}), 500

# API pour créer un client
@app.route('/api/create-client', methods=['POST'])
def api_create_client():
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    data = request.get_json()
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Erreur de connexion'}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO client (nom, prenom, telephone, date_creation)
            VALUES (%s, %s, %s, NOW())
        ''', (data['nom'], data['prenom'], data.get('telephone')))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'client_id': cursor.lastrowid})
        
    except Error as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': str(e)}), 500

# Gestion des clients
@app.route('/clients')
def clients():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if conn is None:
        flash('Erreur de connexion à la base de données', 'error')
        return render_template('clients.html', clients=[])
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM client ORDER BY nom, prenom')
        clients = cursor.fetchall()
        conn.close()
        
        return render_template('clients.html', clients=clients)
    except Error as e:
        print(f"Erreur SQL: {e}")
        flash(f'Erreur de base de données: {e}', 'error')
        return render_template('clients.html', clients=[])

# Fournisseurs
@app.route('/fournisseurs')
def fournisseurs():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if conn is None:
        flash('Erreur de connexion à la base de données', 'error')
        return render_template('fournisseurs.html', fournisseurs=[])
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM fournisseur ORDER BY nom')
        fournisseurs = cursor.fetchall()
        conn.close()
        
        return render_template('fournisseurs.html', fournisseurs=fournisseurs)
    except Error as e:
        print(f"Erreur SQL: {e}")
        flash(f'Erreur de base de données: {e}', 'error')
        return render_template('fournisseurs.html', fournisseurs=[])

# Rapports
@app.route('/rapports')
def rapports():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('rapports.html')

# Route pour générer les rapports
@app.route('/api/generate-report', methods=['POST'])
def api_generate_report():
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    data = request.get_json()
    report_type = data.get('type_rapport')
    periode = data.get('periode')
    format_type = data.get('format', 'html')
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Erreur de connexion à la base de données'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Définir la période
        date_debut, date_fin = get_date_range(periode, data.get('date_debut'), data.get('date_fin'))
        
        if report_type == 'ventes':
            report_data = generate_ventes_report(cursor, date_debut, date_fin)
        elif report_type == 'stock':
            report_data = generate_stock_report(cursor)
        elif report_type == 'clients':
            report_data = generate_clients_report(cursor, date_debut, date_fin)
        elif report_type == 'produits':
            report_data = generate_produits_report(cursor, date_debut, date_fin)
        else:
            return jsonify({'success': False, 'message': 'Type de rapport non supporté'}), 400
        
        conn.close()
        
        # Générer le fichier selon le format
        if format_type == 'excel':
            filename = export_report_excel(report_data, report_type, date_debut, date_fin)
        elif format_type == 'pdf':
            filename = export_report_pdf(report_data, report_type, date_debut, date_fin)
        elif format_type == 'csv':
            filename = export_report_csv(report_data, report_type, date_debut, date_fin)
        else:  # html
            return render_template('rapport_template.html', 
                                 report_data=report_data, 
                                 report_type=report_type,
                                 date_debut=date_debut,
                                 date_fin=date_fin)
        
        return jsonify({
            'success': True, 
            'message': 'Rapport généré avec succès',
            'filename': filename,
            'download_url': f'/download/{filename}'
        })
        
    except Error as e:
        print(f"Erreur génération rapport: {e}")
        conn.close()
        return jsonify({'success': False, 'message': f'Erreur: {str(e)}'}), 500

# Fonctions pour générer les rapports
def get_date_range(periode, date_debut=None, date_fin=None):
    from datetime import datetime, timedelta
    
    today = datetime.now().date()
    
    if periode == 'today':
        return today, today
    elif periode == 'week':
        return today - timedelta(days=today.weekday()), today
    elif periode == 'month':
        return today.replace(day=1), today
    elif periode == 'year':
        return today.replace(month=1, day=1), today
    elif periode == 'custom' and date_debut and date_fin:
        return datetime.strptime(date_debut, '%Y-%m-%d').date(), datetime.strptime(date_fin, '%Y-%m-%d').date()
    else:
        return today - timedelta(days=30), today  # 30 derniers jours par défaut

def generate_ventes_report(cursor, date_debut, date_fin):
    # Rapport des ventes
    cursor.execute('''
        SELECT 
            COUNT(*) as total_ventes,
            SUM(montant_total) as chiffre_affaire,
            AVG(montant_total) as panier_moyen,
            MIN(montant_total) as vente_min,
            MAX(montant_total) as vente_max
        FROM vente 
        WHERE DATE(date_vente) BETWEEN %s AND %s
    ''', (date_debut, date_fin))
    resume = cursor.fetchone()
    
    # Ventes par jour
    cursor.execute('''
        SELECT 
            DATE(date_vente) as date,
            COUNT(*) as nb_ventes,
            SUM(montant_total) as total_jour,
            AVG(montant_total) as moyenne_jour
        FROM vente 
        WHERE DATE(date_vente) BETWEEN %s AND %s
        GROUP BY DATE(date_vente)
        ORDER BY date DESC
    ''', (date_debut, date_fin))
    ventes_par_jour = cursor.fetchall()
    
    # Produits les plus vendus
    cursor.execute('''
        SELECT 
            m.nom,
            m.code_barre,
            SUM(lv.quantite) as total_vendu,
            SUM(lv.quantite * lv.prix_unitaire) as chiffre_affaire_produit
        FROM ligne_vente lv
        JOIN medicament m ON lv.medicament_id = m.id
        JOIN vente v ON lv.vente_id = v.id
        WHERE DATE(v.date_vente) BETWEEN %s AND %s
        GROUP BY m.id, m.nom, m.code_barre
        ORDER BY total_vendu DESC
        LIMIT 10
    ''', (date_debut, date_fin))
    produits_populaires = cursor.fetchall()
    
    return {
        'type': 'ventes',
        'periode': {'debut': date_debut, 'fin': date_fin},
        'resume': resume,
        'ventes_par_jour': ventes_par_jour,
        'produits_populaires': produits_populaires
    }

def generate_stock_report(cursor):
    # État du stock
    cursor.execute('''
        SELECT 
            COUNT(*) as total_produits,
            SUM(stock_actuel) as total_stock,
            SUM(prix_achat * stock_actuel) as valeur_stock_achat,
            SUM(prix_vente * stock_actuel) as valeur_stock_vente
        FROM medicament
    ''')
    resume_stock = cursor.fetchone()
    
    # Stocks critiques
    cursor.execute('''
        SELECT 
            nom,
            code_barre,
            categorie,
            stock_actuel,
            stock_minimal,
            prix_achat,
            prix_vente,
            (stock_actuel <= stock_minimal) as est_critique
        FROM medicament
        ORDER BY est_critique DESC, stock_actuel ASC
    ''')
    etat_stock = cursor.fetchall()
    
    # Stock par catégorie
    cursor.execute('''
        SELECT 
            COALESCE(categorie, 'Non catégorisé') as categorie,
            COUNT(*) as nb_produits,
            SUM(stock_actuel) as total_stock,
            SUM(prix_achat * stock_actuel) as valeur_achat
        FROM medicament
        GROUP BY categorie
        ORDER BY nb_produits DESC
    ''')
    stock_par_categorie = cursor.fetchall()
    
    return {
        'type': 'stock',
        'resume': resume_stock,
        'etat_stock': etat_stock,
        'stock_par_categorie': stock_par_categorie
    }

def generate_clients_report(cursor, date_debut, date_fin):
    # Clients fidèles
    cursor.execute('''
        SELECT 
            c.id,
            CONCAT(c.prenom, ' ', c.nom) as nom_complet,
            COUNT(v.id) as nb_achats,
            SUM(v.montant_total) as total_depense,
            MAX(v.date_vente) as dernier_achat
        FROM client c
        LEFT JOIN vente v ON c.id = v.client_id AND DATE(v.date_vente) BETWEEN %s AND %s
        GROUP BY c.id, c.nom, c.prenom
        HAVING nb_achats > 0
        ORDER BY total_depense DESC
        LIMIT 20
    ''', (date_debut, date_fin))
    clients_fideles = cursor.fetchall()
    
    # Nouveaux clients
    cursor.execute('''
        SELECT 
            COUNT(*) as nouveaux_clients
        FROM client 
        WHERE DATE(date_creation) BETWEEN %s AND %s
    ''', (date_debut, date_fin))
    nouveaux_clients = cursor.fetchone()
    
    return {
        'type': 'clients',
        'periode': {'debut': date_debut, 'fin': date_fin},
        'clients_fideles': clients_fideles,
        'nouveaux_clients': nouveaux_clients
    }

def generate_produits_report(cursor, date_debut, date_fin):
    # Produits les plus rentables
    cursor.execute('''
        SELECT 
            m.nom,
            m.code_barre,
            m.categorie,
            SUM(lv.quantite) as quantite_vendue,
            SUM(lv.quantite * lv.prix_unitaire) as chiffre_affaire,
            AVG(lv.prix_unitaire) as prix_moyen,
            m.prix_achat,
            SUM(lv.quantite * (lv.prix_unitaire - m.prix_achat)) as marge_totale
        FROM ligne_vente lv
        JOIN medicament m ON lv.medicament_id = m.id
        JOIN vente v ON lv.vente_id = v.id
        WHERE DATE(v.date_vente) BETWEEN %s AND %s
        GROUP BY m.id, m.nom, m.code_barre, m.categorie, m.prix_achat
        ORDER BY marge_totale DESC
        LIMIT 15
    ''', (date_debut, date_fin))
    produits_rentables = cursor.fetchall()
    
    return {
        'type': 'produits',
        'periode': {'debut': date_debut, 'fin': date_fin},
        'produits_rentables': produits_rentables
    }

# Fonctions d'export
def export_report_excel(report_data, report_type, date_debut, date_fin):
    import pandas as pd
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"rapport_{report_type}_{timestamp}.xlsx"
    
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        if report_type == 'ventes':
            # Feuille résumé
            df_resume = pd.DataFrame([report_data['resume']])
            df_resume.to_excel(writer, sheet_name='Résumé', index=False)
            
            # Feuille ventes par jour
            df_ventes_jour = pd.DataFrame(report_data['ventes_par_jour'])
            df_ventes_jour.to_excel(writer, sheet_name='Ventes par jour', index=False)
            
            # Feuille produits populaires
            df_produits = pd.DataFrame(report_data['produits_populaires'])
            df_produits.to_excel(writer, sheet_name='Produits populaires', index=False)
            
        elif report_type == 'stock':
            df_stock = pd.DataFrame(report_data['etat_stock'])
            df_stock.to_excel(writer, sheet_name='État du stock', index=False)
            
            df_categories = pd.DataFrame(report_data['stock_par_categorie'])
            df_categories.to_excel(writer, sheet_name='Stock par catégorie', index=False)
    
    return filename

def export_report_csv(report_data, report_type, date_debut, date_fin):
    import pandas as pd
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"rapport_{report_type}_{timestamp}.csv"
    
    if report_type == 'ventes':
        df = pd.DataFrame(report_data['ventes_par_jour'])
    elif report_type == 'stock':
        df = pd.DataFrame(report_data['etat_stock'])
    
    df.to_csv(filename, index=False, encoding='utf-8')
    return filename

def export_report_pdf(report_data, report_type, date_debut, date_fin):
    # Implémentation PDF simplifiée
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"rapport_{report_type}_{timestamp}.pdf"
    
    # Pour une implémentation PDF complète, utilisez reportlab
    # Cette fonction est un placeholder
    with open(filename, 'w') as f:
        f.write(f"Rapport {report_type}\n")
        f.write(f"Période: {date_debut} à {date_fin}\n")
        f.write("Généré le: " + datetime.now().strftime("%d/%m/%Y %H:%M") + "\n")
    
    return filename

# Route pour télécharger les fichiers
@app.route('/download/<filename>')
def download_file(filename):
    return send_file(filename, as_attachment=True)

# API pour les données du dashboard (utilisée par les rapports)
@app.route('/dashboard-data')
def dashboard_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Non autorisé'}), 401
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Erreur de connexion'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Ventes du jour
        cursor.execute('SELECT COUNT(*) as count FROM vente WHERE DATE(date_vente) = CURDATE()')
        ventes_du_jour = cursor.fetchone()['count']
        
        # CA du jour
        cursor.execute('SELECT SUM(montant_total) as total FROM vente WHERE DATE(date_vente) = CURDATE()')
        result_ca = cursor.fetchone()
        ca_du_jour = result_ca['total'] if result_ca['total'] else 0
        
        # Stocks critiques
        cursor.execute('SELECT COUNT(*) as count FROM medicament WHERE stock_actuel <= stock_minimal')
        ruptures_stock = cursor.fetchone()['count']
        
        # Total produits
        cursor.execute('SELECT COUNT(*) as count FROM medicament')
        total_produits = cursor.fetchone()['count']
        
        conn.close()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_ventes': ventes_du_jour,
                'ca_du_jour': float(ca_du_jour),
                'produits_critiques': ruptures_stock,
                'total_produits': total_produits
            }
        })
        
    except Error as e:
        conn.close()
        return jsonify({'success': False, 'message': str(e)}), 500

# Paramètres
@app.route('/settings')
def settings():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('settings.html')

if __name__ == '__main__':
    init_sqlite_db()  # Initialiser la base SQLite pour les utilisateurs
    app.run(host='127.0.0.1', port=5000, debug=True)