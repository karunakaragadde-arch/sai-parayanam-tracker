"""
Community management API routes
"""
from flask import request, jsonify, current_app
from flask_login import current_user
from app.api import bp
from app.auth.decorators import login_required, system_super_admin_required, community_admin_required
from app.auth.permissions import PermissionChecker
from app.services.community_service import CommunityService
from app.models.community import Community


@bp.route('/communities', methods=['GET'])
@login_required
def get_communities():
    """Get all communities accessible to the current user"""
    try:
        if current_user.is_system_super_admin():
            # System super admins can see all communities
            communities = CommunityService.get_all_communities()
            communities_data = []
            
            for community in communities:
                stats = CommunityService.get_community_stats(community.id)
                communities_data.append({
                    'id': community.id,
                    'name': community.name,
                    'description': community.description,
                    'created_at': community.created_at.isoformat(),
                    'total_groups': stats['total_groups'],
                    'total_members': stats['total_members'],
                    'total_admins': stats['total_admins'],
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
                    'id': community.id,
                    'name': community.name,
                    'description': community.description,
                    'created_at': community.created_at.isoformat(),
                    'total_groups': stats['total_groups'],
                    'total_members': stats['total_members'],
                    'total_admins': stats['total_admins'],
                    'can_manage': True,
                    'access_type': 'admin'
                })
            
            # Add member communities
            for community in user_communities['member_communities']:
                stats = CommunityService.get_community_stats(community.id)
                communities_data.append({
                    'id': community.id,
                    'name': community.name,
                    'description': community.description,
                    'created_at': community.created_at.isoformat(),
                    'total_groups': stats['total_groups'],
                    'total_members': stats['total_members'],
                    'can_manage': False,
                    'access_type': 'member'
                })
        
        return jsonify({
            'success': True,
            'communities': communities_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching communities: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while fetching communities'
        }), 500


