"""
Group management service
"""
from datetime import datetime
from flask import current_app
from sqlalchemy.exc import IntegrityError
from app import db
from app.models.community import Community
from app.models.group import Group, GroupMembership, ActiveParticipant
from app.models.admin import AdminRole
from app.models.user import User


class GroupService:
    """Service class for group management operations"""
    
    @staticmethod
    def create_group(community_id, name, description=None, max_members=56, min_members=53, created_by_user_id=None):
        """
        Create a new group within a community
        
        Args:
            community_id: Community ID where group will be created
            name: Group name
            description: Optional group description
            max_members: Maximum number of members (default 56)
            min_members: Minimum number of members (default 53)
            created_by_user_id: ID of user creating the group
            
        Returns:
            tuple: (group, success, message)
        """
        try:
            # Validate community exists
            community = Community.query.filter_by(id=community_id, is_active=True).first()
            if not community:
                return None, False, "Community not found"
            
            # Check if group name already exists in this community
            existing = Group.query.filter_by(
                community_id=community_id,
                name=name.strip(),
                is_active=True
            ).first()
            if existing:
                return None, False, f"Group with name '{name}' already exists in this community"
            
            # Validate member limits
            if max_members < min_members:
                return None, False, "Maximum members cannot be less than minimum members"
            
            if max_members < 1 or max_members > 100:
                return None, False, "Maximum members must be between 1 and 100"
            
            if min_members < 1:
                return None, False, "Minimum members must be at least 1"
            
            # Create new group
            group = Group(
                community_id=community_id,
                name=name.strip(),
                description=description.strip() if description else None,
                max_members=max_members,
                min_members=min_members
            )
            
            db.session.add(group)
            db.session.commit()
            
            current_app.logger.info(
                f"Group '{name}' created in community {community_id} by user {created_by_user_id}"
            )
            
            return group, True, "Group created successfully"
            
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error creating group: {e}")
            return None, False, "Database error occurred while creating group"
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error creating group: {e}")
            return None, False, "An error occurred while creating the group"
    
    @staticmethod
    def get_group(group_id):
        """
        Get group by ID
        
        Args:
            group_id: Group ID
            
        Returns:
            Group object or None
        """
        return Group.query.filter_by(id=group_id, is_active=True).first()
    
    @staticmethod
    def get_groups_by_community(community_id):
        """
        Get all active groups in a community
        
        Args:
            community_id: Community ID
            
        Returns:
            List of Group objects
        """
        return Group.query.filter_by(
            community_id=community_id,
            is_active=True
        ).order_by(Group.name).all()
    
    @staticmethod
    def update_group(group_id, name=None, description=None, max_members=None, min_members=None, updated_by_user_id=None):
        """
        Update group information
        
        Args:
            group_id: Group ID to update
            name: New group name (optional)
            description: New group description (optional)
            max_members: New maximum members (optional)
            min_members: New minimum members (optional)
            updated_by_user_id: ID of user making the update
            
        Returns:
            tuple: (group, success, message)
        """
        try:
            group = Group.query.filter_by(id=group_id, is_active=True).first()
            if not group:
                return None, False, "Group not found"
            
            # Check if new name conflicts with existing group in same community
            if name and name.strip() != group.name:
                existing = Group.query.filter(
                    Group.community_id == group.community_id,
                    Group.name == name.strip(),
                    Group.id != group_id,
                    Group.is_active == True
                ).first()
                if existing:
                    return None, False, f"Group with name '{name}' already exists in this community"
                
                group.name = name.strip()
            
            if description is not None:
                group.description = description.strip() if description else None
            
            # Validate and update member limits
            new_max = max_members if max_members is not None else group.max_members
            new_min = min_members if min_members is not None else group.min_members
            
            if new_max < new_min:
                return None, False, "Maximum members cannot be less than minimum members"
            
            if new_max < 1 or new_max > 100:
                return None, False, "Maximum members must be between 1 and 100"
            
            if new_min < 1:
                return None, False, "Minimum members must be at least 1"
            
            # Check if reducing max_members would exceed current membership
            current_members = group.get_member_count()
            if new_max < current_members:
                return None, False, f"Cannot reduce maximum members below current membership count ({current_members})"
            
            if max_members is not None:
                group.max_members = max_members
            if min_members is not None:
                group.min_members = min_members
            
            db.session.commit()
            
            current_app.logger.info(
                f"Group {group_id} updated by user {updated_by_user_id}"
            )
            
            return group, True, "Group updated successfully"
            
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error updating group: {e}")
            return None, False, "Database error occurred while updating group"
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating group: {e}")
            return None, False, "An error occurred while updating the group"
    
    @staticmethod
    def delete_group(group_id, deleted_by_user_id=None):
        """
        Soft delete a group (mark as inactive)
        
        Args:
            group_id: Group ID to delete
            deleted_by_user_id: ID of user performing the deletion
            
        Returns:
            tuple: (success, message)
        """
        try:
            group = Group.query.filter_by(id=group_id, is_active=True).first()
            if not group:
                return False, "Group not found"
            
            # Check if group has active members
            active_members = group.get_member_count()
            if active_members > 0:
                return False, f"Cannot delete group with {active_members} active members. Please remove all members first."
            
            # Soft delete the group
            group.is_active = False
            
            # Deactivate all admin roles for this group
            AdminRole.query.filter_by(
                group_id=group_id,
                is_active=True
            ).update({'is_active': False})
            
            db.session.commit()
            
            current_app.logger.info(
                f"Group {group_id} deleted by user {deleted_by_user_id}"
            )
            
            return True, "Group deleted successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error deleting group: {e}")
            return False, "An error occurred while deleting the group"
    
    @staticmethod
    def get_group_stats(group_id):
        """
        Get detailed statistics for a group
        
        Args:
            group_id: Group ID
            
        Returns:
            dict: Group statistics
        """
        group = Group.query.filter_by(id=group_id, is_active=True).first()
        if not group:
            return None
        
        # Get membership statistics
        memberships = group.get_active_memberships()
        active_participants = group.active_participants.filter_by(is_active=True).all()
        
        # Get admin statistics
        admins = group.get_group_admins()
        
        # Calculate utilization rates
        member_count = len(memberships)
        capacity_utilization = (member_count / group.max_members) * 100 if group.max_members > 0 else 0
        participation_rate = (len(active_participants) / member_count) * 100 if member_count > 0 else 0
        
        return {
            'group': group,
            'member_count': member_count,
            'active_participants_count': len(active_participants),
            'capacity_utilization': capacity_utilization,
            'participation_rate': participation_rate,
            'available_spots': group.max_members - member_count,
            'is_full': group.is_full(),
            'has_space': group.has_space(),
            'memberships': memberships,
            'active_participants': active_participants,
            'admins': admins,
            'admin_count': len(admins)
        }
    
    @staticmethod
    def join_group(group_id, user_id, joined_by_user_id=None):
        """
        Add a user to a group
        
        Args:
            group_id: Group ID
            user_id: User ID to add to group
            joined_by_user_id: ID of user performing the action (for admin adds)
            
        Returns:
            tuple: (membership, success, message)
        """
        try:
            group = Group.query.filter_by(id=group_id, is_active=True).first()
            if not group:
                return None, False, "Group not found"
            
            user = User.query.filter_by(id=user_id, is_active=True).first()
            if not user:
                return None, False, "User not found"
            
            # Check if user can join this group
            can_join, reason = group.can_user_join(user)
            if not can_join:
                return None, False, reason
            
            # Check if membership already exists (including inactive ones)
            existing_membership = GroupMembership.query.filter_by(
                user_id=user_id,
                group_id=group_id
            ).first()
            
            if existing_membership:
                if existing_membership.is_active:
                    return None, False, "User is already a member of this group"
                else:
                    # Reactivate existing membership
                    existing_membership.is_active = True
                    existing_membership.joined_at = datetime.utcnow()
                    db.session.commit()
                    
                    current_app.logger.info(
                        f"User {user_id} rejoined group {group_id} "
                        f"(action by user {joined_by_user_id})"
                    )
                    
                    return existing_membership, True, "User successfully joined the group"
            
            # Create new membership
            membership = GroupMembership(
                user_id=user_id,
                group_id=group_id
            )
            
            db.session.add(membership)
            db.session.commit()
            
            current_app.logger.info(
                f"User {user_id} joined group {group_id} "
                f"(action by user {joined_by_user_id})"
            )
            
            return membership, True, "User successfully joined the group"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error joining group: {e}")
            return None, False, "An error occurred while joining the group"
    
    @staticmethod
    def leave_group(group_id, user_id, left_by_user_id=None):
        """
        Remove a user from a group
        
        Args:
            group_id: Group ID
            user_id: User ID to remove from group
            left_by_user_id: ID of user performing the action (for admin removes)
            
        Returns:
            tuple: (success, message)
        """
        try:
            membership = GroupMembership.query.filter_by(
                user_id=user_id,
                group_id=group_id,
                is_active=True
            ).first()
            
            if not membership:
                return False, "User is not a member of this group"
            
            # Deactivate membership (this also handles active participant status)
            membership.deactivate()
            db.session.commit()
            
            current_app.logger.info(
                f"User {user_id} left group {group_id} "
                f"(action by user {left_by_user_id})"
            )
            
            return True, "User successfully left the group"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error leaving group: {e}")
            return False, "An error occurred while leaving the group"
    
    @staticmethod
    def assign_group_admin(group_id, user_id, assigned_by_user_id=None):
        """
        Assign a group admin role to a user
        
        Args:
            group_id: Group ID
            user_id: User ID to assign role to
            assigned_by_user_id: ID of user making the assignment
            
        Returns:
            tuple: (admin_role, success, message)
        """
        try:
            group = Group.query.filter_by(id=group_id, is_active=True).first()
            if not group:
                return None, False, "Group not found"
            
            user = User.query.filter_by(id=user_id, is_active=True).first()
            if not user:
                return None, False, "User not found"
            
            # Check if user is a member of the group
            membership = GroupMembership.query.filter_by(
                user_id=user_id,
                group_id=group_id,
                is_active=True
            ).first()
            
            if not membership:
                return None, False, "User must be a member of the group to become an admin"
            
            # Check if user already has group admin role
            existing_role = AdminRole.query.filter_by(
                user_id=user_id,
                group_id=group_id,
                role_type='group_admin',
                is_active=True
            ).first()
            
            if existing_role:
                return None, False, "User is already a group admin"
            
            # Check group admin limit
            if not AdminRole.can_add_group_admin(group_id):
                from config import Config
                return None, False, f"Group already has the maximum number of admins ({Config.GROUP_ADMIN_COUNT})"
            
            # Create new admin role
            admin_role = AdminRole(
                user_id=user_id,
                role_type='group_admin',
                community_id=group.community_id,
                group_id=group_id
            )
            
            db.session.add(admin_role)
            db.session.commit()
            
            current_app.logger.info(
                f"User {user_id} assigned group admin role for group {group_id} "
                f"by user {assigned_by_user_id}"
            )
            
            return admin_role, True, "User assigned as group administrator successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error assigning group admin role: {e}")
            return None, False, "An error occurred while assigning the admin role"
    
    @staticmethod
    def remove_group_admin(group_id, user_id, removed_by_user_id=None):
        """
        Remove a group admin role from a user
        
        Args:
            group_id: Group ID
            user_id: User ID to remove role from
            removed_by_user_id: ID of user making the removal
            
        Returns:
            tuple: (success, message)
        """
        try:
            admin_role = AdminRole.query.filter_by(
                user_id=user_id,
                group_id=group_id,
                role_type='group_admin',
                is_active=True
            ).first()
            
            if not admin_role:
                return False, "User is not a group admin"
            
            # Deactivate the role
            admin_role.is_active = False
            db.session.commit()
            
            current_app.logger.info(
                f"User {user_id} removed from group admin role for group {group_id} "
                f"by user {removed_by_user_id}"
            )
            
            return True, "User removed from group administrator role successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error removing group admin role: {e}")
            return False, "An error occurred while removing the admin role"
    
    @staticmethod
    def get_user_groups(user_id):
        """
        Get all groups that a user is a member of
        
        Args:
            user_id: User ID
            
        Returns:
            List of groups with membership info
        """
        user = User.query.get(user_id)
        if not user:
            return []
        
        memberships = user.get_active_group_memberships()
        
        groups_data = []
        for membership in memberships:
            group = membership.group
            is_admin = user.is_group_admin(group.id)
            is_active_participant = ActiveParticipant.query.filter_by(
                user_id=user_id,
                group_id=group.id,
                is_active=True
            ).first() is not None
            
            groups_data.append({
                'group': group,
                'membership': membership,
                'is_admin': is_admin,
                'is_active_participant': is_active_participant,
                'community_name': group.community.name
            })
        
        return groups_data