"""
Group management web interface routes
"""
from flask import render_template, request, flash, redirect, url_for, current_app
from flask_login import current_user
from app.main import bp
from app.auth.decorators import login_required
from app.auth.permissions import PermissionChecker
from app.services.group_service import GroupService
from app.services.community_service import CommunityService
from app.models.user import User


@bp.route('/communities/<int:community_id>/groups')
@login_required
def community_groups(community_id):
    """Community groups listing page"""
    try:
        # Check if user can access this community
        if not (current_user.is_system_super_admin() or 
                PermissionChecker.can_manage_community(community_id) or
                community_id in [c.id for c in CommunityService.get_communities_for_user(current_user.id)['member_communities']]):
            flash('Access denied.', 'error')
            return redirect(url_for('main.communities'))
        
        community = CommunityService.get_community(community_id)
        if not community:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        groups = GroupService.get_groups_by_community(community_id)
        can_create_groups = PermissionChecker.can_create_group(community_id)
        can_manage_community = PermissionChecker.can_manage_community(community_id)
        
        # Add additional info for each group
        groups_data = []
        for group in groups:
            stats = GroupService.get_group_stats(group.id)
            groups_data.append({
                'group': group,
                'stats': stats,
                'can_manage': can_manage_community or PermissionChecker.can_manage_group(group.id, community_id),
                'can_join': PermissionChecker.can_join_group(group.id),
                'can_leave': PermissionChecker.can_leave_group(group.id)
            })
        
        return render_template('groups/list.html',
                             title=f'Groups: {community.name}',
                             community=community,
                             groups=groups_data,
                             can_create_groups=can_create_groups,
                             can_manage_community=can_manage_community)
        
    except Exception as e:
        current_app.logger.error(f"Error loading community groups page: {e}")
        flash('An error occurred while loading groups.', 'error')
        return redirect(url_for('main.community_detail', community_id=community_id))


