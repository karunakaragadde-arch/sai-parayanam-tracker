"""
Group management API routes
"""
from flask import request, jsonify, current_app
from flask_login import current_user
from app.api import bp
from app.auth.decorators import login_required
from app.auth.permissions import PermissionChecker
from app.services.group_service import GroupService
from app.services.community_service import CommunityService


@bp.route('/communities/<int:community_id>/groups', methods=['GET'])
@login_required
def get_community_groups(community_id):
    """Get all groups in a community"""
    try:
        # Check if user can access this community
        if not (current_user.is_system_super_admin() or 
                PermissionChecker.can_manage_community(community_id) or
                community_id in [c.id for c in CommunityService.get_communities_for_user(current_user.id)['member_communities']]):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        community = CommunityService.get_community(community_id)
        if not community:
            return jsonify({
                'success': False,
                'message': 'Community not found'
            }), 404
        
        groups = GroupService.get_groups_by_community(community_id)
        can_manage_community = PermissionChecker.can_manage_community(community_id)
        
        groups_data = []
        for group in groups:
            group_data = {
                'id': group.id,
                'name': group.name,
                'description': group.description,
                'member_count': group.get_member_count(),
                'max_members': group.max_members,
                'min_members': group.min_members,
                'is_full': group.is_full(),
                'has_space': group.has_space(),
                'active_participants_count': group.get_active_participants_count(),
                'created_at': group.created_at.isoformat(),
                'can_manage': can_manage_community or PermissionChecker.can_manage_group(group.id, community_id),
                'can_join': PermissionChecker.can_join_group(group.id),
                'can_leave': PermissionChecker.can_leave_group(group.id)
            }
            groups_data.append(group_data)
        
        return jsonify({
            'success': True,
            'community': {
                'id': community.id,
                'name': community.name,
                'description': community.description
            },
            'groups': groups_data,
            'can_create_groups': PermissionChecker.can_create_group(community_id)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching groups for community {community_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while fetching community groups'
        }), 500


@bp.route('/communities/<int:community_id>/groups', methods=['POST'])
@login_required
def create_group(community_id):
    """Create a new group in a community"""
    try:
        # Check permissions
        if not PermissionChecker.can_create_group(community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        max_members = data.get('max_members', 56)
        min_members = data.get('min_members', 53)
        
        if not name:
            return jsonify({
                'success': False,
                'message': 'Group name is required'
            }), 400
        
        if len(name) > 100:
            return jsonify({
                'success': False,
                'message': 'Group name must be 100 characters or less'
            }), 400
        
        # Validate member limits
        try:
            max_members = int(max_members)
            min_members = int(min_members)
        except (ValueError, TypeError):
            return jsonify({
                'success': False,
                'message': 'Member limits must be valid numbers'
            }), 400
        
        group, success, message = GroupService.create_group(
            community_id=community_id,
            name=name,
            description=description if description else None,
            max_members=max_members,
            min_members=min_members,
            created_by_user_id=current_user.id
        )
        
        if success:
            stats = GroupService.get_group_stats(group.id)
            return jsonify({
                'success': True,
                'message': message,
                'group': {
                    'id': group.id,
                    'name': group.name,
                    'description': group.description,
                    'community_id': group.community_id,
                    'member_count': stats['member_count'],
                    'max_members': group.max_members,
                    'min_members': group.min_members,
                    'active_participants_count': stats['active_participants_count'],
                    'created_at': group.created_at.isoformat(),
                    'is_full': stats['is_full'],
                    'has_space': stats['has_space']
                }
            }), 201
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error creating group: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while creating the group'
        }), 500


