"""
Admin role model for Sai Parayanam Tracker
"""
from datetime import datetime
from app import db


class AdminRole(db.Model):
    """Admin role model for managing permissions across the system hierarchy"""
    __tablename__ = 'admin_roles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    role_type = db.Column(
        db.Enum('system_super_admin', 'community_super_admin', 'community_admin', 'group_admin', 
                name='admin_role_types'), 
        nullable=False
    )
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=True)  # Null for system admins
    group_id = db.Column(db.Integer, db.ForeignKey('groups.id'), nullable=True)  # Null for non-group admins
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    user = db.relationship('User', back_populates='admin_roles')
    community = db.relationship('Community', back_populates='admin_roles')
    group = db.relationship('Group')
    
    def __repr__(self):
        scope = ""
        if self.group_id:
            scope = f" for Group {self.group_id}"
        elif self.community_id:
            scope = f" for Community {self.community_id}"
        return f'<AdminRole {self.user.name} as {self.role_type}{scope}>'
    
    def get_scope_description(self):
        """Get human-readable description of admin scope"""
        if self.role_type == 'system_super_admin':
            return "System-wide access"
        elif self.role_type == 'community_super_admin':
            return f"Super admin for {self.community.name}"
        elif self.role_type == 'community_admin':
            return f"Admin for {self.community.name}"
        elif self.role_type == 'group_admin':
            return f"Admin for {self.group.name} in {self.group.community.name}"
        return "Unknown scope"
    
    def can_manage_community(self, community_id):
        """Check if this role can manage a specific community"""
        if self.role_type == 'system_super_admin':
            return True
        
        if self.role_type in ['community_super_admin', 'community_admin']:
            return self.community_id == community_id
        
        return False
    
    def can_manage_group(self, group_id):
        """Check if this role can manage a specific group"""
        if self.role_type == 'system_super_admin':
            return True
        
        if self.role_type == 'group_admin':
            return self.group_id == group_id
        
        # Community admins can manage groups in their community
        if self.role_type in ['community_super_admin', 'community_admin']:
            from app.models.group import Group
            group = Group.query.get(group_id)
            return group and group.community_id == self.community_id
        
        return False
    
    def can_assign_role(self, target_role_type, target_community_id=None, target_group_id=None):
        """Check if this role can assign another role"""
        # System super admins can assign any role
        if self.role_type == 'system_super_admin':
            return True
        
        # Community super admins can assign community and group admins in their community
        if self.role_type == 'community_super_admin':
            if target_role_type in ['community_admin', 'group_admin']:
                if target_role_type == 'community_admin':
                    return target_community_id == self.community_id
                elif target_role_type == 'group_admin':
                    from app.models.group import Group
                    group = Group.query.get(target_group_id)
                    return group and group.community_id == self.community_id
        
        # Community admins can assign group admins in their community
        if self.role_type == 'community_admin':
            if target_role_type == 'group_admin':
                from app.models.group import Group
                group = Group.query.get(target_group_id)
                return group and group.community_id == self.community_id
        
        return False
    
    @staticmethod
    def get_system_super_admin_count():
        """Get current count of system super administrators"""
        return AdminRole.query.filter_by(
            role_type='system_super_admin',
            is_active=True
        ).count()
    
    @staticmethod
    def can_add_system_super_admin():
        """Check if another system super admin can be added"""
        from config import Config
        current_count = AdminRole.get_system_super_admin_count()
        return current_count < Config.SYSTEM_SUPER_ADMIN_COUNT
    
    @staticmethod
    def get_group_admin_count(group_id):
        """Get current count of group administrators for a specific group"""
        return AdminRole.query.filter_by(
            role_type='group_admin',
            group_id=group_id,
            is_active=True
        ).count()
    
    @staticmethod
    def can_add_group_admin(group_id):
        """Check if another group admin can be added to a group"""
        from config import Config
        current_count = AdminRole.get_group_admin_count(group_id)
        return current_count < Config.GROUP_ADMIN_COUNT