"""
Community management service
"""
from datetime import datetime
from flask import current_app
from sqlalchemy.exc import IntegrityError
from app import db
from app.models.community import Community
from app.models.group import Group, GroupMembership
from app.models.admin import AdminRole
from app.models.user import User


class CommunityService:
    """Service class for community management operations"""
    
    @staticmethod
    def create_community(name, description=None, created_by_user_id=None):
        """
        Create a new community
        
        Args:
            name: Community name
            description: Optional community description
            created_by_user_id: ID of user creating the community
            
        Returns:
            tuple: (community, success, message)
        """
        try:
            # Check if community name already exists
            existing = Community.query.filter_by(name=name, is_active=True).first()
            if existing:
                return None, False, f"Community with name '{name}' already exists"
            
            # Create new community
            community = Community(
                name=name.strip(),
                description=description.strip() if description else None
            )
            
            db.session.add(community)
            db.session.commit()
            
            current_app.logger.info(
                f"Community '{name}' created successfully by user {created_by_user_id}"
            )
            
            return community, True, "Community created successfully"
            
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error creating community: {e}")
            return None, False, "Database error occurred while creating community"
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error creating community: {e}")
            return None, False, "An error occurred while creating the community"
    
    @staticmethod
    def get_community(community_id):
        """
        Get community by ID
        
        Args:
            community_id: Community ID
            
        Returns:
            Community object or None
        """
        return Community.query.filter_by(id=community_id, is_active=True).first()
    
    @staticmethod
    def get_all_communities():
        """
        Get all active communities
        
        Returns:
            List of Community objects
        """
        return Community.query.filter_by(is_active=True).order_by(Community.name).all()
    
    @staticmethod
    def update_community(community_id, name=None, description=None, updated_by_user_id=None):
        """
        Update community information
        
        Args:
            community_id: Community ID to update
            name: New community name (optional)
            description: New community description (optional)
            updated_by_user_id: ID of user making the update
            
        Returns:
            tuple: (community, success, message)
        """
        try:
            community = Community.query.filter_by(id=community_id, is_active=True).first()
            if not community:
                return None, False, "Community not found"
            
            # Check if new name conflicts with existing community
            if name and name.strip() != community.name:
                existing = Community.query.filter(
                    Community.name == name.strip(),
                    Community.id != community_id,
                    Community.is_active == True
                ).first()
                if existing:
                    return None, False, f"Community with name '{name}' already exists"
                
                community.name = name.strip()
            
            if description is not None:
                community.description = description.strip() if description else None
            
            db.session.commit()
            
            current_app.logger.info(
                f"Community {community_id} updated by user {updated_by_user_id}"
            )
            
            return community, True, "Community updated successfully"
            
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error updating community: {e}")
            return None, False, "Database error occurred while updating community"
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating community: {e}")
            return None, False, "An error occurred while updating the community"
    
    @staticmethod
    def delete_community(community_id, deleted_by_user_id=None):
        """
        Soft delete a community (mark as inactive)
        
        Args:
            community_id: Community ID to delete
            deleted_by_user_id: ID of user performing the deletion
            
        Returns:
            tuple: (success, message)
        """
        try:
            community = Community.query.filter_by(id=community_id, is_active=True).first()
            if not community:
                return False, "Community not found"
            
            # Check if community has active groups
            active_groups = community.groups.filter_by(is_active=True).count()
            if active_groups > 0:
                return False, f"Cannot delete community with {active_groups} active groups. Please delete or deactivate all groups first."
            
            # Soft delete the community
            community.is_active = False
            
            # Deactivate all admin roles for this community
            AdminRole.query.filter_by(
                community_id=community_id,
                is_active=True
            ).update({'is_active': False})
            
            db.session.commit()
            
            current_app.logger.info(
                f"Community {community_id} deleted by user {deleted_by_user_id}"
            )
            
            return True, "Community deleted successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error deleting community: {e}")
            return False, "An error occurred while deleting the community"
    
    @staticmethod
    def get_community_stats(community_id):
        """
        Get statistics for a community
        
        Args:
            community_id: Community ID
            
        Returns:
            dict: Community statistics
        """
        community = Community.query.filter_by(id=community_id, is_active=True).first()
        if not community:
            return None
        
        # Get group statistics
        groups = community.get_active_groups()
        total_members = 0
        total_active_participants = 0
        
        for group in groups:
            total_members += group.get_member_count()
            total_active_participants += group.get_active_participants_count()
        
        # Get admin statistics
        admins = community.get_community_admins()
        
        return {
            'community': community,
            'total_groups': len(groups),
            'total_members': total_members,
            'total_active_participants': total_active_participants,
            'total_admins': len(admins),
            'groups': groups,
            'admins': admins
        }
    
    @staticmethod
    def assign_community_admin(community_id, user_id, role_type, assigned_by_user_id=None):
        """
        Assign a community admin role to a user
        
        Args:
            community_id: Community ID
            user_id: User ID to assign role to
            role_type: Role type ('community_admin' or 'community_super_admin')
            assigned_by_user_id: ID of user making the assignment
            
        Returns:
            tuple: (admin_role, success, message)
        """
        try:
            # Validate inputs
            if role_type not in ['community_admin', 'community_super_admin']:
                return None, False, "Invalid role type"
            
            community = Community.query.filter_by(id=community_id, is_active=True).first()
            if not community:
                return None, False, "Community not found"
            
            user = User.query.filter_by(id=user_id, is_active=True).first()
            if not user:
                return None, False, "User not found"
            
            # Check if user already has this role for this community
            existing_role = AdminRole.query.filter_by(
                user_id=user_id,
                community_id=community_id,
                role_type=role_type,
                is_active=True
            ).first()
            
            if existing_role:
                return None, False, f"User already has {role_type} role for this community"
            
            # Create new admin role
            admin_role = AdminRole(
                user_id=user_id,
                role_type=role_type,
                community_id=community_id
            )
            
            db.session.add(admin_role)
            db.session.commit()
            
            current_app.logger.info(
                f"User {user_id} assigned {role_type} role for community {community_id} "
                f"by user {assigned_by_user_id}"
            )
            
            return admin_role, True, f"User assigned as {role_type.replace('_', ' ')} successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error assigning community admin role: {e}")
            return None, False, "An error occurred while assigning the admin role"
    
    @staticmethod
    def remove_community_admin(community_id, user_id, role_type, removed_by_user_id=None):
        """
        Remove a community admin role from a user
        
        Args:
            community_id: Community ID
            user_id: User ID to remove role from
            role_type: Role type to remove
            removed_by_user_id: ID of user making the removal
            
        Returns:
            tuple: (success, message)
        """
        try:
            admin_role = AdminRole.query.filter_by(
                user_id=user_id,
                community_id=community_id,
                role_type=role_type,
                is_active=True
            ).first()
            
            if not admin_role:
                return False, "Admin role not found"
            
            # Deactivate the role
            admin_role.is_active = False
            db.session.commit()
            
            current_app.logger.info(
                f"User {user_id} removed from {role_type} role for community {community_id} "
                f"by user {removed_by_user_id}"
            )
            
            return True, f"User removed from {role_type.replace('_', ' ')} role successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error removing community admin role: {e}")
            return False, "An error occurred while removing the admin role"
    
    @staticmethod
    def get_communities_for_user(user_id):
        """
        Get communities that a user has access to (as member or admin)
        
        Args:
            user_id: User ID
            
        Returns:
            dict: Communities organized by access type
        """
        user = User.query.get(user_id)
        if not user:
            return {'admin_communities': [], 'member_communities': []}
        
        # Get communities where user is admin
        admin_community_ids = user.get_admin_communities()
        admin_communities = Community.query.filter(
            Community.id.in_(admin_community_ids),
            Community.is_active == True
        ).order_by(Community.name).all() if admin_community_ids else []
        
        # Get communities where user is a member (through groups)
        member_community_ids = set()
        for membership in user.get_active_group_memberships():
            if membership.group.community_id not in admin_community_ids:
                member_community_ids.add(membership.group.community_id)
        
        member_communities = Community.query.filter(
            Community.id.in_(member_community_ids),
            Community.is_active == True
        ).order_by(Community.name).all() if member_community_ids else []
        
        return {
            'admin_communities': admin_communities,
            'member_communities': member_communities
        }