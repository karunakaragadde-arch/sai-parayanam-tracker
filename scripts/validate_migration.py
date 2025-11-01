#!/usr/bin/env python3
"""
Validation script for database migration and seeding
Verifies that all tables, relationships, and sample data are correctly created
"""
import os
import sys
from datetime import datetime

# Add the parent directory to the path so we can import the app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models import (
    User, Community, Group, GroupMembership, AdminRole, 
    ReadingTask, ReadingCycle, ChapterAssignment, ActiveParticipant
)
from sqlalchemy import inspect


def validate_database():
    """Validate database structure and data"""
    print('🔍 Validating database migration and seeding...')
    print('=' * 60)
    
    app = create_app()
    
    with app.app_context():
        # Validate table structure
        if not validate_tables():
            return False
        
        # Validate relationships
        if not validate_relationships():
            return False
        
        # Validate sample data
        if not validate_sample_data():
            return False
        
        # Validate business rules
        if not validate_business_rules():
            return False
        
        print('\n✅ All validations passed successfully!')
        return True


def validate_tables():
    """Validate that all required tables exist with correct columns"""
    print('\n📋 Validating table structure...')
    
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    
    expected_tables = [
        'users', 'communities', 'groups', 'group_memberships',
        'active_participants', 'admin_roles', 'reading_tasks',
        'reading_cycles', 'chapter_assignments'
    ]
    
    # Check all expected tables exist
    missing_tables = [table for table in expected_tables if table not in tables]
    if missing_tables:
        print(f'❌ Missing tables: {missing_tables}')
        return False
    
    print(f'✅ All {len(expected_tables)} required tables exist')
    
    # Validate specific table structures
    table_validations = {
        'users': ['id', 'google_id', 'email', 'name', 'created_at', 'is_active'],
        'communities': ['id', 'name', 'description', 'created_at', 'is_active'],
        'groups': ['id', 'name', 'community_id', 'max_members', 'min_members'],
        'admin_roles': ['id', 'user_id', 'role_type', 'community_id', 'group_id'],
        'reading_tasks': ['id', 'name', 'group_id', 'cycle_type', 'is_recurring'],
        'chapter_assignments': ['id', 'reading_cycle_id', 'user_id', 'chapter_number']
    }
    
    for table_name, expected_columns in table_validations.items():
        columns = [col['name'] for col in inspector.get_columns(table_name)]
        missing_columns = [col for col in expected_columns if col not in columns]
        
        if missing_columns:
            print(f'❌ Table {table_name} missing columns: {missing_columns}')
            return False
    
    print('✅ Table structures are valid')
    return True


def validate_relationships():
    """Validate foreign key relationships"""
    print('\n🔗 Validating relationships...')
    
    try:
        # Test basic relationships
        user = User.query.first()
        if user:
            # Test user relationships
            memberships = user.group_memberships.all()
            assignments = user.chapter_assignments.all()
            roles = user.admin_roles.all()
            print(f'✅ User relationships working (memberships: {len(memberships)}, assignments: {len(assignments)}, roles: {len(roles)})')
        
        community = Community.query.first()
        if community:
            # Test community relationships
            groups = community.groups.all()
            admin_roles = community.admin_roles.all()
            print(f'✅ Community relationships working (groups: {len(groups)}, admin_roles: {len(admin_roles)})')
        
        group = Group.query.first()
        if group:
            # Test group relationships
            memberships = group.memberships.all()
            tasks = group.reading_tasks.all()
            participants = group.active_participants.all()
            print(f'✅ Group relationships working (memberships: {len(memberships)}, tasks: {len(tasks)}, participants: {len(participants)})')
        
        task = ReadingTask.query.first()
        if task:
            # Test reading task relationships
            cycles = task.reading_cycles.all()
            print(f'✅ Reading task relationships working (cycles: {len(cycles)})')
        
        cycle = ReadingCycle.query.first()
        if cycle:
            # Test reading cycle relationships
            assignments = cycle.chapter_assignments.all()
            print(f'✅ Reading cycle relationships working (assignments: {len(assignments)})')
        
        return True
        
    except Exception as e:
        print(f'❌ Relationship validation failed: {str(e)}')
        return False


def validate_sample_data():
    """Validate that sample data was created correctly"""
    print('\n📊 Validating sample data...')
    
    # Count records
    counts = {
        'Users': User.query.count(),
        'Communities': Community.query.count(),
        'Groups': Group.query.count(),
        'Group Memberships': GroupMembership.query.count(),
        'Active Participants': ActiveParticipant.query.count(),
        'Admin Roles': AdminRole.query.count(),
        'Reading Tasks': ReadingTask.query.count(),
        'Reading Cycles': ReadingCycle.query.count(),
        'Chapter Assignments': ChapterAssignment.query.count()
    }
    
    # Expected minimum counts (based on seeding script)
    expected_minimums = {
        'Users': 300,  # Should have 373
        'Communities': 3,
        'Groups': 6,
        'Group Memberships': 300,  # Should have 336
        'Active Participants': 300,  # Should have 306
        'Admin Roles': 30,  # Should have 37
        'Reading Tasks': 6,
        'Reading Cycles': 20,  # Should have 24
        'Chapter Assignments': 1000  # Should have 1224
    }
    
    for entity, count in counts.items():
        expected_min = expected_minimums.get(entity, 0)
        if count >= expected_min:
            print(f'✅ {entity}: {count} (expected >= {expected_min})')
        else:
            print(f'❌ {entity}: {count} (expected >= {expected_min})')
            return False
    
    return True


