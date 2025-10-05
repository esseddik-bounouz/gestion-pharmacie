from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from config import Config

db = SQLAlchemy()

class Medicament(db.Model):
    __tablename__ = 'medicament'  # Nom explicite de la table
    
    id = db.Column(db.Integer, primary_key=True)
    code_barre = db.Column(db.String(50), unique=True, nullable=False)
    nom = db.Column(db.String(100), nullable=False)
    dci = db.Column(db.String(100))
    categorie = db.Column(db.String(50))
    forme = db.Column(db.String(50))
    dosage = db.Column(db.String(50))
    prix_achat = db.Column(db.Float, nullable=False)
    prix_vente = db.Column(db.Float, nullable=False)
    taux_tva = db.Column(db.Float, default=5.5)
    date_peremption = db.Column(db.Date)
    stock_actuel = db.Column(db.Integer, default=0)
    stock_minimal = db.Column(db.Integer, default=10)
    fournisseur_id = db.Column(db.Integer, db.ForeignKey('fournisseur.id'))
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    
    fournisseur = db.relationship('Fournisseur', backref=db.backref('medicaments', lazy=True))
    
    def __repr__(self):
        return f'<Medicament {self.nom}>'

class Fournisseur(db.Model):
    __tablename__ = 'fournisseur'
    
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    adresse = db.Column(db.String(200))
    telephone = db.Column(db.String(20))
    email = db.Column(db.String(100))
    contact_personne = db.Column(db.String(100))
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Fournisseur {self.nom}>'

class Client(db.Model):
    __tablename__ = 'client'
    
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100))
    adresse = db.Column(db.String(200))
    telephone = db.Column(db.String(20), unique=True)
    email = db.Column(db.String(100))
    date_naissance = db.Column(db.Date)
    mutuelle = db.Column(db.String(100))
    numero_secu = db.Column(db.String(15))
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Client {self.prenom} {self.nom}>'

class Vente(db.Model):
    __tablename__ = 'vente'  # Changé de 'ventes' à 'vente'
    
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), unique=True, nullable=False)
    date_vente = db.Column(db.DateTime, default=datetime.utcnow)
    montant_total = db.Column(db.Float, nullable=False)
    montant_tva = db.Column(db.Float)
    mode_paiement = db.Column(db.String(20))
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    employe_id = db.Column(db.Integer, db.ForeignKey('employe.id'))
    
    client = db.relationship('Client', backref=db.backref('ventes', lazy=True))
    employe = db.relationship('Employe', backref=db.backref('ventes', lazy=True))
    items = db.relationship('LigneVente', backref='vente', lazy=True)
    
    def __repr__(self):
        return f'<Vente {self.numero}>'

class LigneVente(db.Model):
    __tablename__ = 'ligne_vente'
    
    id = db.Column(db.Integer, primary_key=True)
    vente_id = db.Column(db.Integer, db.ForeignKey('vente.id'), nullable=False)  # Changé de 'ventes' à 'vente'
    medicament_id = db.Column(db.Integer, db.ForeignKey('medicament.id'), nullable=False)
    quantite = db.Column(db.Integer, nullable=False)
    prix_unitaire = db.Column(db.Float, nullable=False)
    tva = db.Column(db.Float)
    
    medicament = db.relationship('Medicament', backref=db.backref('lignes_vente', lazy=True))

class Employe(db.Model):
    __tablename__ = 'employe'
    
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    login = db.Column(db.String(50), unique=True, nullable=False)
    mot_de_passe = db.Column(db.String(255), nullable=False)
    telephone = db.Column(db.String(20))
    email = db.Column(db.String(100))
    date_embauche = db.Column(db.Date)
    actif = db.Column(db.Boolean, default=True)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Employe {self.prenom} {self.nom}>'

class Ordonnance(db.Model):
    __tablename__ = 'ordonnance'
    
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    medecin = db.Column(db.String(100))
    date_prescription = db.Column(db.Date)
    date_validation = db.Column(db.Date)
    statut = db.Column(db.String(20), default='en_attente')
    observations = db.Column(db.Text)
    vente_id = db.Column(db.Integer, db.ForeignKey('vente.id'))  # Changé de 'ventes' à 'vente'
    
    client = db.relationship('Client', backref=db.backref('ordonnances', lazy=True))
    vente = db.relationship('Vente', backref=db.backref('ordonnance', uselist=False))
    
    def __repr__(self):
        return f'<Ordonnance {self.id}>'

def init_db(app):
    """Initialise la base de données avec l'application Flask"""
    db.init_app(app)
    with app.app_context():
        db.create_all()