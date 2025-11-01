"""
Reading task management web interface routes
"""
from flask import render_template, request, flash, redirect, url_for, current_app, jsonify
from flask_login import current_user
from datetime import datetime, date
from app.main import bp
from app.auth.decorators import login_required
from app.auth.permissions import PermissionChecker
from app.services.reading_task_service import ReadingTaskService
from app.services.group_service import GroupService
from app.models.group import ActiveParticipant
from app.models.user import User
from app.utils.constants import CYCLE_TYPES


@bp.route('/groups/<int:group_id>/reading-tasks')
@login_required
def group_reading_tasks(group_id):
    """Group reading tasks listing page"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=group_id))
        
        reading_tasks = ReadingTaskService.get_group_reading_tasks(group_id)
        can_create_tasks = PermissionChecker.can_create_reading_task(group_id, group.community_id)
        
        # Add statistics for each task
        tasks_data = []
        for task in reading_tasks:
            stats = ReadingTaskService.get_task_statistics(task.id)
            tasks_data.append({
                'task': task,
                'stats': stats,
                'can_manage': True  # User already has group management permissions
            })
        
        return render_template('reading_tasks/list.html',
                             title=f'Reading Tasks: {group.name}',
                             group=group,
                             tasks=tasks_data,
                             can_create_tasks=can_create_tasks)
        
    except Exception as e:
        current_app.logger.error(f"Error loading group reading tasks: {e}")
        flash('An error occurred while loading reading tasks.', 'error')
        return redirect(url_for('main.group_detail', group_id=group_id))


@bp.route('/groups/<int:group_id>/reading-tasks/create', methods=['GET', 'POST'])
@login_required
def create_reading_task(group_id):
    """Create reading task page"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            flash('Group not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_create_reading_task(group_id, group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_reading_tasks', group_id=group_id))
        
        # Get active participants for pre-population
        active_participants = ActiveParticipant.query.filter_by(
            group_id=group_id,
            is_active=True
        ).all()
        
        # Get all group members for participant selection
        group_members = [membership.user for membership in group.get_active_memberships()]
        
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            cycle_type = request.form.get('cycle_type', '').strip()
            is_recurring = request.form.get('is_recurring') == 'on'
            start_date_str = request.form.get('start_date', '').strip()
            end_date_str = request.form.get('end_date', '').strip()
            deadline_days = request.form.get('deadline_days', 7, type=int)
            use_active_participants = request.form.get('use_active_participants') == 'on'
            
            # Validation
            if not name:
                flash('Task name is required.', 'error')
                return render_template('reading_tasks/create.html',
                                     title=f'Create Reading Task: {group.name}',
                                     group=group,
                                     active_participants=active_participants,
                                     group_members=group_members,
                                     cycle_types=CYCLE_TYPES)
            
            if len(name) > 100:
                flash('Task name must be 100 characters or less.', 'error')
                return render_template('reading_tasks/create.html',
                                     title=f'Create Reading Task: {group.name}',
                                     group=group,
                                     active_participants=active_participants,
                                     group_members=group_members,
                                     cycle_types=CYCLE_TYPES)
            
            if cycle_type not in CYCLE_TYPES.values():
                flash('Invalid cycle type selected.', 'error')
                return render_template('reading_tasks/create.html',
                                     title=f'Create Reading Task: {group.name}',
                                     group=group,
                                     active_participants=active_participants,
                                     group_members=group_members,
                                     cycle_types=CYCLE_TYPES)
            
            # Parse dates
            start_date = None
            if start_date_str:
                try:
                    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                except ValueError:
                    flash('Invalid start date format.', 'error')
                    return render_template('reading_tasks/create.html',
                                         title=f'Create Reading Task: {group.name}',
                                         group=group,
                                         active_participants=active_participants,
                                         group_members=group_members,
                                         cycle_types=CYCLE_TYPES)
            
            end_date = None
            if end_date_str:
                try:
                    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                except ValueError:
                    flash('Invalid end date format.', 'error')
                    return render_template('reading_tasks/create.html',
                                         title=f'Create Reading Task: {group.name}',
                                         group=group,
                                         active_participants=active_participants,
                                         group_members=group_members,
                                         cycle_types=CYCLE_TYPES)
            
            # Get participant user IDs
            participant_user_ids = None
            if not use_active_participants:
                participant_user_ids = request.form.getlist('participant_user_ids')
                participant_user_ids = [int(uid) for uid in participant_user_ids if uid.isdigit()]
                
                if len(participant_user_ids) != 51:
                    flash('Exactly 51 participants must be selected.', 'error')
                    return render_template('reading_tasks/create.html',
                                         title=f'Create Reading Task: {group.name}',
                                         group=group,
                                         active_participants=active_participants,
                                         group_members=group_members,
                                         cycle_types=CYCLE_TYPES)
            
            # Create the reading task
            reading_task, success, message = ReadingTaskService.create_reading_task(
                group_id=group_id,
                name=name,
                cycle_type=cycle_type,
                is_recurring=is_recurring,
                start_date=start_date,
                end_date=end_date,
                deadline_days=deadline_days,
                participant_user_ids=participant_user_ids,
                created_by_user_id=current_user.id
            )
            
            if success:
                flash(message, 'success')
                return redirect(url_for('main.reading_task_detail', task_id=reading_task.id))
            else:
                flash(message, 'error')
        
        return render_template('reading_tasks/create.html',
                             title=f'Create Reading Task: {group.name}',
                             group=group,
                             active_participants=active_participants,
                             group_members=group_members,
                             cycle_types=CYCLE_TYPES)
        
    except Exception as e:
        current_app.logger.error(f"Error creating reading task: {e}")
        flash('An error occurred while creating the reading task.', 'error')
        return redirect(url_for('main.group_reading_tasks', group_id=group_id))


