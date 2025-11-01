"""
Community management web interface routes
"""
from flask import render_template, request, flash, redirect, url_for, current_app
from flask_login import current_user
from app.main import bp
from app.auth.decorators import login_required, system_super_admin_required, community_admin_required
from app.auth.permissions import PermissionChecker
from app.services.community_service import CommunityService
from app.models.user import User


@bp.route('/communities')
@login_required
def communities():
    """Community listing page"""
    try:
        if current_user.is_system_super_admin():
            # System super admins can see all communities
            communities = CommunityService.get_all_communities()
            communities_data = []
            
            for community in communities:
                stats = CommunityService.get_community_stats(community.id)
                communities_data.append({
                    'community': community,
                    'stats': stats,
                    'can_manage': True
                })
        else:
            # Regular users see communities they have access to
            user_communities = CommunityService.get_communities_for_user(current_user.id)
            communities_data = []
            
            # Add admin communities
            for community in user_communities['admin_communities']:
                stats = CommunityService.get_community_stats(community.id)
                communities_data.append({
                    'community': community,
                    'stats': stats,
                    'can_manage': True,
                    'access_type': 'admin'
                })
            
            # Add member communities
            for community in user_communities['member_communities']:
                stats = CommunityService.get_community_stats(community.id)
                communities_data.append({
                    'community': community,
                    'stats': stats,
                    'can_manage': False,
                    'access_type': 'member'
                })
        
        return render_template('communities/list.html',
                             title='Communities',
                             communities=communities_data,
                             can_create=current_user.is_system_super_admin())
        
    except Exception as e:
        current_app.logger.error(f"Error loading communities page: {e}")
        flash('An error occurred while loading communities.', 'error')
        return redirect(url_for('main.index'))


@bp.route('/communities/create', methods=['GET', 'POST'])
@system_super_admin_required
def create_community():
    """Create community page"""
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            
            if not name:
                flash('Community name is required.', 'error')
                return render_template('communities/create.html', title='Create Community')
            
            if len(name) > 100:
                flash('Community name must be 100 characters or less.', 'error')
                return render_template('communities/create.html', title='Create Community')
            
            community, success, message = CommunityService.create_community(
                name=name,
                description=description if description else None,
                created_by_user_id=current_user.id
            )
            
            if success:
                flash(message, 'success')
                return redirect(url_for('main.community_detail', community_id=community.id))
            else:
                flash(message, 'error')
                
        except Exception as e:
            current_app.logger.error(f"Error creating community: {e}")
            flash('An error occurred while creating the community.', 'error')
    
    return render_template('communities/create.html', title='Create Community')


@bp.route('/communities/<int:community_id>')
@login_required
def community_detail(community_id):
    """Community detail page"""
    try:
        # Check if user can access this community
        if not (current_user.is_system_super_admin() or 
                PermissionChecker.can_manage_community(community_id) or
                community_id in [c.id for c in CommunityService.get_communities_for_user(current_user.id)['member_communities']]):
            flash('Access denied.', 'error')
            return redirect(url_for('main.communities'))
        
        stats = CommunityService.get_community_stats(community_id)
        if not stats:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        can_manage = PermissionChecker.can_manage_community(community_id)
        can_create_groups = PermissionChecker.can_create_group(community_id)
        can_assign_admins = PermissionChecker.can_assign_admin_roles('community_admin', community_id)
        
        return render_template('communities/detail.html',
                             title=f'Community: {stats["community"].name}',
                             community=stats['community'],
                             stats=stats,
                             can_manage=can_manage,
                             can_create_groups=can_create_groups,
                             can_assign_admins=can_assign_admins)
        
    except Exception as e:
        current_app.logger.error(f"Error loading community detail: {e}")
        flash('An error occurred while loading community details.', 'error')
        return redirect(url_for('main.communities'))


