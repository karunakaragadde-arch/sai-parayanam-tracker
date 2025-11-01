# Database Migration and Seeding Scripts

This directory contains scripts for managing database migrations and seeding sample data for the Sai Parayanam Tracker application.

## Files

- `migrate_database.py` - Database migration utility
- `seed_database.py` - Sample data seeding script
- `README.md` - This documentation file

## Prerequisites

- Python 3.11+
- Flask application properly configured
- Database connection configured in `config.py`
- All required dependencies installed (`pip install -r requirements.txt`)

## Database Migration

### Using Flask CLI (Recommended)

```bash
# Initialize migrations (first time only)
py -m flask db init

# Create a new migration
py -m flask db migrate -m "Description of changes"

# Apply migrations
py -m flask db upgrade

# Check current migration status
py -m flask db current

# View migration history
py -m flask db history
```

### Using Migration Script

```bash
# Apply pending migrations
python scripts/migrate_database.py migrate

# Check migration status
python scripts/migrate_database.py status

# Create new migration
python scripts/migrate_database.py create -m "Description of changes"
```

## Database Seeding

### Using Flask CLI

```bash
# Seed database with sample data
py -m flask seed-db

# Reset database (drop all tables and recreate)
py -m flask reset-db

# Initialize empty database
py -m flask init-db
```

### Using Seeding Script

```bash
# Run the seeding script directly
python scripts/seed_database.py
```

The seeding script will:
1. Check if data already exists
2. Prompt for confirmation if resetting is needed
3. Create comprehensive sample data
4. Display a summary of created data

## Sample Data Overview

The seeding process creates:

### Users (373 total)
- **1 System Super Admin**: Full system access
- **3 Community Super Admins**: One per community with elevated permissions
- **3 Community Admins**: One per community with standard admin permissions
- **30 Group Admins**: 5 per group (6 groups total)
- **336 Regular Devotees**: 56 per group for full membership

### Organization Structure
- **3 Communities**: Mumbai, Delhi, Bangalore
- **6 Groups**: 2 per community (Morning/Evening, Seva/Bhajan, Pilgrims/Sadhana)
- **336 Group Memberships**: Full membership for all groups
- **306 Active Participants**: 51 per group for reading assignments

### Reading Activities
- **6 Reading Tasks**: One per group with different cycle types
- **Multiple Reading Cycles**: Historical and active cycles
- **Chapter Assignments**: Complete assignments with realistic completion rates

## Sample Login Credentials

For testing purposes, you can use these email addresses:

- **System Super Admin**: `superadmin@saiparayanam.org`
- **Community Super Admin**: `mumbai.superadmin@saiparayanam.org`
- **Community Admin**: `mumbai.admin@saiparayanam.org`
- **Group Admin**: `groupadmin1@saiparayanam.org`
- **Regular Devotee**: `devotee1@saiparayanam.org`

## Database Schema

The migration creates the following tables:

1. **users** - User accounts with Google OAuth integration
2. **communities** - Top-level organization units
3. **groups** - Groups within communities
4. **group_memberships** - User-group relationships
5. **active_participants** - Selected participants for reading tasks
6. **admin_roles** - Administrative role assignments
7. **reading_tasks** - Reading task configurations
8. **reading_cycles** - Individual reading cycle instances
9. **chapter_assignments** - Chapter assignments to users

## Key Relationships

```
Communities (1) → (Many) Groups
Groups (1) → (Many) GroupMemberships → (Many) Users
Groups (1) → (Many) ActiveParticipants → (Many) Users
Groups (1) → (Many) ReadingTasks
ReadingTasks (1) → (Many) ReadingCycles
ReadingCycles (1) → (Many) ChapterAssignments → (Many) Users
Users (1) → (Many) AdminRoles
```

## Constraints and Business Rules

- **Users**: Maximum 3 group memberships per user
- **Groups**: 53-56 members per group, exactly 5 admins per group
- **Active Participants**: Exactly 51 per group
- **Chapter Assignments**: 51 chapters assigned per reading cycle
- **Admin Roles**: Maximum 25 system super admins
- **Combined Chapters**: Chapters 16&17, 18&19, 43&44 treated as single units

## Troubleshooting

### Migration Issues

1. **"No such command 'db'"**: Ensure Flask-Migrate is installed and imported
2. **"Target database is not up to date"**: Run `flask db upgrade` first
3. **"Can't locate revision"**: Check migrations/versions directory exists

### Seeding Issues

1. **"IntegrityError"**: Database may already contain data, use reset option
2. **"Not enough active participants"**: Ensure group memberships are created first
3. **"Foreign key constraint"**: Check that parent records exist before children

### General Issues

1. **"No module named 'app'"**: Ensure you're running from the project root
2. **"Database connection error"**: Check DATABASE_URL in environment
3. **"Permission denied"**: Ensure database file/directory is writable

## Development Workflow

1. **Initial Setup**:
   ```bash
   py -m flask db init
   py -m flask db migrate -m "Initial migration"
   py -m flask db upgrade
   py -m flask seed-db
   ```

2. **After Model Changes**:
   ```bash
   py -m flask db migrate -m "Description of changes"
   py -m flask db upgrade
   ```

3. **Reset for Testing**:
   ```bash
   py -m flask reset-db
   py -m flask seed-db
   ```

## Production Considerations

- Never run seeding scripts in production
- Always backup database before migrations
- Test migrations on staging environment first
- Use environment-specific configuration
- Monitor migration performance on large datasets

## Support

For issues with migrations or seeding:
1. Check the Flask-Migrate documentation
2. Verify database connection and permissions
3. Review migration files for conflicts
4. Check application logs for detailed error messages