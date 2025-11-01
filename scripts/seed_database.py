#!/usr/bin/env python3
"""
Database seeding script for Sai Parayanam Tracker
Can be run independently or through Flask CLI
"""
import os
import sys
from datetime import datetime, date, timedelta
import random

# Add the parent directory to the path so we can import the app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models import (
    User, Community, Group, GroupMembership, AdminRole, 
    ReadingTask, ReadingCycle, ChapterAssignment, ActiveParticipant
)
from app.utils.constants import SAI_PARAYANAM_CHAPTERS


def seed_database():
    """Main seeding function"""
    print('Starting database seeding...')
    
    try:
        # Create sample users
        users = create_sample_users()
        print(f'✓ Created {len(users)} sample users')
        
        # Create sample communities
        communities = create_sample_communities()
        print(f'✓ Created {len(communities)} sample communities')
        
        # Create sample groups
        groups = create_sample_groups(communities)
        print(f'✓ Created {len(groups)} sample groups')
        
        # Create admin roles
        create_admin_roles(users, communities, groups)
        print('✓ Created admin roles')
        
        # Create group memberships
        create_group_memberships(users, groups)
        print('✓ Created group memberships')
        
        # Create active participants
        create_active_participants(groups)
        print('✓ Created active participants')
        
        # Create sample reading tasks
        reading_tasks = create_sample_reading_tasks(groups, users)
        print(f'✓ Created {len(reading_tasks)} sample reading tasks')
        
        # Create reading cycles and assignments
        create_reading_cycles_and_assignments(reading_tasks)
        print('✓ Created reading cycles and chapter assignments')
        
        db.session.commit()
        print('\n🎉 Database seeded successfully!')
        
        # Print summary
        print_seeding_summary()
        
    except Exception as e:
        db.session.rollback()
        print(f'❌ Error seeding database: {str(e)}')
        raise


def create_sample_users():
    """Create sample users for development"""
    users = []
    
    # Create system super admin
    super_admin = User(
        google_id='super_admin_001',
        email='superadmin@saiparayanam.org',
        name='System Super Admin',
        profile_picture='https://example.com/avatar1.jpg'
    )
    users.append(super_admin)
    
    # Create community super admins
    community_super_admins = [
        ('Mumbai Community Super Admin', 'mumbai.superadmin@saiparayanam.org'),
        ('Delhi Community Super Admin', 'delhi.superadmin@saiparayanam.org'),
        ('Bangalore Community Super Admin', 'bangalore.superadmin@saiparayanam.org')
    ]
    
    for i, (name, email) in enumerate(community_super_admins):
        user = User(
            google_id=f'community_super_admin_{i+1:03d}',
            email=email,
            name=name,
            profile_picture=f'https://example.com/avatar{i+2}.jpg'
        )
        users.append(user)
    
    # Create community admins
    community_admins = [
        ('Mumbai Community Admin', 'mumbai.admin@saiparayanam.org'),
        ('Delhi Community Admin', 'delhi.admin@saiparayanam.org'),
        ('Bangalore Community Admin', 'bangalore.admin@saiparayanam.org')
    ]
    
    for i, (name, email) in enumerate(community_admins):
        user = User(
            google_id=f'community_admin_{i+1:03d}',
            email=email,
            name=name,
            profile_picture=f'https://example.com/avatar{i+5}.jpg'
        )
        users.append(user)
    
    # Create group admins (5 per group, 6 groups = 30 admins)
    group_admin_names = [
        'Ramesh Kumar', 'Priya Sharma', 'Suresh Patel', 'Meera Gupta', 'Rajesh Singh',
        'Kavita Joshi', 'Anil Verma', 'Sunita Rao', 'Vikram Mehta', 'Pooja Agarwal',
        'Deepak Tiwari', 'Ritu Malhotra', 'Sanjay Khanna', 'Neha Bansal', 'Ashok Yadav',
        'Geeta Sinha', 'Manoj Gupta', 'Shweta Pandey', 'Ravi Sharma', 'Anjali Mishra',
        'Sunil Kumar', 'Rekha Jain', 'Amit Agarwal', 'Nisha Gupta', 'Prakash Rao',
        'Seema Verma', 'Rohit Patel', 'Kiran Sharma', 'Vinod Singh', 'Madhuri Joshi'
    ]
    
    for i, name in enumerate(group_admin_names):
        user = User(
            google_id=f'group_admin_{i+1:03d}',
            email=f'groupadmin{i+1}@saiparayanam.org',
            name=name,
            profile_picture=f'https://example.com/avatar{i+10}.jpg'
        )
        users.append(user)
    
    # Create regular devotees with Indian names
    devotee_names = [
        'Arjun Reddy', 'Bhavana Nair', 'Chetan Desai', 'Divya Iyer', 'Eshan Jain',
        'Fatima Khan', 'Gaurav Sood', 'Harini Menon', 'Ishaan Kapoor', 'Jyoti Bhat',
        'Karthik Raman', 'Lakshmi Pillai', 'Manish Agarwal', 'Nandini Shah', 'Om Prakash',
        'Priyanka Joshi', 'Qasim Ali', 'Radha Krishna', 'Siddharth Rao', 'Tanvi Gupta',
        'Usha Devi', 'Varun Malhotra', 'Waqar Ahmed', 'Ximena D\'Souza', 'Yash Patel',
        'Zara Siddiqui', 'Aarav Sharma', 'Bhumi Patel', 'Chirag Modi', 'Diya Agarwal'
    ]
    
    # Generate enough devotees for all groups (6 groups × 56 members = 336 devotees)
    for i in range(336):
        name = devotee_names[i % len(devotee_names)]
        if i >= len(devotee_names):
            name = f"{name} {i // len(devotee_names) + 1}"
        
        user = User(
            google_id=f'devotee_{i+1:03d}',
            email=f'devotee{i+1}@saiparayanam.org',
            name=name,
            profile_picture=f'https://example.com/avatar{i+50}.jpg'
        )
        users.append(user)
    
    # Add all users to database
    for user in users:
        db.session.add(user)
    
    db.session.flush()  # Get IDs
    return users


