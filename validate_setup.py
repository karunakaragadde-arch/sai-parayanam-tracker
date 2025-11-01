#!/usr/bin/env python3
"""
Validation script to check project setup
"""
import os
import sys

def check_file_exists(filepath, description):
    """Check if a file exists and print status"""
    if os.path.exists(filepath):
        print(f"✓ {description}: {filepath}")
        return True
    else:
        print(f"✗ {description}: {filepath} (missing)")
        return False

def check_directory_exists(dirpath, description):
    """Check if a directory exists and print status"""
    if os.path.isdir(dirpath):
        print(f"✓ {description}: {dirpath}")
        return True
    else:
        print(f"✗ {description}: {dirpath} (missing)")
        return False

def main():
    """Main validation function"""
    print("Sai Parayanam Tracker - Project Setup Validation")
    print("=" * 50)
    
    all_good = True
    
    # Check core files
    core_files = [
        ('sai_parayanam_tracker.py', 'Main application entry point'),
        ('config.py', 'Configuration file'),
        ('requirements.txt', 'Dependencies file'),
        ('.env.example', 'Environment variables example'),
        ('README.md', 'Documentation'),
        ('.gitignore', 'Git ignore file'),
        ('Dockerfile', 'Docker configuration'),
        ('docker-compose.yml', 'Docker Compose configuration'),
        ('Makefile', 'Development commands')
    ]
    
    for filepath, description in core_files:
        if not check_file_exists(filepath, description):
            all_good = False
    
    # Check directories
    directories = [
        ('app', 'Main application package'),
        ('app/models', 'Database models'),
        ('app/auth', 'Authentication blueprint'),
        ('app/main', 'Main routes blueprint'),
        ('app/api', 'API blueprint'),
        ('app/services', 'Service layer'),
        ('app/utils', 'Utilities'),
        ('app/templates', 'HTML templates'),
        ('tests', 'Test package')
    ]
    
    for dirpath, description in directories:
        if not check_directory_exists(dirpath, description):
            all_good = False
    
    # Check specific app files
    app_files = [
        ('app/__init__.py', 'App factory'),
        ('app/models/__init__.py', 'Models package'),
        ('app/auth/__init__.py', 'Auth blueprint'),
        ('app/auth/routes.py', 'Auth routes'),
        ('app/main/__init__.py', 'Main blueprint'),
        ('app/main/routes.py', 'Main routes'),
        ('app/main/errors.py', 'Error handlers'),
        ('app/api/__init__.py', 'API blueprint'),
        ('app/api/routes.py', 'API routes'),
        ('app/cli.py', 'CLI commands'),
        ('app/utils/constants.py', 'Application constants'),
        ('app/utils/database.py', 'Database utilities'),
        ('app/utils/logging.py', 'Logging configuration'),
        ('app/templates/base.html', 'Base template'),
        ('app/templates/index.html', 'Index template'),
        ('app/templates/auth/login.html', 'Login template'),
        ('app/templates/errors/404.html', '404 error template'),
        ('app/templates/errors/500.html', '500 error template'),
        ('.flaskenv', 'Flask environment variables'),
        ('requirements-dev.txt', 'Development dependencies'),
        ('setup_dev.bat', 'Windows setup script'),
        ('tests/conftest.py', 'Test configuration'),
        ('tests/test_basic.py', 'Basic tests')
    ]
    
    for filepath, description in app_files:
        if not check_file_exists(filepath, description):
            all_good = False
    
    print("\n" + "=" * 50)
    if all_good:
        print("✓ All project structure files are in place!")
        print("\nNext steps:")
        print("1. Install Python 3.8+ if not already installed")
        print("2. Create virtual environment: python -m venv venv")
        print("3. Activate virtual environment")
        print("4. Install dependencies: pip install -r requirements.txt")
        print("5. Copy .env.example to .env and configure")
        print("6. Initialize database: flask db init && flask db migrate && flask db upgrade")
        print("7. Run application: python sai_parayanam_tracker.py")
        return 0
    else:
        print("✗ Some files are missing. Please check the setup.")
        return 1

if __name__ == '__main__':
    sys.exit(main())