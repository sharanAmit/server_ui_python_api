# run_server.py
"""
Startup script for FastAPI Server-Driven UI application
This script helps with initial setup and troubleshooting
"""

import asyncio
import os
import sys
from pathlib import Path

def check_requirements():
    """Check if all required packages are installed"""
    required_packages = [
        'fastapi',
        'uvicorn',
        'motor',
        'pydantic',
        'passlib',
        'python-jose',
        'pymongo'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            # Handle package name differences
            if package == 'python-jose':
                try:
                    __import__('jose')
                except ImportError:
                    missing_packages.append(package)
            else:
                missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\n📦 Install missing packages with:")
        print(f"   pip install {' '.join(missing_packages)}")
        return False
    
    print("✅ All required packages are installed")
    return True

def check_mongodb_connection():
    """Check MongoDB connection"""
    try:
        from pymongo import MongoClient
        import os
        
        # Get MongoDB URL from environment or use default
        mongodb_url = os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        
        # Test connection using pymongo (synchronous)
        client = MongoClient(mongodb_url, serverSelectionTimeoutMS=5000)
        
        # Test the connection
        client.admin.command('ping')
        client.close()
        
        print("✅ MongoDB connection successful")
        return True
        
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        return False

def create_env_file():
    """Create a sample .env file if it doesn't exist"""
    env_file = Path('.env')
    
    if not env_file.exists():
        print("📄 Creating sample .env file...")
        env_content = """# Database Configuration
MONGODB_URL=mongodb://localhost:27017

# Security Configuration  
SECRET_KEY=your-super-secret-key-change-this-in-production
JWT_SECRET_KEY=another-secret-key-for-jwt-tokens

# Email Configuration (for production OTP sending)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# Environment
ENVIRONMENT=development
DEBUG=True
"""
        
        with open('.env', 'w') as f:
            f.write(env_content)
        
        print("✅ Created .env file with default values")
        print("⚠️  Please update the SECRET_KEY and other values in .env file")
    else:
        print("✅ .env file already exists")

def main():
    """Main startup function"""
    print("🚀 FastAPI Server-Driven UI - Startup Check")
    print("=" * 50)
    
    # Check if we're in a virtual environment
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("✅ Virtual environment detected")
    else:
        print("⚠️  Virtual environment not detected. Consider using one.")
    
    # Check requirements
    if not check_requirements():
        return False
    
    # Create .env file if needed
    create_env_file()
    
    # Check MongoDB connection
    print("\n🔍 Testing MongoDB connection...")
    if check_mongodb_connection():
        print("✅ MongoDB connection successful")
    else:
        print("❌ MongoDB connection failed")
        print("\n💡 Troubleshooting tips:")
        print("   1. Make sure MongoDB is running locally")
        print("   2. Check MONGODB_URL in .env file")
        print("   3. For local MongoDB: mongod")
        print("   4. For MongoDB Atlas: check connection string and IP whitelist")
        return False
    
    print("\n✅ All checks passed! Starting FastAPI server...")
    print("🌐 Server will be available at: http://localhost:8000")
    print("📚 API docs will be available at: http://localhost:8000/docs")
    
    # Import and run the FastAPI app
    try:
        import uvicorn
        from main import app
        
        uvicorn.run(
            app, 
            host="0.0.0.0", 
            port=8000, 
            reload=True,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        print("\n❌ Startup failed. Please fix the issues above and try again.")
        sys.exit(1)