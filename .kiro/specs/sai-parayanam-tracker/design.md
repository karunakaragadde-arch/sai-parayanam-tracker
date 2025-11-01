# Design Document

## Overview

The Sai Parayanam Tracker is a hierarchical web-based system built with Python that manages recurring Sai Parayanam reading tasks among devotees of Sri Shirdi Sai Baba. The system follows a three-tier organizational structure: Communities contain Groups, and Groups contain Users (devotees). The application supports Google OAuth authentication, automated chapter assignments, email notifications, and comprehensive reporting across multiple administrative levels.

## Architecture

### System Architecture

The application follows a layered architecture pattern:

```
┌─────────────────────────────────────────┐
│           Presentation Layer            │
│  (Web UI - Flask Templates/React)       │
├─────────────────────────────────────────┤
│           Application Layer             │
│     (Flask Routes & Business Logic)     │
├─────────────────────────────────────────┤
│            Service Layer                │
│  (Authentication, Email, Scheduling)    │
├─────────────────────────────────────────┤
│             Data Layer                  │
│        (SQLAlchemy ORM)                 │
├─────────────────────────────────────────┤
│           Database Layer                │
│         (PostgreSQL)                    │
└─────────────────────────────────────────┘
```

### Technology Stack

- **Backend Framework**: Flask (Python)
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy
- **Authentication**: Google OAuth 2.0
- **Email Service**: SMTP/SendGrid
- **Task Scheduling**: Celery with Redis
- **Frontend**: Flask Templates with Bootstrap (or React for SPA)
w- **Deployment**: Docker containers

### Organizational Hierarchy

```
System Super Administrators (25)
    ↓
Communities (Multiple)
    ↓ (managed by Community Super Admins & Community Admins)
Groups (Multiple per Community, 53-56 members each)
    ↓ (managed by Group Admins - 5 per group)
Users/Devotees (53-56 per group, max 3 groups per user)
    ↓
Reading Tasks & Chapter Assignments
```

## Components and Interfaces

### Core Components

#### 1. Authentication Service
- **Google OAuth Integration**: Handles user authentication via Google accounts
- **Role Management**: Manages user roles and permissions across the hierarchy
- **Session Management**: Maintains user sessions and security

#### 2. Community Management Service
- **Community CRUD**: Create, read, update, delete communities
- **Community Admin Assignment**: Manage community-level administrators
- **Community Reporting**: Generate community-wide analytics

#### 3. Group Management Service
- **Group CRUD**: Create, read, update, delete groups within communities
- **Membership Management**: Handle user joining/leaving groups
- **Active Participant Selection**: Manage the 51 active participants per group

#### 4. Reading Task Service
- **Task Creation**: Create one-time or recurring reading tasks
- **Chapter Assignment**: Automatically assign 51 chapters to selected participants
- **Task Scheduling**: Handle recurring task generation
- **Manual Reassignment**: Allow admins to reassign chapters when needed

#### 5. Notification Service
- **Email Reminders**: Send automated reminders 2 days before deadlines
- **Custom Notifications**: Allow admins to send custom messages
- **Delivery Tracking**: Track email delivery status and retry failures

#### 6. Reporting Service
- **Progress Tracking**: Monitor completion status across all levels
- **Analytics Dashboard**: Provide insights on participation and completion rates
- **Alert System**: Generate alerts for delayed completions

### API Interfaces

#### Authentication Endpoints
```
POST /auth/google/login     - Initiate Google OAuth
GET  /auth/google/callback  - Handle OAuth callback
POST /auth/logout          - User logout
GET  /auth/profile         - Get current user profile
```

#### Community Management Endpoints
```
GET    /api/communities              - List all communities
POST   /api/communities              - Create new community
GET    /api/communities/{id}         - Get community details
PUT    /api/communities/{id}         - Update community
DELETE /api/communities/{id}         - Delete community
GET    /api/communities/{id}/groups  - List groups in community
```

#### Group Management Endpoints
```
GET    /api/groups                   - List accessible groups
POST   /api/groups                   - Create new group
GET    /api/groups/{id}              - Get group details
PUT    /api/groups/{id}              - Update group
DELETE /api/groups/{id}              - Delete group
POST   /api/groups/{id}/join         - Join group
POST   /api/groups/{id}/leave        - Leave group
GET    /api/groups/{id}/members      - List group members
PUT    /api/groups/{id}/active       - Update active participants
```

#### Reading Task Endpoints
```
GET    /api/reading-tasks            - List reading tasks
POST   /api/reading-tasks            - Create new reading task
GET    /api/reading-tasks/{id}       - Get task details
PUT    /api/reading-tasks/{id}       - Update task
DELETE /api/reading-tasks/{id}       - Delete task
POST   /api/reading-tasks/{id}/assign - Manual chapter reassignment
PUT    /api/assignments/{id}/complete - Mark chapter as completed
```

## Data Models

### User Model
```python
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    google_id = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    profile_picture = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    group_memberships = db.relationship('GroupMembership', back_populates='user')
    chapter_assignments = db.relationship('ChapterAssignment', back_populates='user')
    admin_roles = db.relationship('AdminRole', back_populates='user')
```

### Community Model
```python
class Community(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    groups = db.relationship('Group', back_populates='community')
    admin_roles = db.relationship('AdminRole', back_populates='community')
```