@bp.route('/communities', methods=['POST'])
@system_super_admin_required
def create_community():
    """Create a new community (system super admin only)"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        
        if not name:
            return jsonify({
                'success': False,
                'message': 'Community name is required'
            }), 400
        
        if len(name) > 100:
            return jsonify({
                'success': False,
                'message': 'Community name must be 100 characters or less'
            }), 400
        
        community, success, message = CommunityService.create_community(
            name=name,
            description=description if description else None,
            created_by_user_id=current_user.id
        )
        
        if success:
            stats = CommunityService.get_community_stats(community.id)
            return jsonify({
                'success': True,
                'message': message,
                'community': {
                    'id': community.id,
                    'name': community.name,
                    'description': community.description,
                    'created_at': community.created_at.isoformat(),
                    'total_groups': stats['total_groups'],
                    'total_members': stats['total_members'],
                    'total_admins': stats['total_admins']
                }
            }), 201
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error creating community: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while creating the community'
        }), 500


@bp.route('/communities/<int:community_id>', methods=['GET'])
@login_required
def get_community(community_id):
    """Get community details"""
    try:
        # Check if user can access this community
        if not (current_user.is_system_super_admin() or 
                PermissionChecker.can_manage_community(community_id) or
                community_id in [c.id for c in CommunityService.get_communities_for_user(current_user.id)['member_communities']]):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        stats = CommunityService.get_community_stats(community_id)
        if not stats:
            return jsonify({
                'success': False,
                'message': 'Community not found'
            }), 404
        
        community = stats['community']
        can_manage = PermissionChecker.can_manage_community(community_id)
        
        community_data = {
            'id': community.id,
            'name': community.name,
            'description': community.description,
            'created_at': community.created_at.isoformat(),
            'total_groups': stats['total_groups'],
            'total_members': stats['total_members'],
            'total_active_participants': stats['total_active_participants'],
            'total_admins': stats['total_admins'],
            'can_manage': can_manage
        }
        
        # Include detailed information if user can manage
        if can_manage:
            community_data['groups'] = [{
                'id': group.id,
                'name': group.name,
                'description': group.description,
                'member_count': group.get_member_count(),
                'active_participants_count': group.get_active_participants_count(),
                'is_full': group.is_full(),
                'created_at': group.created_at.isoformat()
            } for group in stats['groups']]
            
            community_data['admins'] = [{
                'id': admin.id,
                'user_id': admin.user_id,
                'user_name': admin.user.name,
                'user_email': admin.user.email,
                'role_type': admin.role_type,
                'assigned_at': admin.assigned_at.isoformat()
            } for admin in stats['admins']]
        
        return jsonify({
            'success': True,
            'community': community_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching community {community_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while fetching community details'
        }), 500


@bp.route('/communities/<int:community_id>', methods=['PUT'])
@login_required
def update_community(community_id):
    """Update community information"""
    try:
        # Check permissions
        if not PermissionChecker.can_manage_community(community_id):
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
        
        if name and len(name) > 100:
            return jsonify({
                'success': False,
                'message': 'Community name must be 100 characters or less'
            }), 400
        
        community, success, message = CommunityService.update_community(
            community_id=community_id,
            name=name,
            description=description,
            updated_by_user_id=current_user.id
        )
        
        if success:
            stats = CommunityService.get_community_stats(community.id)
            return jsonify({
                'success': True,
                'message': message,
                'community': {
                    'id': community.id,
                    'name': community.name,
                    'description': community.description,
                    'created_at': community.created_at.isoformat(),
                    'total_groups': stats['total_groups'],
                    'total_members': stats['total_members'],
                    'total_admins': stats['total_admins']
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error updating community {community_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while updating the community'
        }), 500


@bp.route('/communities/<int:community_id>', methods=['DELETE'])
@system_super_admin_required
def delete_community(community_id):
    """Delete a community (system super admin only)"""
    try:
        success, message = CommunityService.delete_community(
            community_id=community_id,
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
        current_app.logger.error(f"Error deleting community {community_id}: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while deleting the community'
        }), 500



@bp.route('/communities/<int:community_id>/admins', methods=['POST'])
@login_required
def assign_community_admin(community_id):
    """Assign a community admin role"""
    try:
        # Check permissions
        if not PermissionChecker.can_assign_admin_roles('community_admin', community_id):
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
        
        user_id = data.get('user_id')
        role_type = data.get('role_type', 'community_admin')
        
        if not user_id:
            return jsonify({
                'success': False,
                'message': 'User ID is required'
            }), 400
        
        if role_type not in ['community_admin', 'community_super_admin']:
            return jsonify({
                'success': False,
                'message': 'Invalid role type'
            }), 400
        
        # Check if current user can assign this specific role type
        if not PermissionChecker.can_assign_admin_roles(role_type, community_id):
            return jsonify({
                'success': False,
                'message': f'Access denied for assigning {role_type} role'
            }), 403
        
        admin_role, success, message = CommunityService.assign_community_admin(
            community_id=community_id,
            user_id=user_id,
            role_type=role_type,
            assigned_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'admin_role': {
                    'id': admin_role.id,
                    'user_id': admin_role.user_id,
                    'user_name': admin_role.user.name,
                    'user_email': admin_role.user.email,
                    'role_type': admin_role.role_type,
                    'assigned_at': admin_role.assigned_at.isoformat()
                }
            }), 201
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"Error assigning community admin: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while assigning the admin role'
        }), 500


@bp.route('/communities/<int:community_id>/admins/<int:user_id>', methods=['DELETE'])
@login_required
def remove_community_admin(community_id, user_id):
    """Remove a community admin role"""
    try:
        # Check permissions
        if not PermissionChecker.can_assign_admin_roles('community_admin', community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        data = request.get_json() or {}
        role_type = data.get('role_type', 'community_admin')
        
        if role_type not in ['community_admin', 'community_super_admin']:
            return jsonify({
                'success': False,
                'message': 'Invalid role type'
            }), 400
        
        success, message = CommunityService.remove_community_admin(
            community_id=community_id,
            user_id=user_id,
            role_type=role_type,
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
        current_app.logger.error(f"Error removing community admin: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while removing the admin role'
        }), 500


@bp.route('/communities/<int:community_id>/admins', methods=['GET'])
@login_required
def get_community_admins(community_id):
    """Get all administrators for a community"""
    try:
        # Check permissions
        if not PermissionChecker.can_manage_community(community_id):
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
        
        admins = community.get_community_admins()
        
        admins_data = [{
            'id': admin.id,
            'user_id': admin.user_id,
            'user_name': admin.user.name,
            'user_email': admin.user.email,
            'user_profile_picture': admin.user.profile_picture,
            'role_type': admin.role_type,
            'assigned_at': admin.assigned_at.isoformat(),
            'can_remove': admin.user_id != current_user.id  # Users cannot remove themselves
        } for admin in admins]
        
        return jsonify({
            'success': True,
            'community': {
                'id': community.id,
                'name': community.name
            },
            'admins': admins_data,
            'can_assign_admin': PermissionChecker.can_assign_admin_roles('community_admin', community_id),
            'can_assign_super_admin': PermissionChecker.can_assign_admin_roles('community_super_admin', community_id)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching community admins: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while fetching administrators'
        }), 500


@bp.route('/users/search', methods=['GET'])
@login_required
def search_users():
    """Search users for admin assignment"""
    try:
        query = request.args.get('q', '').strip()
        community_id = request.args.get('community_id', type=int)
        limit = min(request.args.get('limit', 10, type=int), 50)  # Max 50 results
        
        if not query or len(query) < 2:
            return jsonify({
                'success': False,
                'message': 'Search query must be at least 2 characters'
            }), 400
        
        # Check if user can assign admins to this community
        if community_id and not PermissionChecker.can_assign_admin_roles('community_admin', community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        # Get current admin user IDs for this community to exclude them
        excluded_user_ids = []
        if community_id:
            community = CommunityService.get_community(community_id)
            if community:
                admins = community.get_community_admins()
                excluded_user_ids = [admin.user_id for admin in admins]
        
        # Search users by name or email
        users_query = User.query.filter(
            User.is_active == True,
            db.or_(
                User.name.ilike(f'%{query}%'),
                User.email.ilike(f'%{query}%')
            )
        )
        
        if excluded_user_ids:
            users_query = users_query.filter(~User.id.in_(excluded_user_ids))
        
        users = users_query.order_by(User.name).limit(limit).all()
        
        users_data = [{
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'profile_picture': user.profile_picture,
            'current_role': user.get_role_display_name()
        } for user in users]
        
        return jsonify({
            'success': True,
            'users': users_data,
            'query': query,
            'total_results': len(users_data)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error searching users: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while searching users'
        }), 500