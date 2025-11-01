#!/usr/bin/env python3
"""
Quick structure check without running Python
"""
import os

def check_file(filepath, description):
    """Check if a file exists"""
    if os.path.exists(filepath):
        print(f"✓ {description}: {filepath}")
        return True
    else:
        print(f"✗ {description}: {filepath} (missing)")
        return False

def main():
    print("Sai Parayanam Tracker - Project Structure Check")
    print("=" * 50)
    
    all_good = True
    
    # Core files
    files_to_check = [
        ('sai_parayanam_tracker.py', 'Main application entry point'),
        ('config.py', 'Configuration file'),
        ('requirements.txt', 'Dependencies'),
        ('requirements-dev.txt', 'Development dependencies'),
        ('.env.example', 'Environment variables example'),
        ('.flaskenv', 'Flask environment variables'),
        ('.gitignore', 'Git ignore file'),
        ('Makefile', 'Development commands'),
        ('setup_dev.py', 'Setup script'),
        ('setup_dev.bat', 'Windows setup script'),
        ('validate_setup.py', 'Validation script'),
        ('app/__init__.py', 'App factory'),
        ('app/cli.py', 'CLI commands'),
        ('app/models/__init__.py', 'Models package'),
        ('app/auth/__init__.py', 'Auth blueprint'),
        ('app/main/__init__.py', 'Main blueprint'),
        ('app/main/errors.py', 'Error handlers'),
        ('app/api/__init__.py', 'API blueprint'),
        ('app/utils/constants.py', 'Application constants'),
        ('app/utils/database.py', 'Database utilities'),
        ('app/utils/logging.py', 'Logging configuration'),
        ('app/templates/base.html', 'Base template'),
        ('app/templates/errors/404.html', '404 error template'),
        ('app/templates/errors/500.html', '500 error template'),
        ('tests/conftest.py', 'Test configuration'),
        ('tests/test_basic.py', 'Basic tests')
    ]
    
    for filepath, description in files_to_check:
        if not check_file(filepath, description):
            all_good = False
    
    print("\n" + "=" * 50)
    if all_good:
        print("✓ All project structure files are in place!")
        print("\nProject setup is complete for Task 1!")
        return 0
    else:
        print("✗ Some files are missing.")
        return 1

if __name__ == '__main__':
    exit(main())