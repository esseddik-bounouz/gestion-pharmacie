import random
import string
from datetime import datetime, date

def generate_vente_number(prefix="VNT"):
    """
    Generate a unique sale number with format: PREFIX-YYYYMMDD-XXXXX
    where XXXXX is a random 5-digit number
    """
    timestamp = datetime.now().strftime("%Y%m%d")
    random_suffix = ''.join(random.choices(string.digits, k=5))
    return f"{prefix}-{timestamp}-{random_suffix}"

def calculate_age(birth_date):
    """
    Calculate age from birth date
    """
    if not birth_date:
        return None
    
    today = date.today()
    try:
        # If birth_date is a string, convert it to date object
        if isinstance(birth_date, str):
            birth_date = datetime.strptime(birth_date, "%Y-%m-%d").date()
        
        age = today.year - birth_date.year
        
        # Adjust age if birthday hasn't occurred yet this year
        if (today.month, today.day) < (birth_date.month, birth_date.day):
            age -= 1
            
        return age
    except (ValueError, TypeError):
        return None

# Additional helper functions you might find useful
def format_currency(amount):
    """Format amount as currency"""
    return f"{amount:,.2f} €" if amount is not None else "0.00 €"

def validate_email(email):
    """Simple email validation"""
    if not email or '@' not in email:
        return False
    return True

def generate_random_password(length=12):
    """Generate a random password"""
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(random.choice(chars) for _ in range(length))