@bp.route('/communities/<int:community_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_community(community_id):
    """Edit community page"""
    try:
        # Check permissions
        if not PermissionChecker.can_manage_community(community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.communities'))
        
        community = CommunityService.get_community(community_id)
        if not community:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            
            if not name:
                flash('Community name is required.', 'error')
                return render_template('communities/edit.html',
                                     title=f'Edit Community: {community.name}',
                                     community=community)
            
            if len(name) > 100:
                flash('Community name must be 100 characters or less.', 'error')
                return render_template('communities/edit.html',
                                     title=f'Edit Community: {community.name}',
                                     community=community)
            
            updated_community, success, message = CommunityService.update_community(
                community_id=community_id,
                name=name,
                description=description if description else None,
                updated_by_user_id=current_user.id
            )
            
            if success:
                flash(message, 'success')
                return redirect(url_for('main.community_detail', community_id=community_id))
            else:
                flash(message, 'error')
        
        return render_template('communities/edit.html',
                             title=f'Edit Community: {community.name}',
                             community=community)
        
    except Exception as e:
        current_app.logger.error(f"Error editing community: {e}")
        flash('An error occurred while editing the community.', 'error')
        return redirect(url_for('main.communities'))


@bp.route('/communities/<int:community_id>/delete', methods=['POST'])
@system_super_admin_required
def delete_community(community_id):
    """Delete community"""
    try:
        success, message = CommunityService.delete_community(
            community_id=community_id,
            deleted_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error deleting community: {e}")
        flash('An error occurred while deleting the community.', 'error')
    
    return redirect(url_for('main.communities'))


@bp.route('/communities/<int:community_id>/admins')
@login_required
def community_admins(community_id):
    """Community admin management page"""
    try:
        # Check permissions
        if not PermissionChecker.can_assign_admin_roles('community_admin', community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.community_detail', community_id=community_id))
        
        community = CommunityService.get_community(community_id)
        if not community:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        stats = CommunityService.get_community_stats(community_id)
        
        # Get all users for admin assignment (excluding current admins)
        current_admin_user_ids = [admin.user_id for admin in stats['admins']]
        available_users = User.query.filter(
            User.is_active == True,
            ~User.id.in_(current_admin_user_ids)
        ).order_by(User.name).all()
        
        can_assign_super_admin = PermissionChecker.can_assign_admin_roles('community_super_admin', community_id)
        
        return render_template('communities/admins.html',
                             title=f'Manage Admins: {community.name}',
                             community=community,
                             admins=stats['admins'],
                             available_users=available_users,
                             can_assign_super_admin=can_assign_super_admin)
        
    except Exception as e:
        current_app.logger.error(f"Error loading community admins page: {e}")
        flash('An error occurred while loading admin management.', 'error')
        return redirect(url_for('main.community_detail', community_id=community_id))


@bp.route('/communities/<int:community_id>/admins/assign', methods=['POST'])
@login_required
def assign_community_admin(community_id):
    """Assign community admin role"""
    try:
        # Check permissions
        if not PermissionChecker.can_assign_admin_roles('community_admin', community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.community_detail', community_id=community_id))
        
        user_id = request.form.get('user_id')
        role_type = request.form.get('role_type', 'community_admin')
        
        if not user_id:
            flash('Please select a user.', 'error')
            return redirect(url_for('main.community_admins', community_id=community_id))
        
        if role_type not in ['community_admin', 'community_super_admin']:
            flash('Invalid role type.', 'error')
            return redirect(url_for('main.community_admins', community_id=community_id))
        
        # Check if current user can assign this specific role type
        if not PermissionChecker.can_assign_admin_roles(role_type, community_id):
            flash(f'Access denied for assigning {role_type} role.', 'error')
            return redirect(url_for('main.community_admins', community_id=community_id))
        
        admin_role, success, message = CommunityService.assign_community_admin(
            community_id=community_id,
            user_id=int(user_id),
            role_type=role_type,
            assigned_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error assigning community admin: {e}")
        flash('An error occurred while assigning the admin role.', 'error')
    
    return redirect(url_for('main.community_admins', community_id=community_id))


@bp.route('/communities/<int:community_id>/admins/<int:user_id>/remove', methods=['POST'])
@login_required
def remove_community_admin(community_id, user_id):
    """Remove community admin role"""
    try:
        # Check permissions
        if not PermissionChecker.can_assign_admin_roles('community_admin', community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.community_detail', community_id=community_id))
        
        role_type = request.form.get('role_type', 'community_admin')
        
        if role_type not in ['community_admin', 'community_super_admin']:
            flash('Invalid role type.', 'error')
            return redirect(url_for('main.community_admins', community_id=community_id))
        
        success, message = CommunityService.remove_community_admin(
            community_id=community_id,
            user_id=user_id,
            role_type=role_type,
            removed_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            
    except Exception as e:
        current_app.logger.error(f"Error removing community admin: {e}")
        flash('An error occurred while removing the admin role.', 'error')
    
    return redirect(url_for('main.community_admins', community_id=community_id))