def create_sample_communities():
    """Create sample communities"""
    communities = []
    
    community_data = [
        {
            'name': 'Shirdi Sai Devotees Mumbai',
            'description': 'A vibrant community of Sai Baba devotees in Mumbai, dedicated to spreading the teachings and love of our beloved Sai Baba through regular Parayanam sessions, seva activities, and spiritual gatherings.'
        },
        {
            'name': 'Sai Baba Bhakts Delhi',
            'description': 'Delhi-based community of devoted Sai Baba followers who come together for weekly Parayanam readings, bhajan sessions, and community service in the spirit of Sai Baba\'s teachings.'
        },
        {
            'name': 'Sai Seva Samiti Bangalore',
            'description': 'Bangalore community focused on Sai seva and spiritual growth through collective Parayanam reading, meditation sessions, and charitable activities inspired by Sai Baba\'s compassionate teachings.'
        }
    ]
    
    for data in community_data:
        community = Community(
            name=data['name'],
            description=data['description']
        )
        communities.append(community)
        db.session.add(community)
    
    db.session.flush()
    return communities


def create_sample_groups(communities):
    """Create sample groups within communities"""
    groups = []
    
    group_data = [
        # Mumbai groups
        [
            {
                'name': 'Morning Devotees',
                'description': 'Early morning Parayanam group for devotees who prefer to start their day with Sai Baba\'s blessings and teachings.'
            },
            {
                'name': 'Evening Bhakts',
                'description': 'Evening Parayanam group for working professionals and devotees who gather after work for spiritual readings and discussions.'
            }
        ],
        # Delhi groups
        [
            {
                'name': 'Sai Seva Circle',
                'description': 'A group focused on combining Parayanam reading with community service activities, embodying Sai Baba\'s message of selfless service.'
            },
            {
                'name': 'Baba Bhajan Group',
                'description': 'Devotees who combine Parayanam reading with devotional singing and bhajan sessions, creating a spiritually uplifting atmosphere.'
            }
        ],
        # Bangalore groups
        [
            {
                'name': 'Shirdi Pilgrims',
                'description': 'A group of devotees who regularly visit Shirdi and organize group pilgrimages while maintaining consistent Parayanam practice.'
            },
            {
                'name': 'Sai Sadhana Group',
                'description': 'Focused on spiritual practice and meditation along with Parayanam reading, emphasizing inner transformation through Sai Baba\'s teachings.'
            }
        ]
    ]
    
    for i, community in enumerate(communities):
        for group_info in group_data[i]:
            group = Group(
                name=group_info['name'],
                description=group_info['description'],
                community_id=community.id,
                max_members=56,
                min_members=53
            )
            groups.append(group)
            db.session.add(group)
    
    db.session.flush()
    return groups


