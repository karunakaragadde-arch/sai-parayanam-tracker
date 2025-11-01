"""
Authentication and authorization decorators
"""
from functools import wraps
from flask import flash, redirect, url_for, abort, current_app
from flask_login import current_user


def login_required(f):
    """Decorator to require user authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(role_type=None, community_id=None, group_id=None):
    """
    Decorator to require specific admin role
    
    Args:
        role_type: Required role type ('system_super_admin', 'community_super_admin', 
                  'community_admin', 'group_admin')
        community_id: Required community ID (for community-specific roles)
        group_id: Required group ID (for group-specific roles)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login'))
            
            # System super admins have access to everything
            if current_user.is_system_super_admin():
                return f(*args, **kwargs)
            
            # Check specific role requirements
            if role_type:
                # Extract IDs from URL parameters if not provided
                actual_community_id = community_id or kwargs.get('community_id')
                actual_group_id = group_id or kwargs.get('group_id')
                
                if not current_user.has_admin_role(role_type, actual_community_id, actual_group_id):
                    current_app.logger.warning(
                        f"Access denied for user {current_user.id} to {role_type} "
                        f"(community: {actual_community_id}, group: {actual_group_id})"
                    )
                    abort(403)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def system_super_admin_required(f):
    """Decorator to require system super admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        if not current_user.is_system_super_admin():
            current_app.logger.warning(f"System admin access denied for user {current_user.id}")
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function


def community_admin_required(f):
    """Decorator to require community admin role (includes super admins)"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        # System super admins have access
        if current_user.is_system_super_admin():
            return f(*args, **kwargs)
        
        # Get community ID from URL parameters
        community_id = kwargs.get('community_id')
        if not community_id:
            current_app.logger.error("Community ID not found in URL parameters")
            abort(400)
        
        if not current_user.is_community_admin(community_id):
            current_app.logger.warning(
                f"Community admin access denied for user {current_user.id} "
                f"to community {community_id}"
            )
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function


def group_admin_required(f):
    """Decorator to require group admin role (includes higher level admins)"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        # System super admins have access
        if current_user.is_system_super_admin():
            return f(*args, **kwargs)
        
        # Get group and community IDs
        group_id = kwargs.get('group_id')
        community_id = kwargs.get('community_id')
        
        if not group_id:
            current_app.logger.error("Group ID not found in URL parameters")
            abort(400)
        
        # Check if user is group admin for this specific group
        if current_user.is_group_admin(group_id):
            return f(*args, **kwargs)
        
        # Check if user is community admin for the group's community
        if community_id and current_user.is_community_admin(community_id):
            return f(*args, **kwargs)
        
        # If no community_id provided, get it from the group
        if not community_id:
            from app.models.group import Group
            group = Group.query.get(group_id)
            if group and current_user.is_community_admin(group.community_id):
                return f(*args, **kwargs)
        
        current_app.logger.warning(
            f"Group admin access denied for user {current_user.id} "
            f"to group {group_id}"
        )
        abort(403)
    
    return decorated_function


def permission_required(permission_check):
    """
    Generic decorator for custom permission checks
    
    Args:
        permission_check: Function that takes current_user and kwargs, returns bool
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login'))
            
            if not permission_check(current_user, kwargs):
                current_app.logger.warning(
                    f"Permission denied for user {current_user.id} "
                    f"in function {f.__name__}"
                )
                abort(403)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def can_manage_group(user, group_id):
    """Check if user can manage a specific group"""
    if user.is_system_super_admin():
        return True
    
    if user.is_group_admin(group_id):
        return True
    
    # Check if user is community admin for the group's community
    from app.models.group import Group
    group = Group.query.get(group_id)
    if group and user.is_community_admin(group.community_id):
        return True
    
    return False


def can_manage_community(user, community_id):
    """Check if user can manage a specific community"""
    if user.is_system_super_admin():
        return True
    
    if user.is_community_admin(community_id):
        return True
    
    return False


def can_join_group(user, group_id):
    """Check if user can join a specific group"""
    if not user.is_authenticated:
        return False
    
    # Check if user can join more groups
    if not user.can_join_group():
        return False
    
    # Check if user is already a member
    from app.models.group import GroupMembership
    existing_membership = GroupMembership.query.filter_by(
        user_id=user.id,
        group_id=group_id,
        is_active=True
    ).first()
    
    if existing_membership:
        return False
    
    # Check if group has space
    from app.models.group import Group
    group = Group.query.get(group_id)
    if not group or not group.is_active:
        return False
    
    current_members = GroupMembership.query.filter_by(
        group_id=group_id,
        is_active=True
    ).count()
    
    return current_members < group.max_members