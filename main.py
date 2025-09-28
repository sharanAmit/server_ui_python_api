# main.py
from dotenv import load_dotenv
load_dotenv()  # Load environment variables first

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import os
from passlib.context import CryptContext
from jose import JWTError, jwt
import secrets

# Configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = "server_based_ui"
SECRET_KEY = os.getenv("SECRET_KEY", secrets.token_urlsafe(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Initialize FastAPI
app = FastAPI(title="Server-Driven UI API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security scheme for JWT
security = HTTPBearer()

# Database connection
client = AsyncIOMotorClient(MONGODB_URL)
db = client[DATABASE_NAME]

# Collections
users_collection = db.users
ui_configs_collection = db.ui_configs
otp_collection = db.otps

# Pydantic Models
class UIComponent(BaseModel):
    type: str
    properties: Optional[Dict[str, Any]] = {}
    style: Optional[Dict[str, Any]] = None
    children: Optional[List['UIComponent']] = None
    id: Optional[str] = None

UIComponent.model_rebuild()

class UIScreenConfig(BaseModel):
    screen_name: str
    version: str
    components: List[UIComponent]
    metadata: Optional[Dict[str, Any]] = None

class User(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    phone: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class OTPRequest(BaseModel):
    email: EmailStr

class OTPVerify(BaseModel):
    email: EmailStr
    otp: str

class Token(BaseModel):
    access_token: str
    token_type: str

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await users_collection.find_one({"email": email})
    if user is None:
        raise credentials_exception
    return user

# Initialize UI configurations
async def init_ui_configs():
    """Initialize default UI configurations"""
    
    # Login Page UI Configuration
    login_ui = UIScreenConfig(
        screen_name="login",
        version="1.0.0",
        components=[
            UIComponent(
                type="container",
                id="main_container",
                properties={
                    "padding": 20,
                    "alignment": "center"
                },
                style={
                    "background_color": "#FFFFFF",
                    "height": "100%"
                },
                children=[
                    UIComponent(
                        type="text",
                        id="welcome_text",
                        properties={
                            "text": "Welcome Back!",
                            "text_align": "center",
                            "font_size": 24,
                            "font_weight": "bold"
                        },
                        style={
                            "color": "#2C3E50",
                            "margin_bottom": 10
                        }
                    ),
                    UIComponent(
                        type="text",
                        id="subtitle",
                        properties={
                            "text": "Sign in to continue shopping",
                            "text_align": "center",
                            "font_size": 16
                        },
                        style={
                            "color": "#7F8C8D",
                            "margin_bottom": 30
                        }
                    ),
                    UIComponent(
                        type="input",
                        id="email_input",
                        properties={
                            "placeholder": "Enter your email",
                            "input_type": "email",
                            "label": "Email",
                            "required": True,
                            "validation": "email"
                        },
                        style={
                            "margin_bottom": 15,
                            "border_radius": 8,
                            "border_color": "#E0E0E0",
                            "padding": 15
                        }
                    ),
                    UIComponent(
                        type="input",
                        id="password_input",
                        properties={
                            "placeholder": "Enter your password",
                            "input_type": "password",
                            "label": "Password",
                            "required": True,
                            "show_eye_icon": True
                        },
                        style={
                            "margin_bottom": 10,
                            "border_radius": 8,
                            "border_color": "#E0E0E0",
                            "padding": 15
                        }
                    ),
                    UIComponent(
                        type="button",
                        id="login_button",
                        properties={
                            "text": "Sign In",
                            "action": "login",
                            "full_width": True
                        },
                        style={
                            "background_color": "#E74C3C",
                            "text_color": "#FFFFFF",
                            "border_radius": 8,
                            "padding": 15,
                            "font_size": 16,
                            "font_weight": "bold",
                            "margin_bottom": 20
                        }
                    ),
                    UIComponent(
                        type="container",
                        id="signup_container",
                        properties={
                            "direction": "row",
                            "alignment": "center"
                        },
                        children=[
                            UIComponent(
                                type="text",
                                id="signup_text",
                                properties={
                                    "text": "Don't have an account? "
                                },
                                style={
                                    "color": "#7F8C8D",
                                    "font_size": 14
                                }
                            ),
                            UIComponent(
                                type="text_button",
                                id="signup_button",
                                properties={
                                    "text": "Sign Up",
                                    "action": "navigate_signup"
                                },
                                style={
                                    "color": "#E74C3C",
                                    "font_size": 14,
                                    "font_weight": "bold"
                                }
                            )
                        ]
                    )
                ]
            )
        ]
    )
    
    # Signup Page UI Configuration
    signup_ui = UIScreenConfig(
        screen_name="signup",
        version="1.0.0",
        components=[
            UIComponent(
                type="scrollable_container",
                id="main_container",
                properties={
                    "padding": 20
                },
                style={
                    "background_color": "#FFFFFF"
                },
                children=[
                    UIComponent(
                        type="text",
                        id="title",
                        properties={
                            "text": "Create Account",
                            "text_align": "center",
                            "font_size": 24,
                            "font_weight": "bold"
                        },
                        style={
                            "color": "#2C3E50",
                            "margin_bottom": 10
                        }
                    ),
                    UIComponent(
                        type="text",
                        id="subtitle",
                        properties={
                            "text": "Join us for the best shopping experience",
                            "text_align": "center",
                            "font_size": 16
                        },
                        style={
                            "color": "#7F8C8D",
                            "margin_bottom": 30
                        }
                    ),
                    UIComponent(
                        type="input",
                        id="full_name_input",
                        properties={
                            "placeholder": "Enter your full name",
                            "input_type": "text",
                            "label": "Full Name",
                            "required": True
                        },
                        style={
                            "margin_bottom": 15,
                            "border_radius": 8,
                            "border_color": "#E0E0E0",
                            "padding": 15
                        }
                    ),
                    UIComponent(
                        type="input",
                        id="email_input",
                        properties={
                            "placeholder": "Enter your email",
                            "input_type": "email",
                            "label": "Email",
                            "required": True,
                            "validation": "email"
                        },
                        style={
                            "margin_bottom": 15,
                            "border_radius": 8,
                            "border_color": "#E0E0E0",
                            "padding": 15
                        }
                    ),
                    UIComponent(
                        type="input",
                        id="phone_input",
                        properties={
                            "placeholder": "Enter your phone number",
                            "input_type": "phone",
                            "label": "Phone Number",
                            "required": False
                        },
                        style={
                            "margin_bottom": 15,
                            "border_radius": 8,
                            "border_color": "#E0E0E0",
                            "padding": 15
                        }
                    ),
                    UIComponent(
                        type="input",
                        id="password_input",
                        properties={
                            "placeholder": "Create a password",
                            "input_type": "password",
                            "label": "Password",
                            "required": True,
                            "show_eye_icon": True,
                            "min_length": 8
                        },
                        style={
                            "margin_bottom": 15,
                            "border_radius": 8,
                            "border_color": "#E0E0E0",
                            "padding": 15
                        }
                    ),
                    UIComponent(
                        type="button",
                        id="signup_button",
                        properties={
                            "text": "Create Account",
                            "action": "signup",
                            "full_width": True
                        },
                        style={
                            "background_color": "#E74C3C",
                            "text_color": "#FFFFFF",
                            "border_radius": 8,
                            "padding": 15,
                            "font_size": 16,
                            "font_weight": "bold",
                            "margin_bottom": 20
                        }
                    ),
                    UIComponent(
                        type="container",
                        id="login_container",
                        properties={
                            "direction": "row",
                            "alignment": "center"
                        },
                        children=[
                            UIComponent(
                                type="text",
                                id="login_text",
                                properties={
                                    "text": "Already have an account? "
                                },
                                style={
                                    "color": "#7F8C8D",
                                    "font_size": 14
                                }
                            ),
                            UIComponent(
                                type="text_button",
                                id="login_button",
                                properties={
                                    "text": "Sign In",
                                    "action": "navigate_login"
                                },
                                style={
                                    "color": "#E74C3C",
                                    "font_size": 14,
                                    "font_weight": "bold"
                                }
                            )
                        ]
                    )
                ]
            )
        ]
    )
    
    # OTP Page UI Configuration
    otp_ui = UIScreenConfig(
        screen_name="otp",
        version="1.0.0",
        components=[
            UIComponent(
                type="container",
                id="main_container",
                properties={
                    "padding": 20,
                    "alignment": "center"
                },
                style={
                    "background_color": "#FFFFFF",
                    "height": "100%"
                },
                children=[
                    UIComponent(
                        type="text",
                        id="title",
                        properties={
                            "text": "Verify Your Email",
                            "text_align": "center",
                            "font_size": 24,
                            "font_weight": "bold"
                        },
                        style={
                            "color": "#2C3E50",
                            "margin_bottom": 10
                        }
                    ),
                    UIComponent(
                        type="text",
                        id="subtitle",
                        properties={
                            "text": "Enter the 6-digit code sent to your email",
                            "text_align": "center",
                            "font_size": 16
                        },
                        style={
                            "color": "#7F8C8D",
                            "margin_bottom": 30
                        }
                    ),
                    UIComponent(
                        type="otp_input",
                        id="otp_input",
                        properties={
                            "length": 6,
                            "auto_focus": True,
                            "numeric_only": True
                        },
                        style={
                            "margin_bottom": 30
                        }
                    ),
                    UIComponent(
                        type="button",
                        id="verify_button",
                        properties={
                            "text": "Verify Code",
                            "action": "verify_otp",
                            "full_width": True
                        },
                        style={
                            "background_color": "#E74C3C",
                            "text_color": "#FFFFFF",
                            "border_radius": 8,
                            "padding": 15,
                            "font_size": 16,
                            "font_weight": "bold",
                            "margin_bottom": 20
                        }
                    )
                ]
            )
        ]
    )
    
    # Home Page UI Configuration
    home_ui = UIScreenConfig(
        screen_name="home",
        version="1.0.0",
        components=[
            UIComponent(
                type="scrollable_container",
                id="main_container",
                properties={},
                style={
                    "background_color": "#F8F9FA"
                },
                children=[
                    UIComponent(
                        type="container",
                        id="header",
                        properties={
                            "padding": 20,
                            "direction": "row",
                            "alignment": "space_between"
                        },
                        style={
                            "background_color": "#FFFFFF",
                            "shadow": True
                        },
                        children=[
                            UIComponent(
                                type="text",
                                id="greeting",
                                properties={
                                    "text": "Hello! What are you looking for today?",
                                    "font_size": 18,
                                    "font_weight": "bold"
                                },
                                style={
                                    "color": "#2C3E50"
                                }
                            )
                        ]
                    ),
                    UIComponent(
                        type="container",
                        id="search_container",
                        properties={
                            "padding": 20
                        },
                        children=[
                            UIComponent(
                                type="search_input",
                                id="search_input",
                                properties={
                                    "placeholder": "Search products...",
                                    "action": "search_products"
                                },
                                style={
                                    "border_radius": 25,
                                    "background_color": "#FFFFFF",
                                    "padding": 15
                                }
                            )
                        ]
                    )
                ]
            )
        ]
    )
    
    # Check if configurations already exist
    existing_configs = await ui_configs_collection.count_documents({})
    if existing_configs == 0:
        ui_configs = [login_ui, signup_ui, otp_ui, home_ui]
        for config in ui_configs:
            await ui_configs_collection.insert_one(config.dict())
        print("UI configurations initialized successfully!")

# Startup event
@app.on_event("startup")
async def startup_event():
    await init_ui_configs()
    print("FastAPI Server-Driven UI API started successfully!")

# API Endpoints

@app.get("/")
async def root():
    return {"message": "Server-Driven UI API is running!"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

@app.get("/ui/{screen_name}")
async def get_ui_config(screen_name: str, version: str = None):
    """Get UI configuration for a specific screen"""
    query = {"screen_name": screen_name}
    if version:
        query["version"] = version
    
    ui_config = await ui_configs_collection.find_one(
        query, 
        sort=[("version", -1)]
    )
    
    if not ui_config:
        raise HTTPException(status_code=404, detail="UI configuration not found")
    
    ui_config.pop("_id", None)
    return ui_config

@app.put("/admin/ui/{screen_name}")
async def update_ui_config(screen_name: str, ui_config: UIScreenConfig):
    """Update UI configuration (Admin only)"""
    ui_config.screen_name = screen_name
    
    result = await ui_configs_collection.replace_one(
        {"screen_name": screen_name},
        ui_config.dict(),
        upsert=True
    )
    
    return {"message": "UI configuration updated successfully", "modified": result.modified_count > 0}

# Authentication Endpoints
@app.post("/auth/signup", response_model=Token)
async def signup(user: User):
    """User signup endpoint"""
    existing_user = await users_collection.find_one({"email": user.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = get_password_hash(user.password)
    
    user_doc = {
        "email": user.email,
        "password": hashed_password,
        "full_name": user.full_name,
        "phone": user.phone,
        "created_at": datetime.utcnow(),
        "is_verified": False
    }
    
    await users_collection.insert_one(user_doc)
    
    # Generate OTP and store it
    otp = secrets.randbelow(900000) + 100000
    otp_doc = {
        "email": user.email,
        "otp": str(otp),
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(minutes=10)
    }
    await otp_collection.insert_one(otp_doc)
    
    print(f"OTP for {user.email}: {otp}")
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/auth/login", response_model=Token)
async def login(user_login: UserLogin):
    """User login endpoint"""
    user = await users_collection.find_one({"email": user_login.email})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    if not verify_password(user_login.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["email"]}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/auth/send-otp")
async def send_otp(otp_request: OTPRequest):
    """Send OTP to user's email"""
    user = await users_collection.find_one({"email": otp_request.email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    otp = secrets.randbelow(900000) + 100000
    
    otp_doc = {
        "email": otp_request.email,
        "otp": str(otp),
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(minutes=10)
    }
    
    await otp_collection.delete_many({"email": otp_request.email})
    await otp_collection.insert_one(otp_doc)
    
    print(f"OTP for {otp_request.email}: {otp}")
    
    return {"message": "OTP sent successfully"}

@app.post("/auth/verify-otp", response_model=Token)
async def verify_otp(otp_verify: OTPVerify):
    """Verify OTP and complete registration/login"""
    otp_doc = await otp_collection.find_one({
        "email": otp_verify.email,
        "otp": otp_verify.otp,
        "expires_at": {"$gt": datetime.utcnow()}
    })
    
    if not otp_doc:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    await users_collection.update_one(
        {"email": otp_verify.email},
        {"$set": {"is_verified": True}}
    )
    
    await otp_collection.delete_one({"_id": otp_doc["_id"]})
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": otp_verify.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

# Protected route example
@app.get("/user/profile")
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get current user profile"""
    user_profile = {
        "email": current_user["email"],
        "full_name": current_user["full_name"],
        "phone": current_user.get("phone"),
        "is_verified": current_user.get("is_verified", False),
        "created_at": current_user.get("created_at")
    }
    return user_profile

# Data endpoints for dynamic content
@app.get("/data/categories")
async def get_categories():
    """Get categories for home page"""
    categories = [
        {
            "id": "1",
            "name": "Electronics",
            "icon": "devices",
            "image": "https://images.unsplash.com/photo-1498049794561-7780e7231661?w=400&h=400&fit=crop",
            "color": "#3498DB"
        },
        {
            "id": "2",
            "name": "Fashion",
            "icon": "checkroom",
            "image": "https://images.unsplash.com/photo-1445205170230-053b83016050?w=400&h=400&fit=crop",
            "color": "#E74C3C"
        },
        {
            "id": "3",
            "name": "Home",
            "icon": "home",
            "image": "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?w=400&h=400&fit=crop",
            "color": "#27AE60"
        },
        {
            "id": "4",
            "name": "Sports",
            "icon": "sports_soccer",
            "image": "https://images.unsplash.com/photo-1461896836934-ffe607ba8211?w=400&h=400&fit=crop",
            "color": "#F39C12"
        },
        {
            "id": "5",
            "name": "Books",
            "icon": "menu_book",
            "image": "https://images.unsplash.com/photo-1481627834876-b7833e8f5570?w=400&h=400&fit=crop",
            "color": "#9B59B6"
        }
    ]
    return {"categories": categories}

@app.get("/data/featured-products")
async def get_featured_products():
    """Get featured products for home page"""
    products = [
        {
            "id": "1",
            "name": "Wireless Headphones",
            "price": 79.99,
            "original_price": 99.99,
            "image": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop",
            "rating": 4.5,
            "discount": 20,
            "is_favorite": False
        },
        {
            "id": "2",
            "name": "Smart Watch",
            "price": 199.99,
            "original_price": 249.99,
            "image": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop",
            "rating": 4.8,
            "discount": 20,
            "is_favorite": True
        },
        {
            "id": "3",
            "name": "Bluetooth Speaker",
            "price": 49.99,
            "original_price": 69.99,
            "image": "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=400&h=400&fit=crop",
            "rating": 4.3,
            "discount": 29,
            "is_favorite": False
        },
        {
            "id": "4",
            "name": "Laptop Stand",
            "price": 29.99,
            "original_price": 39.99,
            "image": "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=400&h=400&fit=crop",
            "rating": 4.6,
            "discount": 25,
            "is_favorite": False
        },
        {
            "id": "5",
            "name": "Phone Case",
            "price": 19.99,
            "original_price": 24.99,
            "image": "https://images.unsplash.com/photo-1601593346740-925612772716?w=400&h=400&fit=crop",
            "rating": 4.2,
            "discount": 20,
            "is_favorite": True
        },
        {
            "id": "6",
            "name": "Wireless Charger",
            "price": 39.99,
            "original_price": 49.99,
            "image": "https://images.unsplash.com/photo-1586953208448-b95a79798f07?w=400&h=400&fit=crop",
            "rating": 4.4,
            "discount": 20,
            "is_favorite": False
        }
    ]
    return {"products": products}

# Admin endpoints for UI management
@app.get("/admin/ui/all")
async def get_all_ui_configs():
    """Get all UI configurations (Admin only)"""
    cursor = ui_configs_collection.find({})
    configs = []
    async for config in cursor:
        config.pop("_id", None)
        configs.append(config)
    return {"ui_configs": configs}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)