### Group Model
```python
class Group(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    community_id = db.Column(db.Integer, db.ForeignKey('community.id'), nullable=False)
    max_members = db.Column(db.Integer, default=56)
    min_members = db.Column(db.Integer, default=53)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    community = db.relationship('Community', back_populates='groups')
    memberships = db.relationship('GroupMembership', back_populates='group')
    reading_tasks = db.relationship('ReadingTask', back_populates='group')
    active_participants = db.relationship('ActiveParticipant', back_populates='group')
```

### GroupMembership Model
```python
class GroupMembership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    user = db.relationship('User', back_populates='group_memberships')
    group = db.relationship('Group', back_populates='memberships')
    
    # Constraints
    __table_args__ = (db.UniqueConstraint('user_id', 'group_id'),)
```

### ActiveParticipant Model
```python
class ActiveParticipant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    selected_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    group = db.relationship('Group', back_populates='active_participants')
    user = db.relationship('User')
    
    # Constraints
    __table_args__ = (db.UniqueConstraint('group_id', 'user_id'),)
```

### ReadingTask Model
```python
class ReadingTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    cycle_type = db.Column(db.Enum('daily', 'weekly', 'monthly'), nullable=False)
    is_recurring = db.Column(db.Boolean, default=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)  # For recurring tasks
    deadline_days = db.Column(db.Integer, default=7)  # Days to complete
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    group = db.relationship('Group', back_populates='reading_tasks')
    creator = db.relationship('User')
    reading_cycles = db.relationship('ReadingCycle', back_populates='reading_task')
```

### ReadingCycle Model
```python
class ReadingCycle(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reading_task_id = db.Column(db.Integer, db.ForeignKey('reading_task.id'), nullable=False)
    cycle_number = db.Column(db.Integer, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Enum('pending', 'active', 'completed', 'overdue'), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    reading_task = db.relationship('ReadingTask', back_populates='reading_cycles')
    chapter_assignments = db.relationship('ChapterAssignment', back_populates='reading_cycle')
```

### ChapterAssignment Model
```python
class ChapterAssignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reading_cycle_id = db.Column(db.Integer, db.ForeignKey('reading_cycle.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    chapter_number = db.Column(db.Integer, nullable=False)  # 1-51
    chapter_name = db.Column(db.String(100), nullable=False)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    is_completed = db.Column(db.Boolean, default=False)
    
    # Relationships
    reading_cycle = db.relationship('ReadingCycle', back_populates='chapter_assignments')
    user = db.relationship('User', back_populates='chapter_assignments')
```

### AdminRole Model
```python
class AdminRole(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    role_type = db.Column(db.Enum('system_super_admin', 'community_super_admin', 
                                 'community_admin', 'group_admin'), nullable=False)
    community_id = db.Column(db.Integer, db.ForeignKey('community.id'))  # Null for system admins
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'))  # Null for non-group admins
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    user = db.relationship('User', back_populates='admin_roles')
    community = db.relationship('Community', back_populates='admin_roles')
    group = db.relationship('Group')
```

## Error Handling

### Exception Hierarchy
```python
class SaiParayanamException(Exception):
    """Base exception for the application"""
    pass

class AuthenticationError(SaiParayanamException):
    """Authentication related errors"""
    pass

class AuthorizationError(SaiParayanamException):
    """Authorization/permission related errors"""
    pass

class ValidationError(SaiParayanamException):
    """Data validation errors"""
    pass

class BusinessLogicError(SaiParayanamException):
    """Business rule violations"""
    pass

class ExternalServiceError(SaiParayanamException):
    """External service integration errors"""
    pass
```

### Error Response Format
```json
{
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "User cannot join more than 3 groups",
        "details": {
            "field": "group_membership",
            "current_count": 3,
            "max_allowed": 3
        },
        "timestamp": "2024-11-01T10:30:00Z"
    }
}
```

### Global Error Handlers
- **404 Not Found**: Custom page with navigation options
- **403 Forbidden**: Clear message about insufficient permissions
- **500 Internal Server Error**: Generic error page with support contact
- **Validation Errors**: Field-specific error messages
- **Business Logic Errors**: User-friendly explanations

## Testing Strategy

### Unit Testing
- **Models**: Test all model methods, relationships, and constraints
- **Services**: Test business logic in isolation with mocked dependencies
- **Utilities**: Test helper functions and data transformations
- **Validators**: Test all validation rules and edge cases

### Integration Testing
- **API Endpoints**: Test complete request/response cycles
- **Database Operations**: Test complex queries and transactions
- **External Services**: Test Google OAuth and email service integration
- **Background Tasks**: Test Celery task execution

### End-to-End Testing
- **User Workflows**: Test complete user journeys from login to task completion
- **Admin Workflows**: Test administrative functions across all levels
- **Cross-browser Testing**: Ensure compatibility across major browsers
- **Mobile Responsiveness**: Test on various device sizes

### Performance Testing
- **Load Testing**: Test system behavior under expected user loads
- **Database Performance**: Test query performance with large datasets
- **Email Delivery**: Test bulk email sending capabilities
- **Concurrent Users**: Test system stability with multiple simultaneous users

### Test Data Management
- **Fixtures**: Predefined test data for consistent testing
- **Factories**: Dynamic test data generation using Factory Boy
- **Database Seeding**: Scripts to populate test databases
- **Data Cleanup**: Automated cleanup after test execution

### Testing Tools
- **pytest**: Primary testing framework
- **pytest-flask**: Flask-specific testing utilities
- **Factory Boy**: Test data generation
- **pytest-cov**: Code coverage reporting
- **Selenium**: End-to-end browser testing
- **locust**: Performance and load testing