"""
Active participant management service
"""
from datetime import datetime
from flask import current_app
from sqlalchemy.exc import IntegrityError
from app import db
from app.models.group import Group, GroupMembership, ActiveParticipant
from app.models.user import User


class ParticipantService:
    """Service class for managing active participants in groups"""
    
    @staticmethod
    def get_group_participants(group_id):
        """
        Get all active participants for a group
        
        Args:
            group_id: Group ID
            
        Returns:
            dict: Participant information
        """
        group = Group.query.filter_by(id=group_id, is_active=True).first()
        if not group:
            return None
        
        # Get all active participants
        active_participants = ActiveParticipant.query.filter_by(
            group_id=group_id,
            is_active=True
        ).all()
        
        # Get all group members
        memberships = group.get_active_memberships()
        
        # Organize data
        participants_data = []
        non_participants_data = []
        
        active_participant_user_ids = {ap.user_id for ap in active_participants}
        
        for membership in memberships:
            user_data = {
                'user_id': membership.user_id,
                'user': membership.user,
                'membership': membership,
                'joined_at': membership.joined_at
            }
            
            if membership.user_id in active_participant_user_ids:
                # Find the active participant record
                ap_record = next(ap for ap in active_participants if ap.user_id == membership.user_id)
                user_data['active_participant'] = ap_record
                user_data['selected_at'] = ap_record.selected_at
                participants_data.append(user_data)
            else:
                non_participants_data.append(user_data)
        
        return {
            'group': group,
            'active_participants': participants_data,
            'non_participants': non_participants_data,
            'active_count': len(participants_data),
            'available_count': len(non_participants_data),
            'total_members': len(memberships),
            'max_participants': 51,
            'can_add_more': len(participants_data) < 51,
            'spots_remaining': max(0, 51 - len(participants_data))
        }
    
    @staticmethod
    def add_active_participant(group_id, user_id, selected_by_user_id=None):
        """
        Add a user as an active participant
        
        Args:
            group_id: Group ID
            user_id: User ID to add as active participant
            selected_by_user_id: ID of user making the selection
            
        Returns:
            tuple: (active_participant, success, message)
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
                return None, False, "User must be a member of the group to become an active participant"
            
            # Check if user is already an active participant
            existing_participant = ActiveParticipant.query.filter_by(
                user_id=user_id,
                group_id=group_id,
                is_active=True
            ).first()
            
            if existing_participant:
                return None, False, "User is already an active participant"
            
            # Check participant limit
            current_participants = ActiveParticipant.query.filter_by(
                group_id=group_id,
                is_active=True
            ).count()
            
            if current_participants >= 51:
                return None, False, "Group already has the maximum number of active participants (51)"
            
            # Check if there's an inactive participant record to reactivate
            inactive_participant = ActiveParticipant.query.filter_by(
                user_id=user_id,
                group_id=group_id,
                is_active=False
            ).first()
            
            if inactive_participant:
                # Reactivate existing record
                inactive_participant.is_active = True
                inactive_participant.selected_at = datetime.utcnow()
                db.session.commit()
                
                current_app.logger.info(
                    f"User {user_id} reactivated as active participant in group {group_id} "
                    f"by user {selected_by_user_id}"
                )
                
                return inactive_participant, True, "User successfully added as active participant"
            
            # Create new active participant record
            active_participant = ActiveParticipant(
                group_id=group_id,
                user_id=user_id
            )
            
            db.session.add(active_participant)
            db.session.commit()
            
            current_app.logger.info(
                f"User {user_id} added as active participant in group {group_id} "
                f"by user {selected_by_user_id}"
            )
            
            return active_participant, True, "User successfully added as active participant"
            
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error adding active participant: {e}")
            return None, False, "Database error occurred while adding active participant"
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error adding active participant: {e}")
            return None, False, "An error occurred while adding the active participant"
    
    @staticmethod
    def remove_active_participant(group_id, user_id, removed_by_user_id=None):
        """
        Remove a user from active participants
        
        Args:
            group_id: Group ID
            user_id: User ID to remove from active participants
            removed_by_user_id: ID of user making the removal
            
        Returns:
            tuple: (success, message)
        """
        try:
            active_participant = ActiveParticipant.query.filter_by(
                user_id=user_id,
                group_id=group_id,
                is_active=True
            ).first()
            
            if not active_participant:
                return False, "User is not an active participant"
            
            # Deactivate the participant record
            active_participant.is_active = False
            db.session.commit()
            
            current_app.logger.info(
                f"User {user_id} removed from active participants in group {group_id} "
                f"by user {removed_by_user_id}"
            )
            
            return True, "User successfully removed from active participants"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error removing active participant: {e}")
            return False, "An error occurred while removing the active participant"
    
    @staticmethod
    def bulk_update_participants(group_id, participant_user_ids, updated_by_user_id=None):
        """
        Bulk update active participants for a group
        
        Args:
            group_id: Group ID
            participant_user_ids: List of user IDs to be active participants
            updated_by_user_id: ID of user making the update
            
        Returns:
            tuple: (success, message, stats)
        """
        try:
            group = Group.query.filter_by(id=group_id, is_active=True).first()
            if not group:
                return False, "Group not found", None
            
            # Validate participant limit
            if len(participant_user_ids) > 51:
                return False, "Cannot have more than 51 active participants", None
            
            # Validate all users are members of the group
            valid_member_ids = {m.user_id for m in group.get_active_memberships()}
            invalid_user_ids = set(participant_user_ids) - valid_member_ids
            
            if invalid_user_ids:
                return False, f"Some users are not members of this group: {invalid_user_ids}", None
            
            # Get current active participants
            current_participants = ActiveParticipant.query.filter_by(
                group_id=group_id,
                is_active=True
            ).all()
            
            current_participant_ids = {ap.user_id for ap in current_participants}
            new_participant_ids = set(participant_user_ids)
            
            # Users to add as active participants
            to_add = new_participant_ids - current_participant_ids
            
            # Users to remove from active participants
            to_remove = current_participant_ids - new_participant_ids
            
            added_count = 0
            removed_count = 0
            reactivated_count = 0
            
            # Remove users no longer selected
            for user_id in to_remove:
                participant = ActiveParticipant.query.filter_by(
                    user_id=user_id,
                    group_id=group_id,
                    is_active=True
                ).first()
                if participant:
                    participant.is_active = False
                    removed_count += 1
            
            # Add new active participants
            for user_id in to_add:
                # Check if there's an inactive record to reactivate
                inactive_participant = ActiveParticipant.query.filter_by(
                    user_id=user_id,
                    group_id=group_id,
                    is_active=False
                ).first()
                
                if inactive_participant:
                    inactive_participant.is_active = True
                    inactive_participant.selected_at = datetime.utcnow()
                    reactivated_count += 1
                else:
                    new_participant = ActiveParticipant(
                        group_id=group_id,
                        user_id=user_id
                    )
                    db.session.add(new_participant)
                    added_count += 1
            
            db.session.commit()
            
            current_app.logger.info(
                f"Bulk participant update for group {group_id} by user {updated_by_user_id}: "
                f"added {added_count}, removed {removed_count}, reactivated {reactivated_count}"
            )
            
            stats = {
                'added': added_count,
                'removed': removed_count,
                'reactivated': reactivated_count,
                'total_active': len(new_participant_ids)
            }
            
            return True, "Active participants updated successfully", stats
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error in bulk participant update: {e}")
            return False, "An error occurred while updating active participants", None
    
    @staticmethod
    def auto_select_participants(group_id, count=51, selection_method='random', selected_by_user_id=None):
        """
        Automatically select active participants from group members
        
        Args:
            group_id: Group ID
            count: Number of participants to select (max 51)
            selection_method: Method for selection ('random', 'oldest_members', 'newest_members')
            selected_by_user_id: ID of user making the selection
            
        Returns:
            tuple: (success, message, stats)
        """
        try:
            group = Group.query.filter_by(id=group_id, is_active=True).first()
            if not group:
                return False, "Group not found", None
            
            # Validate count
            count = min(count, 51)
            if count < 1:
                return False, "Must select at least 1 participant", None
            
            # Get all group members
            memberships = group.get_active_memberships()
            
            if len(memberships) < count:
                return False, f"Group only has {len(memberships)} members, cannot select {count} participants", None
            
            # Select members based on method
            if selection_method == 'oldest_members':
                selected_memberships = sorted(memberships, key=lambda m: m.joined_at)[:count]
            elif selection_method == 'newest_members':
                selected_memberships = sorted(memberships, key=lambda m: m.joined_at, reverse=True)[:count]
            else:  # random
                import random
                selected_memberships = random.sample(memberships, count)
            
            selected_user_ids = [m.user_id for m in selected_memberships]
            
            # Use bulk update to set the selected participants
            success, message, stats = ParticipantService.bulk_update_participants(
                group_id=group_id,
                participant_user_ids=selected_user_ids,
                updated_by_user_id=selected_by_user_id
            )
            
            if success and stats:
                stats['selection_method'] = selection_method
                stats['requested_count'] = count
            
            return success, message, stats
            
        except Exception as e:
            current_app.logger.error(f"Error in auto participant selection: {e}")
            return False, "An error occurred during automatic selection", None
    
    @staticmethod
    def get_participant_history(group_id, limit=50):
        """
        Get history of participant changes for a group
        
        Args:
            group_id: Group ID
            limit: Maximum number of records to return
            
        Returns:
            List of participant history records
        """
        try:
            # Get all participant records (active and inactive) ordered by selection date
            participants = ActiveParticipant.query.filter_by(
                group_id=group_id
            ).order_by(ActiveParticipant.selected_at.desc()).limit(limit).all()
            
            history = []
            for participant in participants:
                history.append({
                    'user_id': participant.user_id,
                    'user_name': participant.user.name,
                    'user_email': participant.user.email,
                    'selected_at': participant.selected_at,
                    'is_active': participant.is_active,
                    'status': 'Active' if participant.is_active else 'Removed'
                })
            
            return history
            
        except Exception as e:
            current_app.logger.error(f"Error getting participant history: {e}")
            return []