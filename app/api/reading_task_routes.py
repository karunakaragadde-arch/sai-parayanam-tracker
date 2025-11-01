"""
Reading task management API routes
"""
from flask import request, jsonify, current_app
from flask_login import current_user
from datetime import datetime
from app.api import bp
from app.auth.decorators import login_required
from app.auth.permissions import PermissionChecker
from app.services.reading_task_service import ReadingTaskService
from app.services.group_service import GroupService
from app.models.reading_task import ReadingCycle, ChapterAssignment
from app.utils.constants import CYCLE_TYPES


@bp.route('/groups/<int:group_id>/reading-tasks', methods=['GET'])
@login_required
def get_group_reading_tasks(group_id):
    """Get all reading tasks for a group"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({'error': 'Group not found'}), 404
        
        # Check permissions
        if not PermissionChecker.can_view_group(group_id, group.community_id):
            return jsonify({'error': 'Access denied'}), 403
        
        reading_tasks = ReadingTaskService.get_group_reading_tasks(group_id)
        
        tasks_data = []
        for task in reading_tasks:
            stats = ReadingTaskService.get_task_statistics(task.id)
            tasks_data.append({
                'id': task.id,
                'name': task.name,
                'cycle_type': task.cycle_type,
                'is_recurring': task.is_recurring,
                'start_date': task.start_date.isoformat(),
                'end_date': task.end_date.isoformat() if task.end_date else None,
                'deadline_days': task.deadline_days,
                'created_at': task.created_at.isoformat(),
                'statistics': {
                    'total_cycles': stats['total_cycles'],
                    'completed_cycles': stats['completed_cycles'],
                    'active_cycles': stats['active_cycles'],
                    'overdue_cycles': stats['overdue_cycles'],
                    'overall_completion': stats['overall_completion']
                }
            })
        
        return jsonify({
            'reading_tasks': tasks_data,
            'group': {
                'id': group.id,
                'name': group.name,
                'community_id': group.community_id
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting group reading tasks: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/groups/<int:group_id>/reading-tasks', methods=['POST'])
@login_required
def create_reading_task_api(group_id):
    """Create a new reading task"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({'error': 'Group not found'}), 404
        
        # Check permissions
        if not PermissionChecker.can_create_reading_task(group_id, group.community_id):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate required fields
        required_fields = ['name', 'cycle_type']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'error': f'Field {field} is required'}), 400
        
        # Parse dates
        start_date = None
        if 'start_date' in data and data['start_date']:
            try:
                start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid start_date format. Use YYYY-MM-DD'}), 400
        
        end_date = None
        if 'end_date' in data and data['end_date']:
            try:
                end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid end_date format. Use YYYY-MM-DD'}), 400
        
        # Create the reading task
        reading_task, success, message = ReadingTaskService.create_reading_task(
            group_id=group_id,
            name=data['name'],
            cycle_type=data['cycle_type'],
            is_recurring=data.get('is_recurring', False),
            start_date=start_date,
            end_date=end_date,
            deadline_days=data.get('deadline_days', 7),
            participant_user_ids=data.get('participant_user_ids'),
            created_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'message': message,
                'reading_task': {
                    'id': reading_task.id,
                    'name': reading_task.name,
                    'cycle_type': reading_task.cycle_type,
                    'is_recurring': reading_task.is_recurring,
                    'start_date': reading_task.start_date.isoformat(),
                    'end_date': reading_task.end_date.isoformat() if reading_task.end_date else None,
                    'deadline_days': reading_task.deadline_days,
                    'created_at': reading_task.created_at.isoformat()
                }
            }), 201
        else:
            return jsonify({'error': message}), 400
        
    except Exception as e:
        current_app.logger.error(f"Error creating reading task: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/reading-tasks/<int:task_id>', methods=['GET'])
@login_required
def get_reading_task(task_id):
    """Get reading task details"""
    try:
        reading_task = ReadingTaskService.get_reading_task(task_id)
        if not reading_task:
            return jsonify({'error': 'Reading task not found'}), 404
        
        # Check permissions
        if not PermissionChecker.can_view_group(reading_task.group_id, reading_task.group.community_id):
            return jsonify({'error': 'Access denied'}), 403
        
        stats = ReadingTaskService.get_task_statistics(task_id)
        
        # Get cycles data
        cycles_data = []
        for cycle in stats['cycles']:
            assignments = cycle.chapter_assignments.all()
            assignments_data = []
            
            for assignment in assignments:
                assignments_data.append({
                    'id': assignment.id,
                    'user_id': assignment.user_id,
                    'user_name': assignment.user.name,
                    'chapter_number': assignment.chapter_number,
                    'chapter_name': assignment.chapter_name,
                    'is_completed': assignment.is_completed,
                    'completed_at': assignment.completed_at.isoformat() if assignment.completed_at else None,
                    'assigned_at': assignment.assigned_at.isoformat()
                })
            
            cycles_data.append({
                'id': cycle.id,
                'cycle_number': cycle.cycle_number,
                'start_date': cycle.start_date.isoformat(),
                'end_date': cycle.end_date.isoformat(),
                'status': cycle.status,
                'completion_percentage': cycle.get_completion_percentage(),
                'assignments': assignments_data
            })
        
        return jsonify({
            'reading_task': {
                'id': reading_task.id,
                'name': reading_task.name,
                'cycle_type': reading_task.cycle_type,
                'is_recurring': reading_task.is_recurring,
                'start_date': reading_task.start_date.isoformat(),
                'end_date': reading_task.end_date.isoformat() if reading_task.end_date else None,
                'deadline_days': reading_task.deadline_days,
                'created_at': reading_task.created_at.isoformat(),
                'group': {
                    'id': reading_task.group.id,
                    'name': reading_task.group.name,
                    'community_id': reading_task.group.community_id
                }
            },
            'statistics': {
                'total_cycles': stats['total_cycles'],
                'completed_cycles': stats['completed_cycles'],
                'active_cycles': stats['active_cycles'],
                'overdue_cycles': stats['overdue_cycles'],
                'overall_completion': stats['overall_completion']
            },
            'cycles': cycles_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting reading task: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/reading-tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_reading_task(task_id):
    """Update reading task"""
    try:
        reading_task = ReadingTaskService.get_reading_task(task_id)
        if not reading_task:
            return jsonify({'error': 'Reading task not found'}), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_group(reading_task.group_id, reading_task.group.community_id):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Parse end date if provided
        end_date = None
        if 'end_date' in data and data['end_date']:
            try:
                end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid end_date format. Use YYYY-MM-DD'}), 400
        
        updated_task, success, message = ReadingTaskService.update_reading_task(
            task_id=task_id,
            name=data.get('name'),
            deadline_days=data.get('deadline_days'),
            end_date=end_date,
            updated_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'message': message,
                'reading_task': {
                    'id': updated_task.id,
                    'name': updated_task.name,
                    'cycle_type': updated_task.cycle_type,
                    'is_recurring': updated_task.is_recurring,
                    'start_date': updated_task.start_date.isoformat(),
                    'end_date': updated_task.end_date.isoformat() if updated_task.end_date else None,
                    'deadline_days': updated_task.deadline_days,
                    'created_at': updated_task.created_at.isoformat()
                }
            })
        else:
            return jsonify({'error': message}), 400
        
    except Exception as e:
        current_app.logger.error(f"Error updating reading task: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/reading-tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_reading_task(task_id):
    """Delete reading task"""
    try:
        reading_task = ReadingTaskService.get_reading_task(task_id)
        if not reading_task:
            return jsonify({'error': 'Reading task not found'}), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_group(reading_task.group_id, reading_task.group.community_id):
            return jsonify({'error': 'Access denied'}), 403
        
        success, message = ReadingTaskService.delete_reading_task(
            task_id=task_id,
            deleted_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({'message': message})
        else:
            return jsonify({'error': message}), 400
        
    except Exception as e:
        current_app.logger.error(f"Error deleting reading task: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/reading-cycles/<int:cycle_id>/assignments/<int:assignment_id>/reassign', methods=['POST'])
@login_required
def reassign_chapter(cycle_id, assignment_id):
    """Reassign a chapter to another user"""
    try:
        # Get the assignment
        assignment = ChapterAssignment.query.filter_by(id=assignment_id).first()
        if not assignment or assignment.reading_cycle_id != cycle_id:
            return jsonify({'error': 'Chapter assignment not found'}), 404
        
        reading_task = assignment.reading_cycle.reading_task
        
        # Check permissions
        if not PermissionChecker.can_reassign_chapters(reading_task.group_id, reading_task.group.community_id):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.get_json()
        if not data or 'to_user_id' not in data:
            return jsonify({'error': 'to_user_id is required'}), 400
        
        to_user_id = data['to_user_id']
        
        updated_assignment, success, message = ReadingTaskService.reassign_chapter(
            cycle_id=cycle_id,
            from_user_id=assignment.user_id,
            to_user_id=to_user_id,
            chapter_number=assignment.chapter_number,
            reassigned_by_user_id=current_user.id
        )
        
        if success:
            return jsonify({
                'message': message,
                'assignment': {
                    'id': updated_assignment.id,
                    'user_id': updated_assignment.user_id,
                    'user_name': updated_assignment.user.name,
                    'chapter_number': updated_assignment.chapter_number,
                    'chapter_name': updated_assignment.chapter_name,
                    'assigned_at': updated_assignment.assigned_at.isoformat()
                }
            })
        else:
            return jsonify({'error': message}), 400
        
    except Exception as e:
        current_app.logger.error(f"Error reassigning chapter: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/assignments/<int:assignment_id>/complete', methods=['POST'])
@login_required
def complete_chapter_assignment(assignment_id):
    """Mark a chapter assignment as completed"""
    try:
        assignment = ChapterAssignment.query.filter_by(id=assignment_id).first()
        if not assignment:
            return jsonify({'error': 'Chapter assignment not found'}), 404
        
        # Check if user can complete this assignment (must be assigned to them or be an admin)
        can_complete = (assignment.user_id == current_user.id or 
                       PermissionChecker.can_manage_group(
                           assignment.reading_cycle.reading_task.group_id,
                           assignment.reading_cycle.reading_task.group.community_id
                       ))
        
        if not can_complete:
            return jsonify({'error': 'Access denied'}), 403
        
        if assignment.is_completed:
            return jsonify({'error': 'Chapter is already completed'}), 400
        
        assignment.mark_completed()
        from app import db
        db.session.commit()
        
        return jsonify({
            'message': 'Chapter marked as completed',
            'assignment': {
                'id': assignment.id,
                'is_completed': assignment.is_completed,
                'completed_at': assignment.completed_at.isoformat()
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error completing chapter assignment: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/assignments/<int:assignment_id>/incomplete', methods=['POST'])
@login_required
def mark_chapter_incomplete(assignment_id):
    """Mark a chapter assignment as incomplete"""
    try:
        assignment = ChapterAssignment.query.filter_by(id=assignment_id).first()
        if not assignment:
            return jsonify({'error': 'Chapter assignment not found'}), 404
        
        # Only admins can mark chapters as incomplete
        if not PermissionChecker.can_manage_group(
            assignment.reading_cycle.reading_task.group_id,
            assignment.reading_cycle.reading_task.group.community_id
        ):
            return jsonify({'error': 'Access denied'}), 403
        
        if not assignment.is_completed:
            return jsonify({'error': 'Chapter is already incomplete'}), 400
        
        assignment.mark_incomplete()
        from app import db
        db.session.commit()
        
        return jsonify({
            'message': 'Chapter marked as incomplete',
            'assignment': {
                'id': assignment.id,
                'is_completed': assignment.is_completed,
                'completed_at': None
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error marking chapter incomplete: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/users/<int:user_id>/assignments', methods=['GET'])
@login_required
def get_user_assignments(user_id):
    """Get chapter assignments for a user"""
    try:
        # Check if user can view assignments (self or admin)
        if user_id != current_user.id and not current_user.is_system_super_admin():
            # Check if current user is admin of any groups the target user belongs to
            from app.models.user import User
            target_user = User.query.get(user_id)
            if not target_user:
                return jsonify({'error': 'User not found'}), 404
            
            user_group_ids = [m.group_id for m in target_user.get_active_group_memberships()]
            admin_group_ids = current_user.get_admin_groups()
            
            if not any(gid in admin_group_ids for gid in user_group_ids):
                return jsonify({'error': 'Access denied'}), 403
        
        group_id = request.args.get('group_id', type=int)
        active_only = request.args.get('active_only', 'true').lower() == 'true'
        
        assignments = ReadingTaskService.get_user_assignments(
            user_id=user_id,
            group_id=group_id,
            active_only=active_only
        )
        
        assignments_data = []
        for assignment in assignments:
            assignments_data.append({
                'id': assignment.id,
                'chapter_number': assignment.chapter_number,
                'chapter_name': assignment.chapter_name,
                'is_completed': assignment.is_completed,
                'completed_at': assignment.completed_at.isoformat() if assignment.completed_at else None,
                'assigned_at': assignment.assigned_at.isoformat(),
                'is_overdue': assignment.is_overdue(),
                'days_until_deadline': assignment.days_until_deadline(),
                'reading_cycle': {
                    'id': assignment.reading_cycle.id,
                    'cycle_number': assignment.reading_cycle.cycle_number,
                    'start_date': assignment.reading_cycle.start_date.isoformat(),
                    'end_date': assignment.reading_cycle.end_date.isoformat(),
                    'status': assignment.reading_cycle.status
                },
                'reading_task': {
                    'id': assignment.reading_cycle.reading_task.id,
                    'name': assignment.reading_cycle.reading_task.name,
                    'group_name': assignment.reading_cycle.reading_task.group.name
                }
            })
        
        return jsonify({
            'assignments': assignments_data,
            'user_id': user_id,
            'total_count': len(assignments_data)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting user assignments: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/reading-cycles/<int:cycle_id>/reassignment-history', methods=['GET'])
@login_required
def get_cycle_reassignment_history(cycle_id):
    """Get reassignment history for a reading cycle"""
    try:
        from app.models.reading_task import ReadingCycle
        cycle = ReadingCycle.query.filter_by(id=cycle_id, is_active=True).first()
        if not cycle:
            return jsonify({'error': 'Reading cycle not found'}), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_group(
            cycle.reading_task.group_id, 
            cycle.reading_task.group.community_id
        ):
            return jsonify({'error': 'Access denied'}), 403
        
        history = ReadingTaskService.get_cycle_reassignment_history(cycle_id)
        
        history_data = []
        for record in history:
            history_data.append({
                'id': record.id,
                'assignment_id': record.assignment_id,
                'chapter_number': record.assignment.chapter_number,
                'chapter_name': record.assignment.chapter_name,
                'from_user': {
                    'id': record.from_user.id,
                    'name': record.from_user.name,
                    'email': record.from_user.email
                },
                'to_user': {
                    'id': record.to_user.id,
                    'name': record.to_user.name,
                    'email': record.to_user.email
                },
                'reassigned_by': {
                    'id': record.reassigned_by.id,
                    'name': record.reassigned_by.name,
                    'email': record.reassigned_by.email
                },
                'reassigned_at': record.reassigned_at.isoformat(),
                'reason': record.reason
            })
        
        return jsonify({
            'reassignment_history': history_data,
            'cycle_id': cycle_id,
            'total_count': len(history_data)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting reassignment history: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/assignments/<int:assignment_id>/history', methods=['GET'])
@login_required
def get_assignment_history(assignment_id):
    """Get reassignment history for a specific assignment"""
    try:
        assignment = ChapterAssignment.query.filter_by(id=assignment_id).first()
        if not assignment:
            return jsonify({'error': 'Chapter assignment not found'}), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_group(
            assignment.reading_cycle.reading_task.group_id,
            assignment.reading_cycle.reading_task.group.community_id
        ):
            return jsonify({'error': 'Access denied'}), 403
        
        history = ReadingTaskService.get_assignment_history(assignment_id)
        
        history_data = []
        for record in history:
            history_data.append({
                'id': record.id,
                'from_user': {
                    'id': record.from_user.id,
                    'name': record.from_user.name,
                    'email': record.from_user.email
                },
                'to_user': {
                    'id': record.to_user.id,
                    'name': record.to_user.name,
                    'email': record.to_user.email
                },
                'reassigned_by': {
                    'id': record.reassigned_by.id,
                    'name': record.reassigned_by.name,
                    'email': record.reassigned_by.email
                },
                'reassigned_at': record.reassigned_at.isoformat(),
                'reason': record.reason
            })
        
        return jsonify({
            'assignment_history': history_data,
            'assignment': {
                'id': assignment.id,
                'chapter_number': assignment.chapter_number,
                'chapter_name': assignment.chapter_name,
                'current_user': {
                    'id': assignment.user.id,
                    'name': assignment.user.name,
                    'email': assignment.user.email
                }
            },
            'total_count': len(history_data)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting assignment history: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/admin/process-recurring-tasks', methods=['POST'])
@login_required
def process_recurring_tasks():
    """Process recurring reading tasks (admin only)"""
    try:
        # Check if user is system super admin
        if not current_user.is_system_super_admin():
            return jsonify({'error': 'Access denied. System super admin required.'}), 403
        
        result = ReadingTaskService.process_recurring_tasks()
        
        if result['success']:
            return jsonify({
                'message': 'Recurring tasks processed successfully',
                'results': result
            })
        else:
            return jsonify({
                'error': 'Error processing recurring tasks',
                'details': result
            }), 500
        
    except Exception as e:
        current_app.logger.error(f"Error processing recurring tasks: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/admin/recurring-tasks-summary', methods=['GET'])
@login_required
def get_recurring_tasks_summary():
    """Get summary of recurring reading tasks (admin only)"""
    try:
        # Check if user is system super admin
        if not current_user.is_system_super_admin():
            return jsonify({'error': 'Access denied. System super admin required.'}), 403
        
        summary = ReadingTaskService.get_recurring_tasks_summary()
        
        return jsonify({
            'summary': summary
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting recurring tasks summary: {e}")
        return jsonify({'error': 'Internal server error'}), 500