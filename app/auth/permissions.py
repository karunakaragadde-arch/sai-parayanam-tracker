"""
Permission checking utilities and template context processors
"""
from flask import current_app
from flask_login import current_user


class PermissionChecker:
    """Utility class for checking user permissions"""
    
    @staticmethod
    def can_create_community():
        """Check if current user can create communities"""
        return current_user.is_authenticated and current_user.is_system_super_admin()
    
    @staticmethod
    def can_manage_community(community_id):
        """Check if current user can manage a specific community"""
        if not current_user.is_authenticated:
            return False
        
        if current_user.is_system_super_admin():
            return True
        
        return current_user.is_community_admin(community_id)
    
    @staticmethod
    def can_create_group(community_id):
        """Check if current user can create groups in a community"""
        if not current_user.is_authenticated:
            return False
        
        if current_user.is_system_super_admin():
            return True
        
        return current_user.is_community_admin(community_id)
    
    @staticmethod
    def can_manage_group(group_id, community_id=None):
        """Check if current user can manage a specific group"""
        if not current_user.is_authenticated:
            return False
        
        if current_user.is_system_super_admin():
            return True
        
        if current_user.is_group_admin(group_id):
            return True
        
        # Check community admin access
        if community_id:
            return current_user.is_community_admin(community_id)
        
        # Get community from group if not provided
        from app.models.group import Group
        group = Group.query.get(group_id)
        if group:
            return current_user.is_community_admin(group.community_id)
        
        return False
    
    @staticmethod
    def can_join_group(group_id):
        """Check if current user can join a specific group"""
        if not current_user.is_authenticated:
            return False
        
        # Check if user can join more groups
        if not current_user.can_join_group():
            return False
        
        # Check if user is already a member
        from app.models.group import GroupMembership
        existing_membership = GroupMembership.query.filter_by(
            user_id=current_user.id,
            group_id=group_id,
            is_active=True
        ).first()
        
        if existing_membership:
            return False
        
        # Check if group has space and is active
        from app.models.group import Group
        group = Group.query.get(group_id)
        if not group or not group.is_active:
            return False
        
        current_members = GroupMembership.query.filter_by(
            group_id=group_id,
            is_active=True
        ).count()
        
        return current_members < group.max_members
    
    @staticmethod
    def can_leave_group(group_id):
        """Check if current user can leave a specific group"""
        if not current_user.is_authenticated:
            return False
        
        from app.models.group import GroupMembership
        membership = GroupMembership.query.filter_by(
            user_id=current_user.id,
            group_id=group_id,
            is_active=True
        ).first()
        
        return membership is not None
    
    @staticmethod
    def can_create_reading_task(group_id, community_id=None):
        """Check if current user can create reading tasks for a group"""
        return PermissionChecker.can_manage_group(group_id, community_id)
    
    @staticmethod
    def can_view_group(group_id, community_id=None):
        """Check if current user can view a specific group"""
        if not current_user.is_authenticated:
            return False
        
        # Admins can always view
        if PermissionChecker.can_manage_group(group_id, community_id):
            return True
        
        # Members can view their own groups
        from app.models.group import GroupMembership
        membership = GroupMembership.query.filter_by(
            user_id=current_user.id,
            group_id=group_id,
            is_active=True
        ).first()
        
        return membership is not None
    
    @staticmethod
    def can_reassign_chapters(group_id, community_id=None):
        """Check if current user can reassign chapters in reading tasks"""
        return PermissionChecker.can_manage_group(group_id, community_id)
    
    @staticmethod
    def can_manage_active_participants(group_id, community_id=None):
        """Check if current user can manage active participants for a group"""
        return PermissionChecker.can_manage_group(group_id, community_id)
    
    @staticmethod
    def can_view_group_reports(group_id, community_id=None):
        """Check if current user can view reports for a group"""
        return PermissionChecker.can_manage_group(group_id, community_id)
    
    @staticmethod
    def can_view_community_reports(community_id):
        """Check if current user can view reports for a community"""
        return PermissionChecker.can_manage_community(community_id)
    
    @staticmethod
    def can_view_system_reports():
        """Check if current user can view system-wide reports"""
        return current_user.is_authenticated and current_user.is_system_super_admin()
    
    @staticmethod
    def can_assign_admin_roles(target_role, community_id=None, group_id=None):
        """Check if current user can assign specific admin roles"""
        if not current_user.is_authenticated:
            return False
        
        # System super admins can assign any role
        if current_user.is_system_super_admin():
            return True
        
        # Community super admins can assign community and group admin roles within their community
        if target_role in ['community_admin', 'group_admin']:
            if community_id and current_user.has_admin_role('community_super_admin', community_id):
                return True
        
        # Community admins can assign group admin roles within their community
        if target_role == 'group_admin':
            if community_id and current_user.is_community_admin(community_id):
                return True
        
        return False


def init_permissions(app):
    """Initialize permission checking in the Flask app"""
    
    @app.context_processor
    def inject_permissions():
        """Make permission checker available in all templates"""
        return {
            'permissions': PermissionChecker,
            'current_user': current_user
        }
    
    @app.template_global()
    def user_role_display(role_type):
        """Convert role type to display name"""
        role_names = {
            'system_super_admin': 'System Super Administrator',
            'community_super_admin': 'Community Super Administrator',
            'community_admin': 'Community Administrator',
            'group_admin': 'Group Administrator'
        }
        return role_names.get(role_type, role_type.replace('_', ' ').title())
    
    @app.template_filter()
    def user_has_role(user, role_type, community_id=None, group_id=None):
        """Template filter to check if user has specific role"""
        if not user or not user.is_authenticated:
            return False
        return user.has_admin_role(role_type, community_id, group_id)