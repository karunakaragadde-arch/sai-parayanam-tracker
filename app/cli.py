"""
CLI commands for Sai Parayanam Tracker
"""
import click
from flask.cli import with_appcontext
from datetime import datetime, date, timedelta
import random
from app import db
from app.models import (
    User, Community, Group, GroupMembership, AdminRole, 
    ReadingTask, ReadingCycle, ChapterAssignment, ActiveParticipant
)
from app.utils.constants import SAI_PARAYANAM_CHAPTERS


def register_commands(app):
    """Register CLI commands with the Flask app"""
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_db_command)
    app.cli.add_command(reset_db_command)
    app.cli.add_command(process_recurring_tasks_command)


@click.command()
@with_appcontext
def init_db_command():
    """Initialize the database."""
    db.create_all()
    click.echo('Initialized the database.')


@click.command()
@with_appcontext
def seed_db_command():
    """Seed the database with sample data for development."""
    click.echo('Seeding database with sample data...')
    
    try:
        # Create sample users
        users = create_sample_users()
        click.echo(f'Created {len(users)} sample users.')
        
        # Create sample communities
        communities = create_sample_communities()
        click.echo(f'Created {len(communities)} sample communities.')
        
        # Create sample groups
        groups = create_sample_groups(communities)
        click.echo(f'Created {len(groups)} sample groups.')
        
        # Create admin roles
        create_admin_roles(users, communities, groups)
        click.echo('Created admin roles.')
        
        # Create group memberships
        create_group_memberships(users, groups)
        click.echo('Created group memberships.')
        
        # Create active participants
        create_active_participants(groups)
        click.echo('Created active participants.')
        
        # Create sample reading tasks
        reading_tasks = create_sample_reading_tasks(groups, users)
        click.echo(f'Created {len(reading_tasks)} sample reading tasks.')
        
        # Create reading cycles and assignments
        create_reading_cycles_and_assignments(reading_tasks)
        click.echo('Created reading cycles and chapter assignments.')
        
        db.session.commit()
        click.echo('Database seeded successfully!')
        
    except Exception as e:
        db.session.rollback()
        click.echo(f'Error seeding database: {str(e)}')
        raise


@click.command()
@with_appcontext
def reset_db_command():
    """Reset the database by dropping and recreating all tables."""
    click.echo('Resetting database...')
    db.drop_all()
    db.create_all()
    click.echo('Database reset complete.')


def create_sample_users():
    """Create sample users for development"""
    users = []
    
    # Create system super admin
    super_admin = User(
        google_id='super_admin_001',
        email='superadmin@example.com',
        name='System Super Admin',
        profile_picture='https://example.com/avatar1.jpg'
    )
    users.append(super_admin)
    
    # Create community admins
    for i in range(1, 4):
        community_admin = User(
            google_id=f'community_admin_{i:03d}',
            email=f'communityadmin{i}@example.com',
            name=f'Community Admin {i}',
            profile_picture=f'https://example.com/avatar{i+1}.jpg'
        )
        users.append(community_admin)
    
    # Create group admins (5 per group, 2 groups = 10 admins)
    for i in range(1, 11):
        group_admin = User(
            google_id=f'group_admin_{i:03d}',
            email=f'groupadmin{i}@example.com',
            name=f'Group Admin {i}',
            profile_picture=f'https://example.com/avatar{i+10}.jpg'
        )
        users.append(group_admin)
    
    # Create regular devotees (enough for 2 groups with 56 members each)
    for i in range(1, 113):
        devotee = User(
            google_id=f'devotee_{i:03d}',
            email=f'devotee{i}@example.com',
            name=f'Devotee {i}',
            profile_picture=f'https://example.com/avatar{i+20}.jpg'
        )
        users.append(devotee)
    
    # Add all users to database
    for user in users:
        db.session.add(user)
    
    db.session.flush()  # Get IDs
    return users


def create_sample_communities():
    """Create sample communities"""
    communities = []
    
    community_names = [
        'Shirdi Sai Devotees Mumbai',
        'Sai Baba Bhakts Delhi',
        'Sai Seva Samiti Bangalore'
    ]
    
    for i, name in enumerate(community_names):
        community = Community(
            name=name,
            description=f'A community of devoted Sai Baba followers in {name.split()[-1]}. We come together to read and share the teachings of our beloved Sai Baba through regular Parayanam sessions.'
        )
        communities.append(community)
        db.session.add(community)
    
    db.session.flush()
    return communities


