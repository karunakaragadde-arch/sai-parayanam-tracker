"""
Dashboard routes for user dashboard functionality
"""
from flask import render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from app.main import bp
from app.services.dashboard_service import DashboardService
from app.auth.decorators import login_required


@bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard showing assigned chapters and group information"""
    try:
        dashboard_data = DashboardService.get_user_dashboard_data(current_user.id)
        assignment_stats = DashboardService.get_assignment_summary_stats(current_user.id)
        
        return render_template(
            'dashboard/index.html',
            title='Dashboard',
            dashboard_data=dashboard_data,
            assignment_stats=assignment_stats
        )
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'error')
        return redirect(url_for('main.index'))


@bp.route('/dashboard/assignments')
@login_required
def dashboard_assignments():
    """Detailed view of user's chapter assignments"""
    try:
        current_assignments = DashboardService.get_user_current_assignments(current_user.id)
        upcoming_assignments = DashboardService.get_user_upcoming_assignments(current_user.id, limit=10)
        completed_assignments = DashboardService.get_user_recent_completed_assignments(current_user.id, limit=20)
        assignment_stats = DashboardService.get_assignment_summary_stats(current_user.id)
        
        return render_template(
            'dashboard/assignments.html',
            title='My Assignments',
            current_assignments=current_assignments,
            upcoming_assignments=upcoming_assignments,
            completed_assignments=completed_assignments,
            assignment_stats=assignment_stats
        )
    except Exception as e:
        flash(f'Error loading assignments: {str(e)}', 'error')
        return redirect(url_for('main.dashboard'))


@bp.route('/dashboard/complete-chapter/<int:assignment_id>', methods=['POST'])
@login_required
def complete_chapter(assignment_id):
    """Mark a chapter assignment as completed"""
    try:
        assignment = DashboardService.mark_chapter_completed(assignment_id, current_user.id)
        
        if request.is_json:
            return jsonify({
                'success': True,
                'message': f'Chapter {assignment.chapter_number} marked as completed',
                'assignment_id': assignment.id,
                'completed_at': assignment.completed_at.isoformat() if assignment.completed_at else None
            })
        else:
            flash(f'Chapter {assignment.chapter_number}: {assignment.chapter_name} marked as completed!', 'success')
            return redirect(request.referrer or url_for('main.dashboard'))
            
    except ValueError as e:
        if request.is_json:
            return jsonify({'success': False, 'error': str(e)}), 400
        else:
            flash(str(e), 'error')
            return redirect(request.referrer or url_for('main.dashboard'))
    except Exception as e:
        if request.is_json:
            return jsonify({'success': False, 'error': 'An error occurred'}), 500
        else:
            flash('An error occurred while marking chapter as completed', 'error')
            return redirect(request.referrer or url_for('main.dashboard'))


@bp.route('/dashboard/incomplete-chapter/<int:assignment_id>', methods=['POST'])
@login_required
def incomplete_chapter(assignment_id):
    """Mark a chapter assignment as incomplete (undo completion)"""
    try:
        assignment = DashboardService.mark_chapter_incomplete(assignment_id, current_user.id)
        
        if request.is_json:
            return jsonify({
                'success': True,
                'message': f'Chapter {assignment.chapter_number} marked as incomplete',
                'assignment_id': assignment.id
            })
        else:
            flash(f'Chapter {assignment.chapter_number}: {assignment.chapter_name} marked as incomplete', 'info')
            return redirect(request.referrer or url_for('main.dashboard'))
            
    except ValueError as e:
        if request.is_json:
            return jsonify({'success': False, 'error': str(e)}), 400
        else:
            flash(str(e), 'error')
            return redirect(request.referrer or url_for('main.dashboard'))
    except Exception as e:
        if request.is_json:
            return jsonify({'success': False, 'error': 'An error occurred'}), 500
        else:
            flash('An error occurred while marking chapter as incomplete', 'error')
            return redirect(request.referrer or url_for('main.dashboard'))


@bp.route('/dashboard/groups')
@login_required
def dashboard_groups():
    """Detailed view of user's group memberships and activities"""
    try:
        group_overview = DashboardService.get_user_group_overview(current_user.id)
        
        return render_template(
            'dashboard/groups.html',
            title='My Groups',
            group_overview=group_overview,
            user=current_user
        )
    except Exception as e:
        flash(f'Error loading group information: {str(e)}', 'error')
        return redirect(url_for('main.dashboard'))