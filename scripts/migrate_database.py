#!/usr/bin/env python3
"""
Database migration script for Sai Parayanam Tracker
Applies pending migrations to the database
"""
import os
import sys
import subprocess

# Add the parent directory to the path so we can import the app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db


def run_migrations():
    """Run database migrations"""
    print('🔄 Running database migrations...')
    
    try:
        # Create app context
        app = create_app()
        
        with app.app_context():
            # Check if migrations directory exists
            migrations_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'migrations')
            
            if not os.path.exists(migrations_dir):
                print('❌ Migrations directory not found. Please run "flask db init" first.')
                return False
            
            # Run the migration using subprocess to ensure proper environment
            try:
                # Try using py command (Windows)
                result = subprocess.run(['py', '-m', 'flask', 'db', 'upgrade'], 
                                      capture_output=True, text=True, check=True)
                print('✅ Migrations applied successfully!')
                if result.stdout:
                    print(result.stdout)
                return True
                
            except (subprocess.CalledProcessError, FileNotFoundError):
                try:
                    # Try using python command
                    result = subprocess.run(['python', '-m', 'flask', 'db', 'upgrade'], 
                                          capture_output=True, text=True, check=True)
                    print('✅ Migrations applied successfully!')
                    if result.stdout:
                        print(result.stdout)
                    return True
                    
                except (subprocess.CalledProcessError, FileNotFoundError):
                    # Fallback to direct database creation
                    print('⚠️  Flask CLI not available, creating tables directly...')
                    db.create_all()
                    print('✅ Database tables created successfully!')
                    return True
                    
    except Exception as e:
        print(f'❌ Error running migrations: {str(e)}')
        return False


def check_migration_status():
    """Check the current migration status"""
    print('📊 Checking migration status...')
    
    try:
        app = create_app()
        
        with app.app_context():
            # Try to get migration info
            try:
                result = subprocess.run(['py', '-m', 'flask', 'db', 'current'], 
                                      capture_output=True, text=True, check=True)
                print(f'Current migration: {result.stdout.strip()}')
                
                result = subprocess.run(['py', '-m', 'flask', 'db', 'heads'], 
                                      capture_output=True, text=True, check=True)
                print(f'Latest migration: {result.stdout.strip()}')
                
            except (subprocess.CalledProcessError, FileNotFoundError):
                print('⚠️  Unable to check migration status via Flask CLI')
                
                # Check if tables exist
                from sqlalchemy import inspect
                inspector = inspect(db.engine)
                tables = inspector.get_table_names()
                
                if tables:
                    print(f'✅ Database contains {len(tables)} tables: {", ".join(tables)}')
                else:
                    print('❌ No tables found in database')
                    
    except Exception as e:
        print(f'❌ Error checking migration status: {str(e)}')


def create_new_migration(message):
    """Create a new migration"""
    print(f'📝 Creating new migration: {message}')
    
    try:
        result = subprocess.run(['py', '-m', 'flask', 'db', 'migrate', '-m', message], 
                              capture_output=True, text=True, check=True)
        print('✅ Migration created successfully!')
        print(result.stdout)
        return True
        
    except subprocess.CalledProcessError as e:
        print(f'❌ Error creating migration: {e.stderr}')
        return False
    except FileNotFoundError:
        print('❌ Flask CLI not available. Please ensure Flask is installed and accessible.')
        return False


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Database migration utility')
    parser.add_argument('action', choices=['migrate', 'status', 'create'], 
                       help='Action to perform')
    parser.add_argument('-m', '--message', help='Migration message (for create action)')
    
    args = parser.parse_args()
    
    if args.action == 'migrate':
        success = run_migrations()
        sys.exit(0 if success else 1)
        
    elif args.action == 'status':
        check_migration_status()
        
    elif args.action == 'create':
        if not args.message:
            print('❌ Migration message is required for create action')
            sys.exit(1)
        success = create_new_migration(args.message)
        sys.exit(0 if success else 1)