def create_admin_roles(users, communities, groups):
    """Create admin role assignments"""
    # Assign system super admin (first user)
    super_admin_role = AdminRole(
        user_id=users[0].id,
        role_type='system_super_admin'
    )
    db.session.add(super_admin_role)
    
    # Assign community super admins (users 1-3)
    for i, community in enumerate(communities):
        community_super_admin_role = AdminRole(
            user_id=users[i + 1].id,
            role_type='community_super_admin',
            community_id=community.id
        )
        db.session.add(community_super_admin_role)
    
    # Assign community admins (users 4-6)
    for i, community in enumerate(communities):
        community_admin_role = AdminRole(
            user_id=users[i + 4].id,
            role_type='community_admin',
            community_id=community.id
        )
        db.session.add(community_admin_role)
    
    # Assign group admins (5 per group, starting from user 7)
    admin_user_index = 7
    for group in groups:
        for j in range(5):  # 5 admins per group
            group_admin_role = AdminRole(
                user_id=users[admin_user_index].id,
                role_type='group_admin',
                community_id=group.community_id,
                group_id=group.id
            )
            db.session.add(group_admin_role)
            admin_user_index += 1


def create_group_memberships(users, groups):
    """Create group memberships"""
    # Start from regular devotees (skip system admin, community admins, and group admins)
    devotee_start_index = 37  # After all admin users
    
    for i, group in enumerate(groups):
        # Add 56 members to each group
        start_idx = devotee_start_index + (i * 56)
        end_idx = start_idx + 56
        
        for user_idx in range(start_idx, min(end_idx, len(users))):
            if user_idx < len(users):
                membership = GroupMembership(
                    user_id=users[user_idx].id,
                    group_id=group.id
                )
                db.session.add(membership)


def create_active_participants(groups):
    """Create active participants for each group (51 per group)"""
    for group in groups:
        # Get first 51 members of each group
        memberships = GroupMembership.query.filter_by(
            group_id=group.id,
            is_active=True
        ).limit(51).all()
        
        for membership in memberships:
            active_participant = ActiveParticipant(
                group_id=group.id,
                user_id=membership.user_id
            )
            db.session.add(active_participant)


def create_sample_reading_tasks(groups, users):
    """Create sample reading tasks"""
    reading_tasks = []
    
    task_templates = [
        {
            'name': 'Weekly Sai Parayanam - November 2024',
            'cycle_type': 'weekly',
            'deadline_days': 7
        },
        {
            'name': 'Monthly Devotional Reading',
            'cycle_type': 'monthly',
            'deadline_days': 30
        },
        {
            'name': 'Daily Sai Baba Teachings',
            'cycle_type': 'daily',
            'deadline_days': 1
        }
    ]
    
    for i, group in enumerate(groups):
        # Find a group admin to be the creator
        group_admin = AdminRole.query.filter_by(
            group_id=group.id,
            role_type='group_admin',
            is_active=True
        ).first()
        
        if group_admin:
            template = task_templates[i % len(task_templates)]
            task = ReadingTask(
                name=f"{template['name']} - {group.name}",
                group_id=group.id,
                cycle_type=template['cycle_type'],
                is_recurring=True,
                start_date=date.today() - timedelta(days=14),  # Started 2 weeks ago
                end_date=date.today() + timedelta(days=90),    # Ends in 3 months
                deadline_days=template['deadline_days'],
                created_by=group_admin.user_id
            )
            reading_tasks.append(task)
            db.session.add(task)
    
    db.session.flush()
    return reading_tasks


def create_reading_cycles_and_assignments(reading_tasks):
    """Create reading cycles and chapter assignments"""
    for task in reading_tasks:
        cycles_created = 0
        
        # Create multiple cycles based on task type
        if task.cycle_type == 'weekly':
            # Create 2 completed cycles and 1 active cycle
            for week in range(3):
                start_date = task.start_date + timedelta(days=week * 7)
                end_date = start_date + timedelta(days=6)
                
                if week < 2:
                    status = 'completed'
                else:
                    status = 'active'
                
                cycle = ReadingCycle(
                    reading_task_id=task.id,
                    cycle_number=week + 1,
                    start_date=start_date,
                    end_date=end_date,
                    status=status
                )
                db.session.add(cycle)
                db.session.flush()
                
                # Create assignments
                create_chapter_assignments_for_cycle(cycle, completed=(status == 'completed'))
                cycles_created += 1
        
        elif task.cycle_type == 'monthly':
            # Create 1 completed cycle and 1 active cycle
            for month in range(2):
                start_date = task.start_date + timedelta(days=month * 30)
                end_date = start_date + timedelta(days=29)
                
                status = 'completed' if month == 0 else 'active'
                
                cycle = ReadingCycle(
                    reading_task_id=task.id,
                    cycle_number=month + 1,
                    start_date=start_date,
                    end_date=end_date,
                    status=status
                )
                db.session.add(cycle)
                db.session.flush()
                
                create_chapter_assignments_for_cycle(cycle, completed=(status == 'completed'))
                cycles_created += 1
        
        elif task.cycle_type == 'daily':
            # Create 7 daily cycles (some completed, some active)
            for day in range(7):
                cycle_date = task.start_date + timedelta(days=day)
                
                status = 'completed' if day < 5 else 'active'
                
                cycle = ReadingCycle(
                    reading_task_id=task.id,
                    cycle_number=day + 1,
                    start_date=cycle_date,
                    end_date=cycle_date,
                    status=status
                )
                db.session.add(cycle)
                db.session.flush()
                
                create_chapter_assignments_for_cycle(cycle, completed=(status == 'completed'))
                cycles_created += 1


