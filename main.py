# main.py - Complete Academic AI System for Ghana Universities
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import json
import secrets
import uvicorn

app = FastAPI(title="Akademic AI - Ghana University System")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ CONFIGURATION ============
MOMO_NUMBER = "0595921215"
MOMO_NAME = "Akademic AI"
FREE_TRIAL_DAYS = 5
PRICE_GHS = 20

# UCC Grade Points (Ghana Standard)
UCC_GRADE_POINTS = {
    "A": 4.0,
    "B+": 3.5,
    "B": 3.0,
    "C+": 2.5,
    "C": 2.0,
    "D+": 1.5,
    "D": 1.0,
    "E": 0
}

# ============ DATA MODELS ============

class RegisterRequest(BaseModel):
    name: str
    email: str
    phone: str
    university: str
    department: str
    level: int

class MomoPaymentRequest(BaseModel):
    user_id: str
    phone: str
    network: str

class UCCGradeInput(BaseModel):
    course_code: str
    course_name: str
    credits: float
    grade: str
    semester: str
    year: int

class KNUSTGradeInput(BaseModel):
    course_code: str
    course_name: str
    credits: float
    score: float
    semester: str
    year: int

class Question(BaseModel):
    text: str
    subject: str
    level: int
    university: str
    user_id: Optional[str] = None

# ============ DATABASE ============

class Database:
    def __init__(self):
        self.users: Dict = {}
        self.ucc_grades: Dict = {}
        self.knust_grades: Dict = {}
        self.pending_payments: Dict = {}
        self.load_data()
    
    def load_data(self):
        try:
            with open('database.json', 'r') as f:
                data = json.load(f)
                self.users = data.get('users', {})
                self.ucc_grades = data.get('ucc_grades', {})
                self.knust_grades = data.get('knust_grades', {})
        except FileNotFoundError:
            # Create a demo user
            demo_id = "DEMO_UCC_001"
            self.users[demo_id] = {
                "id": demo_id,
                "name": "Demo Student",
                "email": "demo@ucc.edu.gh",
                "phone": "0551234567",
                "university": "UCC",
                "department": "Computer Science",
                "level": 200,
                "subscription": "active",
                "subscription_expiry": (datetime.now() + timedelta(days=30)).isoformat(),
                "created_at": datetime.now().isoformat()
            }
            self.save()
    
    def save(self):
        with open('database.json', 'w') as f:
            json.dump({
                "users": self.users,
                "ucc_grades": self.ucc_grades,
                "knust_grades": self.knust_grades
            }, f, indent=2)
    
    def create_user(self, user_data):
        user_id = f"AKD_{secrets.token_hex(6).upper()}"
        trial_expiry = datetime.now() + timedelta(days=FREE_TRIAL_DAYS)
        
        self.users[user_id] = {
            "id": user_id,
            **user_data,
            "subscription": "trial",
            "subscription_expiry": trial_expiry.isoformat(),
            "created_at": datetime.now().isoformat()
        }
        self.save()
        return user_id
    
    def activate_subscription(self, user_id, payment_ref):
        if user_id not in self.users:
            return False
        expiry = datetime.now() + timedelta(days=30)
        self.users[user_id]["subscription"] = "active"
        self.users[user_id]["subscription_expiry"] = expiry.isoformat()
        self.users[user_id]["last_payment"] = payment_ref
        self.save()
        return True
    
    def check_access(self, user_id):
        if user_id not in self.users:
            return False
        user = self.users[user_id]
        if user["subscription"] == "active":
            expiry = datetime.fromisoformat(user["subscription_expiry"])
            if expiry < datetime.now():
                user["subscription"] = "expired"
                self.save()
                return False
            return True
        if user["subscription"] == "trial":
            expiry = datetime.fromisoformat(user["subscription_expiry"])
            if expiry < datetime.now():
                user["subscription"] = "expired"
                self.save()
                return False
            return True
        return False
    
    def get_user(self, user_id):
        return self.users.get(user_id)
    
    def add_ucc_grade(self, user_id, grade_data):
        if user_id not in self.ucc_grades:
            self.ucc_grades[user_id] = []
        self.ucc_grades[user_id].append(grade_data)
        self.save()
    
    def add_knust_grade(self, user_id, grade_data):
        if user_id not in self.knust_grades:
            self.knust_grades[user_id] = []
        self.knust_grades[user_id].append(grade_data)
        self.save()
    
    def get_ucc_grades(self, user_id):
        return self.ucc_grades.get(user_id, [])
    
    def get_knust_grades(self, user_id):
        return self.knust_grades.get(user_id, [])

db = Database()

# ============ MOCK AI RESPONSES ============

def get_mock_response(question: Question) -> str:
    text = question.text.lower()
    subject = question.subject.lower()
    university = question.university
    
    if "gpa" in text or "cwa" in text or "calculate" in text:
        if university == "UCC":
            return f"""
📚 UCC GPA CALCULATION (4.0 Scale)

Your grades convert to points:
• A = 4.0 (70-100%)
• B+ = 3.5 (65-69%)
• B = 3.0 (60-64%)
• C+ = 2.5 (55-59%)
• C = 2.0 (50-54%)
• D+ = 1.5 (45-49%)
• D = 1.0 (40-44%)
• E = 0 (Below 40%)

Formula: GPA = Σ(Point × Credits) ÷ Σ(Credits)

Example:
Course A: Grade A (3 credits) → 4.0 × 3 = 12.0
Course B: Grade B+ (2 credits) → 3.5 × 2 = 7.0
Total: 19 ÷ 5 = 3.8 GPA

Classification:
• 3.60 - 4.00 = First Class Honours
• 3.00 - 3.59 = Second Class Upper
• 2.50 - 2.99 = Second Class Lower
• 2.00 - 2.49 = Third Class
"""
        else:
            return f"""
📊 KNUST CWA CALCULATION

Formula: CWA = Σ(Course Score × Credit Hours) ÷ Σ(Credit Hours)

Example:
• CSCD 251: 75% × 3 credits = 225
• MATH 251: 68% × 2 credits = 136
Total: 361 ÷ 5 = 72.2%

Classification:
• 70%+ = First Class Honours
• 60-69% = Second Class Upper
• 50-59% = Second Class Lower
"""
    
    elif "programming" in text or "code" in text:
        return f"""
💻 Programming Concepts

Key Principles:
1. Start Small - Break problems into smaller pieces
2. Practice Daily - 30 minutes of coding beats 4 hours once a week

Example Python code:
```python
def calculate_fees(tuition, src_dues):
    total = tuition + src_dues
    return total