def create_sample_groups(communities):
    """Create sample groups within communities"""
    groups = []
    
    group_names = [
        ['Morning Devotees', 'Evening Bhakts'],
        ['Sai Seva Circle', 'Baba Bhajan Group'],
        ['Shirdi Pilgrims', 'Sai Sadhana Group']
    ]
    
    for i, community in enumerate(communities):
        for j, group_name in enumerate(group_names[i]):
            group = Group(
                name=group_name,
                description=f'A dedicated group of Sai devotees who gather regularly for Parayanam reading and spiritual discussions.',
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
    # Assign system super admin
    super_admin_role = AdminRole(
        user_id=users[0].id,  # First user is super admin
        role_type='system_super_admin'
    )
    db.session.add(super_admin_role)
    
    # Assign community admins
    for i, community in enumerate(communities):
        community_admin_role = AdminRole(
            user_id=users[i + 1].id,  # Users 1-3 are community admins
            role_type='community_admin',
            community_id=community.id
        )
        db.session.add(community_admin_role)
    
    # Assign group admins (5 per group)
    admin_user_index = 4  # Start after super admin and community admins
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
    # Start from regular devotees (skip admins)
    devotee_start_index = 14  # After super admin, community admins, and group admins
    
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
    
    task_names = [
        'Weekly Sai Parayanam - November 2024',
        'Monthly Devotional Reading',
        'Daily Sai Baba Teachings'
    ]
    
    cycle_types = ['weekly', 'monthly', 'daily']
    
    for i, group in enumerate(groups[:3]):  # Create tasks for first 3 groups
        # Find a group admin to be the creator
        group_admin = AdminRole.query.filter_by(
            group_id=group.id,
            role_type='group_admin',
            is_active=True
        ).first()
        
        if group_admin:
            task = ReadingTask(
                name=task_names[i % len(task_names)],
                group_id=group.id,
                cycle_type=cycle_types[i % len(cycle_types)],
                is_recurring=True,
                start_date=date.today() - timedelta(days=7),
                end_date=date.today() + timedelta(days=90),
                deadline_days=7,
                created_by=group_admin.user_id
            )
            reading_tasks.append(task)
            db.session.add(task)
    
    db.session.flush()
    return reading_tasks


def create_reading_cycles_and_assignments(reading_tasks):
    """Create reading cycles and chapter assignments"""
    for task in reading_tasks:
        # Create current cycle
        current_cycle = ReadingCycle(
            reading_task_id=task.id,
            cycle_number=1,
            start_date=task.start_date,
            end_date=task.start_date + timedelta(days=task.deadline_days - 1),
            status='active'
        )
        db.session.add(current_cycle)
        db.session.flush()
        
        # Create chapter assignments for this cycle
        create_chapter_assignments_for_cycle(current_cycle)
        
        # Create a completed cycle (previous week)
        if task.cycle_type == 'weekly':
            previous_cycle = ReadingCycle(
                reading_task_id=task.id,
                cycle_number=0,
                start_date=task.start_date - timedelta(days=7),
                end_date=task.start_date - timedelta(days=1),
                status='completed'
            )
            db.session.add(previous_cycle)
            db.session.flush()
            
            # Create assignments for previous cycle (all completed)
            create_chapter_assignments_for_cycle(previous_cycle, completed=True)


def create_chapter_assignments_for_cycle(cycle, completed=False):
    """Create chapter assignments for a specific cycle"""
    # Get active participants for the group
    active_participants = ActiveParticipant.query.filter_by(
        group_id=cycle.reading_task.group_id,
        is_active=True
    ).limit(51).all()
    
    if len(active_participants) < 51:
        click.echo(f'Warning: Only {len(active_participants)} active participants found for group {cycle.reading_task.group_id}')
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
        
        assignment = ChapterAssignment(
            reading_cycle_id=cycle.id,
            user_id=participant.user_id,
            chapter_number=chapter_number,
            chapter_name=chapter_name,
            is_completed=completed,
            completed_at=datetime.utcnow() if completed else None
        )
        
        db.session.add(assignment)


@click.command()
@with_appcontext
def process_recurring_tasks_command():
    """Process recurring reading tasks and create new cycles as needed."""
    click.echo('Processing recurring reading tasks...')
    
    try:
        # Get all active recurring reading tasks
        recurring_tasks = ReadingTask.query.filter_by(
            is_recurring=True,
            is_active=True
        ).all()
        
        created_cycles = 0
        terminated_tasks = 0
        
        for task in recurring_tasks:
            # Check if task should be terminated (past end date)
            if task.end_date and date.today() > task.end_date:
                task.is_active = False
                terminated_tasks += 1
                click.echo(f'Terminated task: {task.name} (past end date)')
                continue
            
            # Check if new cycle should be created
            if task.should_create_next_cycle():
                try:
                    new_cycle = task.create_next_cycle()
                    if new_cycle:
                        created_cycles += 1
                        click.echo(f'Created cycle {new_cycle.cycle_number} for task: {task.name}')
                except Exception as e:
                    click.echo(f'Error creating cycle for task {task.name}: {str(e)}')
                    continue
        
        # Update cycle statuses
        update_cycle_statuses()
        
        db.session.commit()
        
        click.echo(f'Processing complete:')
        click.echo(f'  - Created {created_cycles} new cycles')
        click.echo(f'  - Terminated {terminated_tasks} expired tasks')
        
    except Exception as e:
        db.session.rollback()
        click.echo(f'Error processing recurring tasks: {str(e)}')
        raise


def update_cycle_statuses():
    """Update the status of all active reading cycles based on current date"""
    active_cycles = ReadingCycle.query.filter_by(is_active=True).all()
    
    for cycle in active_cycles:
        old_status = cycle.status
        cycle.update_status()
        
        if old_status != cycle.status:
            click.echo(f'Updated cycle {cycle.id} status: {old_status} -> {cycle.status}')