def create_chapter_assignments_for_cycle(cycle, completed=False):
    """Create chapter assignments for a specific cycle"""
    # Get active participants for the group
    active_participants = ActiveParticipant.query.filter_by(
        group_id=cycle.reading_task.group_id,
        is_active=True
    ).limit(51).all()
    
    if len(active_participants) < 51:
        print(f'Warning: Only {len(active_participants)} active participants found for group {cycle.reading_task.group_id}')
        return
    
    # Get all 51 chapters
    chapters = list(SAI_PARAYANAM_CHAPTERS.keys())
    
    # Shuffle participants for random assignment
    participants = active_participants.copy()
    random.shuffle(participants)
    
    # Create assignments
    for i, participant in enumerate(participants[:51]):
        chapter_number = chapters[i]
        chapter_name = SAI_PARAYANAM_CHAPTERS[chapter_number]
        
        # For completed cycles, randomly mark some as completed (80-95% completion rate)
        is_completed = completed and random.random() < 0.9
        
        assignment = ChapterAssignment(
            reading_cycle_id=cycle.id,
            user_id=participant.user_id,
            chapter_number=chapter_number,
            chapter_name=chapter_name,
            is_completed=is_completed,
            completed_at=datetime.utcnow() - timedelta(days=random.randint(1, 7)) if is_completed else None
        )
        
        db.session.add(assignment)


def print_seeding_summary():
    """Print a summary of seeded data"""
    print('\n📊 Seeding Summary:')
    print('=' * 50)
    
    # Count users by role
    system_admins = AdminRole.query.filter_by(role_type='system_super_admin').count()
    community_super_admins = AdminRole.query.filter_by(role_type='community_super_admin').count()
    community_admins = AdminRole.query.filter_by(role_type='community_admin').count()
    group_admins = AdminRole.query.filter_by(role_type='group_admin').count()
    total_users = User.query.count()
    regular_users = total_users - system_admins - community_super_admins - community_admins - group_admins
    
    print(f'👥 Users:')
    print(f'   • System Super Admins: {system_admins}')
    print(f'   • Community Super Admins: {community_super_admins}')
    print(f'   • Community Admins: {community_admins}')
    print(f'   • Group Admins: {group_admins}')
    print(f'   • Regular Devotees: {regular_users}')
    print(f'   • Total Users: {total_users}')
    
    # Count communities and groups
    communities = Community.query.count()
    groups = Group.query.count()
    memberships = GroupMembership.query.count()
    active_participants = ActiveParticipant.query.count()
    
    print(f'\n🏛️  Organization:')
    print(f'   • Communities: {communities}')
    print(f'   • Groups: {groups}')
    print(f'   • Group Memberships: {memberships}')
    print(f'   • Active Participants: {active_participants}')
    
    # Count reading tasks and cycles
    reading_tasks = ReadingTask.query.count()
    reading_cycles = ReadingCycle.query.count()
    chapter_assignments = ChapterAssignment.query.count()
    completed_assignments = ChapterAssignment.query.filter_by(is_completed=True).count()
    
    print(f'\n📖 Reading Activities:')
    print(f'   • Reading Tasks: {reading_tasks}')
    print(f'   • Reading Cycles: {reading_cycles}')
    print(f'   • Chapter Assignments: {chapter_assignments}')
    print(f'   • Completed Assignments: {completed_assignments}')
    
    completion_rate = (completed_assignments / chapter_assignments * 100) if chapter_assignments > 0 else 0
    print(f'   • Overall Completion Rate: {completion_rate:.1f}%')
    
    print('\n🎯 Sample Login Credentials:')
    print('   • System Super Admin: superadmin@saiparayanam.org')
    print('   • Mumbai Community Admin: mumbai.admin@saiparayanam.org')
    print('   • Group Admin: groupadmin1@saiparayanam.org')
    print('   • Regular Devotee: devotee1@saiparayanam.org')


if __name__ == '__main__':
    # Create app and run seeding
    app = create_app()
    
    with app.app_context():
        # Check if database is already seeded
        if User.query.count() > 0:
            response = input('Database already contains data. Reset and reseed? (y/N): ')
            if response.lower() == 'y':
                print('Resetting database...')
                db.drop_all()
                db.create_all()
            else:
                print('Seeding cancelled.')
                sys.exit(0)
        
        seed_database()