def validate_business_rules():
    """Validate business rules and constraints"""
    print('\n📏 Validating business rules...')
    
    try:
        # Validate admin role constraints
        system_admins = AdminRole.query.filter_by(role_type='system_super_admin').count()
        if system_admins > 25:
            print(f'❌ Too many system super admins: {system_admins} (max 25)')
            return False
        print(f'✅ System super admin count within limit: {system_admins}/25')
        
        # Validate group membership constraints
        users_with_too_many_groups = db.session.query(User.id).join(GroupMembership).filter(
            GroupMembership.is_active == True
        ).group_by(User.id).having(db.func.count(GroupMembership.id) > 3).all()
        
        if users_with_too_many_groups:
            print(f'❌ {len(users_with_too_many_groups)} users have more than 3 group memberships')
            return False
        print('✅ All users have <= 3 group memberships')
        
        # Validate group size constraints
        oversized_groups = db.session.query(Group.id, Group.name, db.func.count(GroupMembership.id).label('member_count')).join(
            GroupMembership
        ).filter(
            GroupMembership.is_active == True
        ).group_by(Group.id).having(db.func.count(GroupMembership.id) > 56).all()
        
        if oversized_groups:
            print(f'❌ {len(oversized_groups)} groups exceed maximum size of 56')
            return False
        print('✅ All groups within size limits')
        
        # Validate active participants count
        groups_with_wrong_participants = db.session.query(
            Group.id, Group.name, db.func.count(ActiveParticipant.id).label('participant_count')
        ).join(ActiveParticipant).filter(
            ActiveParticipant.is_active == True
        ).group_by(Group.id).having(db.func.count(ActiveParticipant.id) != 51).all()
        
        if groups_with_wrong_participants:
            print(f'❌ {len(groups_with_wrong_participants)} groups do not have exactly 51 active participants')
            for group_id, group_name, count in groups_with_wrong_participants:
                print(f'   Group "{group_name}" has {count} participants')
            return False
        print('✅ All groups have exactly 51 active participants')
        
        # Validate chapter assignments per cycle
        cycles_with_wrong_assignments = db.session.query(
            ReadingCycle.id, db.func.count(ChapterAssignment.id).label('assignment_count')
        ).join(ChapterAssignment).group_by(ReadingCycle.id).having(
            db.func.count(ChapterAssignment.id) != 51
        ).all()
        
        if cycles_with_wrong_assignments:
            print(f'❌ {len(cycles_with_wrong_assignments)} reading cycles do not have exactly 51 chapter assignments')
            return False
        print('✅ All reading cycles have exactly 51 chapter assignments')
        
        # Validate unique email addresses
        duplicate_emails = db.session.query(User.email, db.func.count(User.id)).group_by(
            User.email
        ).having(db.func.count(User.id) > 1).all()
        
        if duplicate_emails:
            print(f'❌ Found {len(duplicate_emails)} duplicate email addresses')
            return False
        print('✅ All user email addresses are unique')
        
        return True
        
    except Exception as e:
        print(f'❌ Business rule validation failed: {str(e)}')
        return False


def validate_data_integrity():
    """Validate data integrity and consistency"""
    print('\n🔒 Validating data integrity...')
    
    try:
        # Check for orphaned records
        orphaned_memberships = GroupMembership.query.filter(
            ~GroupMembership.user_id.in_(db.session.query(User.id))
        ).count()
        
        if orphaned_memberships > 0:
            print(f'❌ Found {orphaned_memberships} orphaned group memberships')
            return False
        
        orphaned_assignments = ChapterAssignment.query.filter(
            ~ChapterAssignment.user_id.in_(db.session.query(User.id))
        ).count()
        
        if orphaned_assignments > 0:
            print(f'❌ Found {orphaned_assignments} orphaned chapter assignments')
            return False
        
        print('✅ No orphaned records found')
        
        # Check date consistency
        invalid_cycles = ReadingCycle.query.filter(
            ReadingCycle.start_date > ReadingCycle.end_date
        ).count()
        
        if invalid_cycles > 0:
            print(f'❌ Found {invalid_cycles} reading cycles with invalid date ranges')
            return False
        
        print('✅ All date ranges are valid')
        
        return True
        
    except Exception as e:
        print(f'❌ Data integrity validation failed: {str(e)}')
        return False


def print_database_summary():
    """Print a summary of the database contents"""
    print('\n📈 Database Summary:')
    print('=' * 40)
    
    app = create_app()
    
    with app.app_context():
        # Basic counts
        print(f'Users: {User.query.count()}')
        print(f'Communities: {Community.query.count()}')
        print(f'Groups: {Group.query.count()}')
        print(f'Group Memberships: {GroupMembership.query.count()}')
        print(f'Active Participants: {ActiveParticipant.query.count()}')
        print(f'Admin Roles: {AdminRole.query.count()}')
        print(f'Reading Tasks: {ReadingTask.query.count()}')
        print(f'Reading Cycles: {ReadingCycle.query.count()}')
        print(f'Chapter Assignments: {ChapterAssignment.query.count()}')
        
        # Completion statistics
        total_assignments = ChapterAssignment.query.count()
        completed_assignments = ChapterAssignment.query.filter_by(is_completed=True).count()
        completion_rate = (completed_assignments / total_assignments * 100) if total_assignments > 0 else 0
        
        print(f'\nCompletion Rate: {completion_rate:.1f}% ({completed_assignments}/{total_assignments})')
        
        # Active cycles
        active_cycles = ReadingCycle.query.filter_by(status='active').count()
        print(f'Active Reading Cycles: {active_cycles}')


if __name__ == '__main__':
    success = validate_database()
    
    if success:
        print_database_summary()
        print('\n🎉 Database validation completed successfully!')
        sys.exit(0)
    else:
        print('\n❌ Database validation failed!')
        sys.exit(1)