@bp.route('/reading-tasks/<int:task_id>')
@login_required
def reading_task_detail(task_id):
    """Reading task detail page"""
    try:
        reading_task = ReadingTaskService.get_reading_task(task_id)
        if not reading_task:
            flash('Reading task not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_group(reading_task.group_id, reading_task.group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=reading_task.group_id))
        
        stats = ReadingTaskService.get_task_statistics(task_id)
        can_manage = True  # User already has group management permissions
        can_reassign = PermissionChecker.can_reassign_chapters(reading_task.group_id, reading_task.group.community_id)
        
        return render_template('reading_tasks/detail.html',
                             title=f'Reading Task: {reading_task.name}',
                             reading_task=reading_task,
                             stats=stats,
                             can_manage=can_manage,
                             can_reassign=can_reassign)
        
    except Exception as e:
        current_app.logger.error(f"Error loading reading task detail: {e}")
        flash('An error occurred while loading reading task details.', 'error')
        return redirect(url_for('main.communities'))


@bp.route('/reading-tasks/<int:task_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_reading_task(task_id):
    """Edit reading task page"""
    try:
        reading_task = ReadingTaskService.get_reading_task(task_id)
        if not reading_task:
            flash('Reading task not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_group(reading_task.group_id, reading_task.group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.reading_task_detail', task_id=task_id))
        
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            deadline_days = request.form.get('deadline_days', type=int)
            end_date_str = request.form.get('end_date', '').strip()
            
            if not name:
                flash('Task name is required.', 'error')
                return render_template('reading_tasks/edit.html',
                                     title=f'Edit Reading Task: {reading_task.name}',
                                     reading_task=reading_task)
            
            if len(name) > 100:
                flash('Task name must be 100 characters or less.', 'error')
                return render_template('reading_tasks/edit.html',
                                     title=f'Edit Reading Task: {reading_task.name}',
                                     reading_task=reading_task)
            
            # Parse end date
            end_date = None
            if end_date_str:
                try:
                    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                except ValueError:
                    flash('Invalid end date format.', 'error')
                    return render_template('reading_tasks/edit.html',
                                         title=f'Edit Reading Task: {reading_task.name}',
                                         reading_task=reading_task)
            
            updated_task, success, message = ReadingTaskService.update_reading_task(
                task_id=task_id,
                name=name,
                deadline_days=deadline_days,
                end_date=end_date,
                updated_by_user_id=current_user.id
            )
            
            if success:
                flash(message, 'success')
                return redirect(url_for('main.reading_task_detail', task_id=task_id))
            else:
                flash(message, 'error')
        
        return render_template('reading_tasks/edit.html',
                             title=f'Edit Reading Task: {reading_task.name}',
                             reading_task=reading_task)
        
    except Exception as e:
        current_app.logger.error(f"Error editing reading task: {e}")
        flash('An error occurred while editing the reading task.', 'error')
        return redirect(url_for('main.reading_task_detail', task_id=task_id))


@bp.route('/reading-tasks/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_reading_task(task_id):
    """Delete reading task"""
    try:
        reading_task = ReadingTaskService.get_reading_task(task_id)
        if not reading_task:
            flash('Reading task not found.', 'error')
            return redirect(url_for('main.communities'))
        
        group_id = reading_task.group_id
        
        # Check permissions (only group admins and higher can delete tasks)
        if not PermissionChecker.can_manage_group(group_id, reading_task.group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.reading_task_detail', task_id=task_id))
        
        success, message = ReadingTaskService.delete_reading_task(
            task_id=task_id,
            deleted_by_user_id=current_user.id
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
            return redirect(url_for('main.reading_task_detail', task_id=task_id))
        
    except Exception as e:
        current_app.logger.error(f"Error deleting reading task: {e}")
        flash('An error occurred while deleting the reading task.', 'error')
    
    return redirect(url_for('main.group_reading_tasks', group_id=group_id))


@bp.route('/reading-tasks/<int:task_id>/cycles/<int:cycle_id>')
@login_required
def reading_cycle_detail(task_id, cycle_id):
    """Reading cycle detail page with chapter assignments"""
    try:
        reading_task = ReadingTaskService.get_reading_task(task_id)
        if not reading_task:
            flash('Reading task not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Check permissions
        if not PermissionChecker.can_manage_group(reading_task.group_id, reading_task.group.community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.group_detail', group_id=reading_task.group_id))
        
        # Get the specific cycle
        from app.models.reading_task import ReadingCycle
        cycle = ReadingCycle.query.filter_by(
            id=cycle_id,
            reading_task_id=task_id,
            is_active=True
        ).first()
        
        if not cycle:
            flash('Reading cycle not found.', 'error')
            return redirect(url_for('main.reading_task_detail', task_id=task_id))
        
        # Get all assignments for this cycle
        assignments = cycle.chapter_assignments.order_by('chapter_number').all()
        
        # Get group members for reassignment
        group_members = [membership.user for membership in reading_task.group.get_active_memberships()]
        
        can_reassign = PermissionChecker.can_reassign_chapters(reading_task.group_id, reading_task.group.community_id)
        
        return render_template('reading_tasks/cycle_detail.html',
                             title=f'Cycle {cycle.cycle_number}: {reading_task.name}',
                             reading_task=reading_task,
                             cycle=cycle,
                             assignments=assignments,
                             group_members=group_members,
                             can_reassign=can_reassign)
        
    except Exception as e:
        current_app.logger.error(f"Error loading reading cycle detail: {e}")
        flash('An error occurred while loading cycle details.', 'error')
        return redirect(url_for('main.reading_task_detail', task_id=task_id))


@bp.route('/api/groups/<int:group_id>/active-participants')
@login_required
def api_get_active_participants(group_id):
    """API endpoint to get active participants for a group"""
    try:
        group = GroupService.get_group(group_id)
        if not group:
            return jsonify({'error': 'Group not found'}), 404
        
        # Check permissions
        if not PermissionChecker.can_manage_group(group_id, group.community_id):
            return jsonify({'error': 'Access denied'}), 403
        
        active_participants = ActiveParticipant.query.filter_by(
            group_id=group_id,
            is_active=True
        ).all()
        
        participants_data = []
        for participant in active_participants:
            participants_data.append({
                'user_id': participant.user_id,
                'name': participant.user.name,
                'email': participant.user.email
            })
        
        return jsonify({
            'participants': participants_data,
            'count': len(participants_data)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting active participants: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/admin/recurring-tasks')
@login_required
def admin_recurring_tasks():
    """Admin page for managing recurring tasks"""
    try:
        # Check if user is system super admin
        if not current_user.is_system_super_admin():
            flash('Access denied. System super admin required.', 'error')
            return redirect(url_for('main.index'))
        
        summary = ReadingTaskService.get_recurring_tasks_summary()
        
        # Get all recurring tasks
        recurring_tasks = ReadingTask.query.filter_by(
            is_recurring=True
        ).order_by(ReadingTask.created_at.desc()).all()
        
        tasks_data = []
        for task in recurring_tasks:
            stats = ReadingTaskService.get_task_statistics(task.id)
            tasks_data.append({
                'task': task,
                'stats': stats,
                'needs_cycle': task.should_create_next_cycle() if task.is_active else False,
                'days_until_end': (task.end_date - date.today()).days if task.end_date else None
            })
        
        return render_template('admin/recurring_tasks.html',
                             title='Recurring Tasks Management',
                             summary=summary,
                             tasks=tasks_data)
        
    except Exception as e:
        current_app.logger.error(f"Error loading recurring tasks admin page: {e}")
        flash('An error occurred while loading the page.', 'error')
        return redirect(url_for('main.index'))


@bp.route('/admin/process-recurring-tasks', methods=['POST'])
@login_required
def admin_process_recurring_tasks():
    """Process recurring tasks via web interface"""
    try:
        # Check if user is system super admin
        if not current_user.is_system_super_admin():
            flash('Access denied. System super admin required.', 'error')
            return redirect(url_for('main.index'))
        
        result = ReadingTaskService.process_recurring_tasks()
        
        if result['success']:
            flash(
                f"Processing complete: {result['created_cycles']} cycles created, "
                f"{result['terminated_tasks']} tasks terminated, "
                f"{result['updated_statuses']} statuses updated.",
                'success'
            )
            
            if result['errors']:
                flash(f"Errors encountered: {len(result['errors'])} tasks had issues.", 'warning')
        else:
            flash(f"Processing failed: {result.get('error', 'Unknown error')}", 'error')
        
    except Exception as e:
        current_app.logger.error(f"Error processing recurring tasks: {e}")
        flash('An error occurred while processing recurring tasks.', 'error')
    
    return redirect(url_for('main.admin_recurring_tasks'))