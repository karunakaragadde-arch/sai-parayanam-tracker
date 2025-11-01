"""
Reporting and analytics API routes
"""
from flask import request, jsonify, current_app
from flask_login import current_user
from app.api import bp
from app.auth.decorators import login_required, system_super_admin_required
from app.auth.permissions import PermissionChecker
from app.services.reporting_service import ReportingService


@bp.route('/communities/<int:community_id>/reports/overview', methods=['GET'])
@login_required
def get_community_overview_report(community_id):
    """Get community overview report"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        # Get date range parameter
        date_range_days = request.args.get('days', 30, type=int)
        if date_range_days < 1 or date_range_days > 365:
            date_range_days = 30
        
        report_data = ReportingService.get_community_overview_report(
            community_id=community_id,
            date_range_days=date_range_days
        )
        
        if not report_data:
            return jsonify({
                'success': False,
                'message': 'Community not found'
            }), 404
        
        return jsonify({
            'success': True,
            'report': report_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error generating community overview report: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while generating the report'
        }), 500


@bp.route('/communities/<int:community_id>/reports/progress', methods=['GET'])
@login_required
def get_community_progress_report(community_id):
    """Get community progress report"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        # Get date range parameter
        date_range_days = request.args.get('days', 30, type=int)
        if date_range_days < 1 or date_range_days > 365:
            date_range_days = 30
        
        report_data = ReportingService.get_community_progress_report(
            community_id=community_id,
            date_range_days=date_range_days
        )
        
        if not report_data:
            return jsonify({
                'success': False,
                'message': 'Community not found'
            }), 404
        
        return jsonify({
            'success': True,
            'report': report_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error generating community progress report: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while generating the report'
        }), 500


@bp.route('/communities/<int:community_id>/reports/members', methods=['GET'])
@login_required
def get_community_member_analytics(community_id):
    """Get community member analytics"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        report_data = ReportingService.get_community_member_analytics(community_id)
        
        if not report_data:
            return jsonify({
                'success': False,
                'message': 'Community not found'
            }), 404
        
        return jsonify({
            'success': True,
            'report': report_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error generating community member analytics: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while generating the analytics'
        }), 500


@bp.route('/reports/system', methods=['GET'])
@system_super_admin_required
def get_system_wide_report():
    """Get system-wide analytics report (system super admin only)"""
    try:
        report_data = ReportingService.get_system_wide_report()
        
        return jsonify({
            'success': True,
            'report': report_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error generating system-wide report: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while generating the system report'
        }), 500


@bp.route('/communities/<int:community_id>/reports/export', methods=['GET'])
@login_required
def export_community_report(community_id):
    """Export community report data"""
    try:
        # Check permissions
        if not PermissionChecker.can_view_community_reports(community_id):
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        # Get report type and date range
        report_type = request.args.get('type', 'overview')
        date_range_days = request.args.get('days', 30, type=int)
        
        if report_type not in ['overview', 'progress', 'members']:
            return jsonify({
                'success': False,
                'message': 'Invalid report type'
            }), 400
        
        # Generate appropriate report
        if report_type == 'overview':
            report_data = ReportingService.get_community_overview_report(
                community_id, date_range_days
            )
        elif report_type == 'progress':
            report_data = ReportingService.get_community_progress_report(
                community_id, date_range_days
            )
        else:  # members
            report_data = ReportingService.get_community_member_analytics(community_id)
        
        if not report_data:
            return jsonify({
                'success': False,
                'message': 'Community not found'
            }), 404
        
        # Add export metadata
        export_data = {
            'export_info': {
                'report_type': report_type,
                'community_id': community_id,
                'exported_by': current_user.name,
                'exported_at': report_data.get('report_generated_at'),
                'format': 'json'
            },
            'report_data': report_data
        }
        
        return jsonify({
            'success': True,
            'export': export_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Error exporting community report: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while exporting the report'
        }), 500