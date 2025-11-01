"""
Community reporting dashboard web interface routes
"""
from flask import render_template, request, flash, redirect, url_for, current_app, jsonify
from flask_login import current_user
from app.main import bp
from app.auth.decorators import login_required, system_super_admin_required
from app.auth.permissions import PermissionChecker
from app.services.reporting_service import ReportingService
from app.services.community_service import CommunityService


@bp.route('/communities/<int:community_id>/reports')
@login_required
def community_reports(community_id):
    """Community reporting dashboard"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.communities'))
        
        community = CommunityService.get_community(community_id)
        if not community:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Get date range from query parameters
        date_range_days = request.args.get('days', 30, type=int)
        if date_range_days < 1 or date_range_days > 365:
            date_range_days = 30
        
        # Generate reports
        overview_report = ReportingService.get_community_overview_report(
            community_id, date_range_days
        )
        progress_report = ReportingService.get_community_progress_report(
            community_id, date_range_days
        )
        member_analytics = ReportingService.get_community_member_analytics(community_id)
        
        return render_template('communities/reports.html',
                             title=f'Reports: {community.name}',
                             community=community,
                             overview_report=overview_report,
                             progress_report=progress_report,
                             member_analytics=member_analytics,
                             date_range_days=date_range_days)
        
    except Exception as e:
        current_app.logger.error(f"Error loading community reports: {e}")
        flash('An error occurred while loading the reports.', 'error')
        return redirect(url_for('main.community_detail', community_id=community_id))


@bp.route('/communities/<int:community_id>/reports/overview')
@login_required
def community_overview_report(community_id):
    """Detailed community overview report page"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.communities'))
        
        community = CommunityService.get_community(community_id)
        if not community:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Get date range from query parameters
        date_range_days = request.args.get('days', 30, type=int)
        if date_range_days < 1 or date_range_days > 365:
            date_range_days = 30
        
        report_data = ReportingService.get_community_overview_report(
            community_id, date_range_days
        )
        
        return render_template('communities/reports/overview.html',
                             title=f'Overview Report: {community.name}',
                             community=community,
                             report=report_data,
                             date_range_days=date_range_days)
        
    except Exception as e:
        current_app.logger.error(f"Error loading community overview report: {e}")
        flash('An error occurred while loading the overview report.', 'error')
        return redirect(url_for('main.community_reports', community_id=community_id))


@bp.route('/communities/<int:community_id>/reports/progress')
@login_required
def community_progress_report(community_id):
    """Detailed community progress report page"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.communities'))
        
        community = CommunityService.get_community(community_id)
        if not community:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        # Get date range from query parameters
        date_range_days = request.args.get('days', 30, type=int)
        if date_range_days < 1 or date_range_days > 365:
            date_range_days = 30
        
        report_data = ReportingService.get_community_progress_report(
            community_id, date_range_days
        )
        
        return render_template('communities/reports/progress.html',
                             title=f'Progress Report: {community.name}',
                             community=community,
                             report=report_data,
                             date_range_days=date_range_days)
        
    except Exception as e:
        current_app.logger.error(f"Error loading community progress report: {e}")
        flash('An error occurred while loading the progress report.', 'error')
        return redirect(url_for('main.community_reports', community_id=community_id))


@bp.route('/communities/<int:community_id>/reports/members')
@login_required
def community_member_analytics(community_id):
    """Detailed community member analytics page"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            flash('Access denied.', 'error')
            return redirect(url_for('main.communities'))
        
        community = CommunityService.get_community(community_id)
        if not community:
            flash('Community not found.', 'error')
            return redirect(url_for('main.communities'))
        
        report_data = ReportingService.get_community_member_analytics(community_id)
        
        return render_template('communities/reports/members.html',
                             title=f'Member Analytics: {community.name}',
                             community=community,
                             report=report_data)
        
    except Exception as e:
        current_app.logger.error(f"Error loading community member analytics: {e}")
        flash('An error occurred while loading the member analytics.', 'error')
        return redirect(url_for('main.community_reports', community_id=community_id))


@bp.route('/reports/system')
@system_super_admin_required
def system_reports():
    """System-wide reports dashboard (system super admin only)"""
    try:
        report_data = ReportingService.get_system_wide_report()
        
        return render_template('reports/system.html',
                             title='System Reports',
                             report=report_data)
        
    except Exception as e:
        current_app.logger.error(f"Error loading system reports: {e}")
        flash('An error occurred while loading the system reports.', 'error')
        return redirect(url_for('main.index'))


@bp.route('/communities/<int:community_id>/reports/data')
@login_required
def community_reports_data(community_id):
    """AJAX endpoint for community report data"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        report_type = request.args.get('type', 'overview')
        date_range_days = request.args.get('days', 30, type=int)
        
        if report_type == 'overview':
            data = ReportingService.get_community_overview_report(
                community_id, date_range_days
            )
        elif report_type == 'progress':
            data = ReportingService.get_community_progress_report(
                community_id, date_range_days
            )
        elif report_type == 'members':
            data = ReportingService.get_community_member_analytics(community_id)
        else:
            return jsonify({
                'success': False,
                'message': 'Invalid report type'
            }), 400
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'Community not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching community report data: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while fetching report data'
        }), 500