"""
User model for Sai Parayanam Tracker
"""
from datetime import datetime
from flask_login import UserMixin
from app import db


class User(UserMixin, db.Model):
    """User model with Google OAuth integration"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    google_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    profile_picture = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships - will be populated by other models
    group_memberships = db.relationship('GroupMembership', back_populates='user', lazy='dynamic')
    chapter_assignments = db.relationship('ChapterAssignment', back_populates='user', lazy='dynamic')
    admin_roles = db.relationship('AdminRole', back_populates='user', lazy='dynamic')
    
    def __repr__(self):
        return f'<User {self.name} ({self.email})>'
    
    def get_active_group_memberships(self):
        """Get active group memberships for this user"""
        return self.group_memberships.filter_by(is_active=True).all()
    
    def get_group_count(self):
        """Get count of active groups user belongs to"""
        return self.group_memberships.filter_by(is_active=True).count()
    
    def can_join_group(self):
        """Check if user can join another group (max 3 groups)"""
        from config import Config
        return self.get_group_count() < Config.MAX_GROUPS_PER_USER
    
    def has_admin_role(self, role_type=None, community_id=None, group_id=None):
        """Check if user has specific admin role"""
        query = self.admin_roles.filter_by(is_active=True)
        
        if role_type:
            query = query.filter_by(role_type=role_type)
        if community_id:
            query = query.filter_by(community_id=community_id)
        if group_id:
            query = query.filter_by(group_id=group_id)
            
        return query.first() is not None
    
    def is_system_super_admin(self):
        """Check if user is a system super administrator"""
        return self.has_admin_role('system_super_admin')
    
    def is_community_admin(self, community_id=None):
        """Check if user is a community admin or super admin"""
        return (self.has_admin_role('community_admin', community_id=community_id) or 
                self.has_admin_role('community_super_admin', community_id=community_id))
    
    def is_group_admin(self, group_id=None):
        """Check if user is a group administrator"""
        return self.has_admin_role('group_admin', group_id=group_id)
    
    def get_admin_communities(self):
        """Get list of community IDs where user has admin access"""
        community_ids = set()
        
        # System super admins have access to all communities
        if self.is_system_super_admin():
            from app.models.community import Community
            return [c.id for c in Community.query.filter_by(is_active=True).all()]
        
        # Get communities where user has admin roles
        for role in self.admin_roles.filter_by(is_active=True):
            if role.community_id and role.role_type in ['community_super_admin', 'community_admin']:
                community_ids.add(role.community_id)
        
        return list(community_ids)
    
    def get_admin_groups(self):
        """Get list of group IDs where user has admin access"""
        group_ids = set()
        
        # System super admins have access to all groups
        if self.is_system_super_admin():
            from app.models.group import Group
            return [g.id for g in Group.query.filter_by(is_active=True).all()]
        
        # Get groups where user has direct admin access
        for role in self.admin_roles.filter_by(is_active=True):
            if role.group_id and role.role_type == 'group_admin':
                group_ids.add(role.group_id)
            elif role.community_id and role.role_type in ['community_super_admin', 'community_admin']:
                # Community admins have access to all groups in their community
                from app.models.group import Group
                community_groups = Group.query.filter_by(
                    community_id=role.community_id,
                    is_active=True
                ).all()
                group_ids.update(g.id for g in community_groups)
        
        return list(group_ids)
    
    def get_role_display_name(self):
        """Get the highest role display name for the user"""
        if self.is_system_super_admin():
            return 'System Super Administrator'
        
        roles = self.admin_roles.filter_by(is_active=True).all()
        if not roles:
            return 'Member'
        
        # Priority order for role display
        role_priority = {
            'community_super_admin': 3,
            'community_admin': 2,
            'group_admin': 1
        }
        
        highest_role = max(roles, key=lambda r: role_priority.get(r.role_type, 0))
        
        role_names = {
            'community_super_admin': 'Community Super Administrator',
            'community_admin': 'Community Administrator',
            'group_admin': 'Group Administrator'
        }
        
        return role_names.get(highest_role.role_type, 'Member')