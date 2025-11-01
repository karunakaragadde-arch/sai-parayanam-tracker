#!/usr/bin/env python3
"""
Development environment setup script
"""
import os
import shutil
import subprocess
import sys

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"Running: {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✓ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed: {e}")
        if e.stdout:
            print(f"STDOUT: {e.stdout}")
        if e.stderr:
            print(f"STDERR: {e.stderr}")
        return False

def main():
    """Main setup function"""
    print("Sai Parayanam Tracker - Development Environment Setup")
    print("=" * 60)
    
    # Check if Python is available
    python_cmd = None
    for cmd in ['python', 'python3', 'py']:
        try:
            result = subprocess.run([cmd, '--version'], capture_output=True, text=True)
            if result.returncode == 0:
                python_cmd = cmd
                print(f"✓ Found Python: {result.stdout.strip()}")
                break
        except FileNotFoundError:
            continue
    
    if not python_cmd:
        print("✗ Python not found. Please install Python 3.8+ first.")
        return 1
    
    # Create .env file if it doesn't exist
    if not os.path.exists('.env'):
        if os.path.exists('.env.example'):
            shutil.copy('.env.example', '.env')
            print("✓ Created .env file from .env.example")
            print("  Please edit .env file with your configuration")
        else:
            print("✗ .env.example not found")
            return 1
    else:
        print("✓ .env file already exists")
    
    # Create virtual environment
    if not os.path.exists('venv'):
        if run_command(f'{python_cmd} -m venv venv', 'Creating virtual environment'):
            print("✓ Virtual environment created")
        else:
            print("✗ Failed to create virtual environment")
            return 1
    else:
        print("✓ Virtual environment already exists")
    
    # Determine activation script
    if os.name == 'nt':  # Windows
        activate_script = 'venv\\Scripts\\activate'
        pip_cmd = 'venv\\Scripts\\pip'
        python_venv = 'venv\\Scripts\\python'
    else:  # Unix/Linux/macOS
        activate_script = 'venv/bin/activate'
        pip_cmd = 'venv/bin/pip'
        python_venv = 'venv/bin/python'
    
    print(f"\nTo activate the virtual environment, run:")
    if os.name == 'nt':
        print(f"  {activate_script}")
    else:
        print(f"  source {activate_script}")
    
    print(f"\nTo install dependencies, run:")
    print(f"  {pip_cmd} install -r requirements.txt")
    
    print(f"\nTo initialize the database, run:")
    print(f"  {python_venv} -m flask db init")
    print(f"  {python_venv} -m flask db migrate -m 'Initial migration'")
    print(f"  {python_venv} -m flask db upgrade")
    
    print(f"\nTo run the application, run:")
    print(f"  {python_venv} sai_parayanam_tracker.py")
    
    print(f"\nTo run tests, run:")
    print(f"  {pip_cmd} install pytest pytest-flask")
    print(f"  {python_venv} -m pytest tests/")
    
    print("\n" + "=" * 60)
    print("✓ Development environment setup instructions provided!")
    print("Please follow the commands above to complete the setup.")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())