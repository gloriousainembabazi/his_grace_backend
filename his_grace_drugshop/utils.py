import random
from datetime import datetime

def generate_number(prefix):
    """Generate unique number for prescriptions, credits, etc."""
    timestamp = datetime.now().strftime('%Y%m%d')
    random_num = random.randint(1000, 9999)
    return f"{prefix}-{timestamp}-{random_num}"