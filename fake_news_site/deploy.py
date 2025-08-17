#!/usr/bin/env python
"""
Deployment script for FakeNewsDetection application.
"""
import os
import sys
import subprocess
import django
from pathlib import Path

# Add the project directory to Python path
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()


def run_command(command, description):
    """Run a shell command and handle errors."""
    print(f"\n🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed")
        print(f"Error: {e.stderr}")
        return False


def check_requirements():
    """Check if all required packages are installed."""
    print("🔍 Checking requirements...")
    try:
        import django
        import rest_framework
        import PIL
        import decouple
        print("✅ All required packages are available")
        return True
    except ImportError as e:
        print(f"❌ Missing required package: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        return False


def setup_database():
    """Set up the database."""
    commands = [
        ("python manage.py makemigrations", "Creating migrations"),
        ("python manage.py migrate", "Applying migrations"),
        ("python manage.py setup_default_admin", "Creating default admin user"),
    ]
    
    for command, description in commands:
        if not run_command(command, description):
            return False
    return True


def collect_static():
    """Collect static files."""
    return run_command("python manage.py collectstatic --noinput", "Collecting static files")


def create_directories():
    """Create necessary directories."""
    directories = [
        BASE_DIR / "media",
        BASE_DIR / "staticfiles",
        BASE_DIR / "media" / "articles",
        BASE_DIR / "media" / "training_datasets",
        BASE_DIR / "media" / "training_logs",
    ]
    
    print("📁 Creating directories...")
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    return True


def check_model_files():
    """Check if model files exist."""
    model_dir = BASE_DIR.parent / "model"
    required_files = [
        "best_multimodal_model.pth",
        "image_transform.pkl",
        "saved_tokenizer",
    ]
    
    print("🤖 Checking model files...")
    missing_files = []
    
    for file_name in required_files:
        file_path = model_dir / file_name
        if not file_path.exists():
            missing_files.append(file_name)
        else:
            print(f"✅ Found: {file_name}")
    
    if missing_files:
        print(f"⚠️  Missing model files: {missing_files}")
        print("The application will use mock models for development.")
    else:
        print("✅ All model files are available")
    
    return True


def run_tests():
    """Run basic tests."""
    print("🧪 Running basic tests...")
    
    # Test Django setup
    try:
        from django.core.management import execute_from_command_line
        execute_from_command_line(['manage.py', 'check'])
        print("✅ Django configuration check passed")
    except Exception as e:
        print(f"❌ Django configuration check failed: {e}")
        return False
    
    # Test model loading
    try:
        from detector.inference import load_model
        model, tokenizer, transform = load_model()
        print("✅ Model loading test passed")
    except Exception as e:
        print(f"⚠️  Model loading test failed (using mock): {e}")
    
    return True


def main():
    """Main deployment function."""
    print("🚀 Starting FakeNewsDetection deployment...")
    print("=" * 50)
    
    steps = [
        (check_requirements, "Check requirements"),
        (create_directories, "Create directories"),
        (check_model_files, "Check model files"),
        (setup_database, "Setup database"),
        (collect_static, "Collect static files"),
        (run_tests, "Run tests"),
    ]
    
    failed_steps = []
    
    for step_func, step_name in steps:
        if not step_func():
            failed_steps.append(step_name)
    
    print("\n" + "=" * 50)
    
    if failed_steps:
        print("❌ Deployment completed with errors:")
        for step in failed_steps:
            print(f"  - {step}")
        print("\nPlease fix the errors and run the deployment again.")
        return False
    else:
        print("🎉 Deployment completed successfully!")
        print("\n📋 Next steps:")
        print("1. Start the development server: python manage.py runserver")
        print("2. Access the application at: http://127.0.0.1:8000")
        print("3. Login with admin/admin credentials")
        print("4. Start detecting fake news!")
        
        # Display useful URLs
        print("\n🔗 Useful URLs:")
        print("  - Home: http://127.0.0.1:8000/")
        print("  - Admin: http://127.0.0.1:8000/admin/")
        print("  - API: http://127.0.0.1:8000/api/")
        print("  - Dashboard: http://127.0.0.1:8000/dashboard/")
        
        return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