@bp.route('/communities/<int:community_id>/groups/create', methods=['GET', 'POST'])
@login_required
def create_group(community_id):
    """Create group page"""
    try:
        # Check permissions
        if not PermissionChecker.can_create_group(community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.community_groups', community_id=community_id))
        
        community = CommunityService.get_community(community_id)
        if not community:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            max_members = request.form.get('max_members', 56, type=int)
            min_members = request.form.get('min_members', 53, type=int)
            
            if not name:
                flash('Group name is required.', 'error')
                return render_template('groups/create.html',
                                     title=f'Create Group: {community.name}',
                                     community=community)
            
            if len(name) > 100:
                flash('Group name must be 100 characters or less.', 'error')
                return render_template('groups/create.html',
                                     title=f'Create Group: {community.name}',
                                     community=community)
            
            group, success, message = GroupService.create_group(
                community_id=community_id,
                name=name,
                description=description if description else None,
                max_members=max_members,
                min_members=min_members,
                created_by_user_id=current_user.id
            )
            
            if success:
                flash(message, 'success')
                return redirect(url_for('main.group_detail', group_id=group.id))
            else:
                flash(message, 'error')
        
        return render_template('groups/create.html',
                             title=f'Create Group: {community.name}',
                             community=community)
        
    except Exception as e:
        current_app.logger.error(f"Error creating group: {e}")
        flash('An error occurred while creating the group.', 'error')
        return redirect(url_for('main.community_groups', community_id=community_id))


@bp.route('/groups/<int:group_id>')
@login_required
def group_detail(group_id):
    """Group detail page"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check if user can access this group
        if not (current_user.is_system_super_admin() or 
                PermissionChecker.can_manage_group(group_id, group.community_id) or
                group.community_id in [c.id for c in CommunityService.get_communities_for_user(current_user.id)['member_communities']]):
            flash('Access denied.', 'error')
            return redirect(url_for('main.communities'))
        
        stats = GroupService.get_group_stats(group_id)
        can_manage = PermissionChecker.can_manage_group(group_id, group.community_id)
        can_join = PermissionChecker.can_join_group(group_id)
        can_leave = PermissionChecker.can_leave_group(group_id)
        can_manage_participants = PermissionChecker.can_manage_active_participants(group_id, group.community_id)
        
        return render_template('groups/detail.html',
                             title=f'Group: {group.name}',
                             group=group,
                             stats=stats,
                             can_manage=can_manage,
                             can_join=can_join,
                             can_leave=can_leave,
                             can_manage_participants=can_manage_participants)
        
    except Exception as e:
        current_app.logger.error(f"Error loading group detail: {e}")
        flash('An error occurred while loading group details.', 'error')
        return redirect(url_for('main.communities'))


@bp.route('/groups/<int:group_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_group(group_id):
    """Edit group page"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            max_members = request.form.get('max_members', type=int)
            min_members = request.form.get('min_members', type=int)
            
            if not name:
                flash('Group name is required.', 'error')
                return render_template('groups/edit.html',
                                     title=f'Edit Group: {group.name}',
                                     group=group)
            
            if len(name) > 100:
                flash('Group name must be 100 characters or less.', 'error')
                return render_template('groups/edit.html',
                                     title=f'Edit Group: {group.name}',
                                     group=group)
            
            updated_group, success, message = GroupService.update_group(
                group_id=group_id,
                name=name,
                description=description if description else None,
                max_members=max_members,
                min_members=min_members,
                updated_by_user_id=current_user.id
            )
            
            if success:
                flash(message, 'success')
                return redirect(url_for('main.group_detail', group_id=group_id))
            else:
                flash(message, 'error')
        
        return render_template('groups/edit.html',
                             title=f'Edit Group: {group.name}',
                             group=group)
        
    except Exception as e:
        current_app.logger.error(f"Error editing group: {e}")
        flash('An error occurred while editing the group.', 'error')
        return redirect(url_for('main.group_detail', group_id=group_id))


@bp.route('/groups/<int:group_id>/delete', methods=['POST'])
@login_required
def delete_group(group_id):
    """Delete group"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        community_id = group.community_id
        
        # Check permissions (only community admins and system super admins can delete groups)
        if not (current_user.is_system_super_admin() or 
                PermissionChecker.can_manage_community(community_id)):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        success, message = GroupService.delete_group(
            group_id=group_id,
            deleted_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
    except Exception as e:
        current_app.logger.error(f"Error deleting group: {e}")
        flash('An error occurred while deleting the group.', 'error')
    
    return redirect(url_for('main.community_groups', community_id=community_id))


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
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error joining group: {e}")
        flash('An error occurred while joining the group.', 'error')
    
    return redirect(url_for('main.group_detail', group_id=group_id))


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
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error leaving group: {e}")
        flash('An error occurred while leaving the group.', 'error')
    
    return redirect(url_for('main.group_detail', group_id=group_id))


@bp.route('/groups/<int:group_id>/members')
@login_required
def group_members(group_id):
    """Group member management page"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        stats = GroupService.get_group_stats(group_id)
        
        # Get available users for adding to group (users in same community not already in this group)
        community_user_ids = set()
        for comm_group in GroupService.get_groups_by_community(group.community_id):
            for membership in comm_group.get_active_memberships():
                community_user_ids.add(membership.user_id)
        
        current_member_ids = [membership.user_id for membership in stats['memberships']]
        available_user_ids = community_user_ids - set(current_member_ids)
        
        available_users = User.query.filter(
            User.id.in_(available_user_ids),
            User.is_active == True
        ).order_by(User.name).all() if available_user_ids else []
        
        return render_template('groups/members.html',
                             title=f'Manage Members: {group.name}',
                             group=group,
                             stats=stats,
                             available_users=available_users)
        
    except Exception as e:
        current_app.logger.error(f"Error loading group members page: {e}")
        flash('An error occurred while loading member management.', 'error')
        return redirect(url_for('main.group_detail', group_id=group_id))


@bp.route('/groups/<int:group_id>/members/add', methods=['POST'])
@login_required
def add_member_to_group(group_id):
    """Add member to group"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        user_id = request.form.get('user_id')
        if not user_id:
            flash('Please select a user.', 'error')
            return redirect(url_for('main.group_members', group_id=group_id))
        
        membership, success, message = GroupService.join_group(
            group_id=group_id,
            user_id=int(user_id),
            joined_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error adding member to group: {e}")
        flash('An error occurred while adding the member.', 'error')
    
    return redirect(url_for('main.group_members', group_id=group_id))


@bp.route('/groups/<int:group_id>/members/<int:user_id>/remove', methods=['POST'])
@login_required
def remove_member_from_group(group_id, user_id):
    """Remove member from group"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        success, message = GroupService.leave_group(
            group_id=group_id,
            user_id=user_id,
            left_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error removing member from group: {e}")
        flash('An error occurred while removing the member.', 'error')
    
    return redirect(url_for('main.group_members', group_id=group_id))


@bp.route('/groups')
@login_required
def groups():
    """Groups discovery page - show all available groups for joining"""
    try:
        from app.services.community_service import CommunityService
        
        # Get all communities and their groups
        communities = CommunityService.get_all_communities()
        
        groups_data = []
        user_group_ids = set()
        
        # Get user's current group memberships
        user_memberships = current_user.get_active_group_memberships()
        user_group_ids = {membership.group_id for membership in user_memberships}
        
        for community in communities:
            community_groups = GroupService.get_groups_by_community(community.id)
            
            for group in community_groups:
                stats = GroupService.get_group_stats(group.id)
                
                # Determine if user can join this group
                can_join, join_message = group.can_user_join(current_user)
                is_member = group.id in user_group_ids
                
                group_info = {
                    'group': group,
                    'community': community,
                    'stats': stats,
                    'can_join': can_join and not is_member,
                    'is_member': is_member,
                    'join_message': join_message,
                    'member_count': stats['member_count'],
                    'is_full': group.is_full(),
                    'has_space': group.has_space()
                }
                
                groups_data.append(group_info)
        
        # Sort groups by community name, then by group name
        groups_data.sort(key=lambda x: (x['community'].name, x['group'].name))
        
        return render_template('groups/discover.html',
                             title='Discover Groups',
                             groups_data=groups_data,
                             user_group_count=len(user_memberships),
                             can_join_more=current_user.can_join_group(),
                             max_groups=3)
        
    except Exception as e:
        current_app.logger.error(f"Error loading groups discovery page: {e}")
        flash('An error occurred while loading groups.', 'error')
        return redirect(url_for('main.index'))


@bp.route('/my-groups')
@login_required
def my_groups():
    """User's groups page"""
    try:
        groups_data = GroupService.get_user_groups(current_user.id)
        
        return render_template('groups/my_groups.html',
                             title='My Groups',
                             groups=groups_data,
                             can_join_more=current_user.can_join_group())
        
    except Exception as e:
        current_app.logger.error(f"Error loading user groups page: {e}")
        flash('An error occurred while loading your groups.', 'error')
        return redirect(url_for('main.index'))


@bp.route('/groups/<int:group_id>/participants')
@login_required
def group_participants(group_id):
    """Group active participants management page"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        from app.services.participant_service import ParticipantService
        participants_data = ParticipantService.get_group_participants(group_id)
        
        if not participants_data:
            flash('Error loading participant data.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        return render_template('groups/participants.html',
                             title=f'Manage Participants: {group.name}',
                             group=group,
                             participants_data=participants_data)
        
    except Exception as e:
        current_app.logger.error(f"Error loading group participants page: {e}")
        flash('An error occurred while loading participant management.', 'error')
        return redirect(url_for('main.group_detail', group_id=group_id))


@bp.route('/groups/<int:group_id>/participants/<int:user_id>/add', methods=['POST'])
@login_required
def add_active_participant(group_id, user_id):
    """Add user as active participant"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        from app.services.participant_service import ParticipantService
        participant, success, message = ParticipantService.add_active_participant(
            group_id=group_id,
            user_id=user_id,
            selected_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error adding active participant: {e}")
        flash('An error occurred while adding the participant.', 'error')
    
    return redirect(url_for('main.group_participants', group_id=group_id))


@bp.route('/groups/<int:group_id>/participants/<int:user_id>/remove', methods=['POST'])
@login_required
def remove_active_participant(group_id, user_id):
    """Remove user from active participants"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        from app.services.participant_service import ParticipantService
        success, message = ParticipantService.remove_active_participant(
            group_id=group_id,
            user_id=user_id,
            removed_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error removing active participant: {e}")
        flash('An error occurred while removing the participant.', 'error')
    
    return redirect(url_for('main.group_participants', group_id=group_id))


@bp.route('/groups/<int:group_id>/participants/bulk-update', methods=['POST'])
@login_required
def bulk_update_participants(group_id):
    """Bulk update active participants"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        # Get selected participant user IDs from form
        participant_user_ids = request.form.getlist('participant_user_ids')
        participant_user_ids = [int(uid) for uid in participant_user_ids if uid.isdigit()]
        
        from app.services.participant_service import ParticipantService
        success, message, stats = ParticipantService.bulk_update_participants(
            group_id=group_id,
            participant_user_ids=participant_user_ids,
            updated_by_user_id=current_user.id
        )
        
        if success:
            flash(f"{message} (Added: {stats['added']}, Removed: {stats['removed']}, Reactivated: {stats['reactivated']})", 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error in bulk participant update: {e}")
        flash('An error occurred while updating participants.', 'error')
    
    return redirect(url_for('main.group_participants', group_id=group_id))


@bp.route('/groups/<int:group_id>/participants/auto-select', methods=['POST'])
@login_required
def auto_select_participants(group_id):
    """Auto-select active participants"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_active_participants(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        count = request.form.get('count', 51, type=int)
        selection_method = request.form.get('selection_method', 'random')
        
        # Validate inputs
        if count < 1 or count > 51:
            flash('Count must be between 1 and 51.', 'error')
            return redirect(url_for('main.group_participants', group_id=group_id))
        
        if selection_method not in ['random', 'oldest_members', 'newest_members']:
            flash('Invalid selection method.', 'error')
            return redirect(url_for('main.group_participants', group_id=group_id))
        
        from app.services.participant_service import ParticipantService
        success, message, stats = ParticipantService.auto_select_participants(
            group_id=group_id,
            count=count,
            selection_method=selection_method,
            selected_by_user_id=current_user.id
        )
        
        if success:
            method_name = {
                'random': 'Random Selection',
                'oldest_members': 'Oldest Members',
                'newest_members': 'Newest Members'
            }.get(selection_method, selection_method)
            
            flash(f"{message} using {method_name} (Selected: {stats['total_active']})", 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error in auto participant selection: {e}")
        flash('An error occurred during automatic selection.', 'error')
    
    return redirect(url_for('main.group_participants', group_id=group_id))