"""
Group models for Sai Parayanam Tracker
"""
from datetime import datetime
from app import db


class Group(db.Model):
    """Group model - contains devotees within a community"""
    __tablename__ = 'groups'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False)
    max_members = db.Column(db.Integer, default=56, nullable=False)
    min_members = db.Column(db.Integer, default=53, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    community = db.relationship('Community', back_populates='groups')
    memberships = db.relationship('GroupMembership', back_populates='group', lazy='dynamic')
    reading_tasks = db.relationship('ReadingTask', back_populates='group', lazy='dynamic')
    active_participants = db.relationship('ActiveParticipant', back_populates='group', lazy='dynamic')
    
    def __repr__(self):
        return f'<Group {self.name} in {self.community.name}>'
    
    def get_active_memberships(self):
        """Get all active memberships for this group"""
        return self.memberships.filter_by(is_active=True).all()
    
    def get_member_count(self):
        """Get count of active members in this group"""
        return self.memberships.filter_by(is_active=True).count()
    
    def is_full(self):
        """Check if group is at maximum capacity"""
        return self.get_member_count() >= self.max_members
    
    def has_space(self):
        """Check if group has space for new members"""
        return self.get_member_count() < self.max_members
    
    def can_user_join(self, user):
        """Check if a specific user can join this group"""
        if not self.has_space():
            return False, "Group is full"
        
        if not user.can_join_group():
            return False, "User has reached maximum group limit"
        
        # Check if user is already a member
        existing_membership = self.memberships.filter_by(
            user_id=user.id, 
            is_active=True
        ).first()
        
        if existing_membership:
            return False, "User is already a member of this group"
        
        return True, "User can join group"
    
    def get_group_admins(self):
        """Get all group administrators"""
        from app.models.admin import AdminRole
        return AdminRole.query.filter_by(
            group_id=self.id,
            role_type='group_admin',
            is_active=True
        ).all()
    
    def get_active_participants_count(self):
        """Get count of active participants selected for reading tasks"""
        return self.active_participants.filter_by(is_active=True).count()


class GroupMembership(db.Model):
    """Many-to-many relationship between Users and Groups"""
    __tablename__ = 'group_memberships'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('groups.id'), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    user = db.relationship('User', back_populates='group_memberships')
    group = db.relationship('Group', back_populates='memberships')
    
    # Constraints
    __table_args__ = (
        db.UniqueConstraint('user_id', 'group_id', name='unique_user_group_membership'),
    )
    
    def __repr__(self):
        return f'<GroupMembership {self.user.name} in {self.group.name}>'
    
    def deactivate(self):
        """Deactivate this membership (user leaves group)"""
        self.is_active = False
        
        # Also deactivate active participant status if exists
        active_participant = ActiveParticipant.query.filter_by(
            user_id=self.user_id,
            group_id=self.group_id,
            is_active=True
        ).first()
        
        if active_participant:
            active_participant.is_active = False


class ActiveParticipant(db.Model):
    """Tracks the 51 selected active participants per group for reading tasks"""
    __tablename__ = 'active_participants'
    
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('groups.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    selected_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    group = db.relationship('Group', back_populates='active_participants')
    user = db.relationship('User')
    
    # Constraints
    __table_args__ = (
        db.UniqueConstraint('group_id', 'user_id', name='unique_group_active_participant'),
    )
    
    def __repr__(self):
        return f'<ActiveParticipant {self.user.name} in {self.group.name}>'