@bp.route('/groups/<int:group_id>', methods=['GET'])
@login_required
def get_group(group_id):
    """Get group details"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check if user can access this group
        if not (current_user.is_system_super_admin() or 
                PermissionChecker.can_manage_group(group_id, group.community_id) or
                group.community_id in [c.id for c in CommunityService.get_communities_for_user(current_user.id)['member_communities']]):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        stats = GroupService.get_group_stats(group_id)
        can_manage = PermissionChecker.can_manage_group(group_id, group.community_id)
        
        group_data = {
            'id': group.id,
            'name': group.name,
            'description': group.description,
            'community_id': group.community_id,
            'community_name': group.community.name,
            'member_count': stats['member_count'],
            'max_members': group.max_members,
            'min_members': group.min_members,
            'active_participants_count': stats['active_participants_count'],
            'capacity_utilization': stats['capacity_utilization'],
            'participation_rate': stats['participation_rate'],
            'available_spots': stats['available_spots'],
            'is_full': stats['is_full'],
            'has_space': stats['has_space'],
            'created_at': group.created_at.isoformat(),
            'can_manage': can_manage,
            'can_join': PermissionChecker.can_join_group(group_id),
            'can_leave': PermissionChecker.can_leave_group(group_id)
        }
        
        # Include detailed information if user can manage
        if can_manage:
            group_data['members'] = [{
                'id': membership.user.id,
                'name': membership.user.name,
                'email': membership.user.email,
                'profile_picture': membership.user.profile_picture,
                'joined_at': membership.joined_at.isoformat(),
                'is_active_participant': membership.user_id in [ap.user_id for ap in stats['active_participants']]
            } for membership in stats['memberships']]
            
            group_data['admins'] = [{
                'id': admin.id,
                'user_id': admin.user_id,
                'user_name': admin.user.name,
                'user_email': admin.user.email,
                'assigned_at': admin.assigned_at.isoformat()
            } for admin in stats['admins']]
        
        return jsonify({
            'success': True,
            'group': group_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching group {group_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while fetching group details'
        }), 500


@bp.route('/groups/<int:group_id>', methods=['PUT'])
@login_required
def update_group(group_id):
    """Update group information"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        name = data.get('name', '').strip() if data.get('name') else None
        description = data.get('description', '').strip() if 'description' in data else None
        max_members = data.get('max_members')
        min_members = data.get('min_members')
        
        if name and len(name) > 100:
            return jsonify({
                'success': False,
                'message': 'Group name must be 100 characters or less'
            }), 400
        
        # Validate member limits if provided
        if max_members is not None:
            try:
                max_members = int(max_members)
            except (ValueError, TypeError):
                return jsonify({
                    'success': False,
                    'message': 'Maximum members must be a valid number'
                }), 400
        
        if min_members is not None:
            try:
                min_members = int(min_members)
            except (ValueError, TypeError):
                return jsonify({
                    'success': False,
                    'message': 'Minimum members must be a valid number'
                }), 400
        
        updated_group, success, message = GroupService.update_group(
            group_id=group_id,
            name=name,
            description=description,
            max_members=max_members,
            min_members=min_members,
            updated_by_user_id=current_user.id
        )
        
        if success:
            stats = GroupService.get_group_stats(updated_group.id)
            return jsonify({
                'success': True,
                'message': message,
                'group': {
                    'id': updated_group.id,
                    'name': updated_group.name,
                    'description': updated_group.description,
                    'community_id': updated_group.community_id,
                    'member_count': stats['member_count'],
                    'max_members': updated_group.max_members,
                    'min_members': updated_group.min_members,
                    'active_participants_count': stats['active_participants_count'],
                    'created_at': updated_group.created_at.isoformat(),
                    'is_full': stats['is_full'],
                    'has_space': stats['has_space']
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error updating group {group_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while updating the group'
        }), 500


@bp.route('/groups/<int:group_id>', methods=['DELETE'])
@login_required
def delete_group(group_id):
    """Delete a group"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions (only community admins and system super admins can delete groups)
        if not (current_user.is_system_super_admin() or 
                PermissionChecker.can_manage_community(group.community_id)):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        success, message = GroupService.delete_group(
            group_id=group_id,
            deleted_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error deleting group {group_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while deleting the group'
        }), 500


@bp.route('/groups/<int:group_id>/join', methods=['POST'])
@login_required
def join_group(group_id):
    """Join a group"""
    try:
        membership, success, message = GroupService.join_group(
            group_id=group_id,
            user_id=current_user.id,
            joined_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'membership': {
                    'id': membership.id,
                    'group_id': membership.group_id,
                    'user_id': membership.user_id,
                    'joined_at': membership.joined_at.isoformat()
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error joining group {group_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while joining the group'
        }), 500


@bp.route('/groups/<int:group_id>/leave', methods=['POST'])
@login_required
def leave_group(group_id):
    """Leave a group"""
    try:
        success, message = GroupService.leave_group(
            group_id=group_id,
            user_id=current_user.id,
            left_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error leaving group {group_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while leaving the group'
        }), 500


@bp.route('/groups/<int:group_id>/members/<int:user_id>', methods=['POST'])
@login_required
def add_member_to_group(group_id, user_id):
    """Add a member to a group (admin action)"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        membership, success, message = GroupService.join_group(
            group_id=group_id,
            user_id=user_id,
            joined_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'membership': {
                    'id': membership.id,
                    'group_id': membership.group_id,
                    'user_id': membership.user_id,
                    'user_name': membership.user.name,
                    'user_email': membership.user.email,
                    'joined_at': membership.joined_at.isoformat()
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error adding member to group: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while adding the member'
        }), 500


@bp.route('/groups/<int:group_id>/members/<int:user_id>', methods=['DELETE'])
@login_required
def remove_member_from_group(group_id, user_id):
    """Remove a member from a group (admin action)"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        success, message = GroupService.leave_group(
            group_id=group_id,
            user_id=user_id,
            left_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error removing member from group: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while removing the member'
        }), 500


@bp.route('/users/<int:user_id>/groups', methods=['GET'])
@login_required
def get_user_groups(user_id):
    """Get all groups that a user is a member of"""
    try:
        # Users can only view their own groups unless they're admins
        if user_id != current_user.id and not current_user.is_system_super_admin():
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        groups_data = GroupService.get_user_groups(user_id)
        
        user_groups = [{
            'group': {
                'id': item['group'].id,
                'name': item['group'].name,
                'description': item['group'].description,
                'community_id': item['group'].community_id,
                'community_name': item['community_name'],
                'member_count': item['group'].get_member_count(),
                'max_members': item['group'].max_members,
                'is_full': item['group'].is_full()
            },
            'membership': {
                'joined_at': item['membership'].joined_at.isoformat(),
                'is_active': item['membership'].is_active
            },
            'is_admin': item['is_admin'],
            'is_active_participant': item['is_active_participant']
        } for item in groups_data]
        
        return jsonify({
            'success': True,
            'groups': user_groups,
            'total_groups': len(user_groups),
            'can_join_more': current_user.can_join_group() if user_id == current_user.id else None
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching user groups: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while fetching user groups'
        }), 500


@bp.route('/groups/<int:group_id>/participants', methods=['GET'])
@login_required
def get_group_participants(group_id):
    """Get active participants for a group"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        from app.services.participant_service import ParticipantService
        participants_data = ParticipantService.get_group_participants(group_id)
        
        if not participants_data:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Format response data
        active_participants = [{
            'user_id': item['user_id'],
            'user_name': item['user'].name,
            'user_email': item['user'].email,
            'user_profile_picture': item['user'].profile_picture,
            'selected_at': item['selected_at'].isoformat(),
            'joined_at': item['joined_at'].isoformat()
        } for item in participants_data['active_participants']]
        
        non_participants = [{
            'user_id': item['user_id'],
            'user_name': item['user'].name,
            'user_email': item['user'].email,
            'user_profile_picture': item['user'].profile_picture,
            'joined_at': item['joined_at'].isoformat()
        } for item in participants_data['non_participants']]
        
        return jsonify({
            'success': True,
            'group': {
                'id': participants_data['group'].id,
                'name': participants_data['group'].name,
                'community_id': participants_data['group'].community_id
            },
            'active_participants': active_participants,
            'non_participants': non_participants,
            'stats': {
                'active_count': participants_data['active_count'],
                'available_count': participants_data['available_count'],
                'total_members': participants_data['total_members'],
                'max_participants': participants_data['max_participants'],
                'can_add_more': participants_data['can_add_more'],
                'spots_remaining': participants_data['spots_remaining']
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching group participants: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while fetching participants'
        }), 500


@bp.route('/groups/<int:group_id>/participants/<int:user_id>', methods=['POST'])
@login_required
def add_active_participant(group_id, user_id):
    """Add a user as an active participant"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        from app.services.participant_service import ParticipantService
        participant, success, message = ParticipantService.add_active_participant(
            group_id=group_id,
            user_id=user_id,
            selected_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'participant': {
                    'user_id': participant.user_id,
                    'user_name': participant.user.name,
                    'user_email': participant.user.email,
                    'selected_at': participant.selected_at.isoformat()
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error adding active participant: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while adding the participant'
        }), 500


@bp.route('/groups/<int:group_id>/participants/<int:user_id>', methods=['DELETE'])
@login_required
def remove_active_participant(group_id, user_id):
    """Remove a user from active participants"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        from app.services.participant_service import ParticipantService
        success, message = ParticipantService.remove_active_participant(
            group_id=group_id,
            user_id=user_id,
            removed_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error removing active participant: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while removing the participant'
        }), 500


@bp.route('/groups/<int:group_id>/participants/bulk', methods=['PUT'])
@login_required
def bulk_update_participants(group_id):
    """Bulk update active participants"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        participant_user_ids = data.get('participant_user_ids', [])
        
        if not isinstance(participant_user_ids, list):
            return jsonify({
                'success': False,
                'message': 'participant_user_ids must be a list'
            }), 400
        
        from app.services.participant_service import ParticipantService
        success, message, stats = ParticipantService.bulk_update_participants(
            group_id=group_id,
            participant_user_ids=participant_user_ids,
            updated_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'stats': stats
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error in bulk participant update: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while updating participants'
        }), 500


@bp.route('/groups/<int:group_id>/participants/auto-select', methods=['POST'])
@login_required
def auto_select_participants(group_id):
    """Automatically select active participants"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({
                'success': False,
                'message': 'Group not found'
            }), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        data = request.get_json() or {}
        count = data.get('count', 51)
        selection_method = data.get('selection_method', 'random')
        
        # Validate inputs
        if count < 1 or count > 51:
            return jsonify({
                'success': False,
                'message': 'Count must be between 1 and 51'
            }), 400
        
        if selection_method not in ['random', 'oldest_members', 'newest_members']:
            return jsonify({
                'success': False,
                'message': 'Invalid selection method'
            }), 400
        
        from app.services.participant_service import ParticipantService
        success, message, stats = ParticipantService.auto_select_participants(
            group_id=group_id,
            count=count,
            selection_method=selection_method,
            selected_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'stats': stats
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error in auto participant selection: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred during automatic selection'
        }), 500