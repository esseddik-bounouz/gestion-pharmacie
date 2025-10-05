import os

class Config:
    """Configuration de l'application Pharma Gestion"""
    
    # Clé secrète pour les sessions Flask
    SECRET_KEY = 'votre_cle_secrete_pharma_gestion_2024'
    
    # Configuration MySQL
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'root'
    MYSQL_PASSWORD = 'Pipo50cent@'
    MYSQL_DB = 'gestion_pharmacie'
    MYSQL_PORT = 3307
    
    # Configuration SQLAlchemy
    SQLALCHEMY_DATABASE_URI = f'mysql+mysqlconnector://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Autres configurations
    TEMPLATES_AUTO_RELOAD = True
    DEBUG = True
    
    # Configuration pour les exports
    EXPORT_FOLDER = 'exports'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

class DevelopmentConfig(Config):
    """Configuration pour le développement"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Configuration pour la production"""
    DEBUG = False
    TESTING = False

class TestingConfig(Config):
    """Configuration pour les tests"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

# Configuration par défaut
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}