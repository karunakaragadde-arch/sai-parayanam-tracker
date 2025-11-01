"""
Reporting service for community analytics and progress tracking
"""
from datetime import datetime, timedelta
from sqlalchemy import func, desc
from app import db
from app.models.community import Community
from app.models.group import Group, GroupMembership, ActiveParticipant
from app.models.user import User
from app.models.admin import AdminRole
from app.models.reading_task import ReadingTask, ChapterAssignment


class ReportingService:
    """Service class for generating community reports and analytics"""
    
    @staticmethod
    def get_community_overview_report(community_id, date_range_days=30):
        """
        Generate comprehensive community overview report
        
        Args:
            community_id: Community ID
            date_range_days: Number of days to include in trend analysis
            
        Returns:
            dict: Community overview report data
        """
        community = Community.query.filter_by(id=community_id, is_active=True).first()
        if not community:
            return None
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=date_range_days)
        
        # Basic community stats
        groups = community.get_active_groups()
        total_members = sum(group.get_member_count() for group in groups)
        total_active_participants = sum(group.get_active_participants_count() for group in groups)
        
        # Group statistics
        group_stats = []
        for group in groups:
            group_data = {
                'id': group.id,
                'name': group.name,
                'member_count': group.get_member_count(),
                'active_participants': group.get_active_participants_count(),
                'capacity_utilization': (group.get_member_count() / group.max_members) * 100,
                'is_full': group.is_full(),
                'created_at': group.created_at
            }
            
            # Get recent reading tasks for this group
            recent_tasks = ReadingTask.query.filter(
                ReadingTask.group_id == group.id,
                ReadingTask.created_at >= start_date,
                ReadingTask.is_active == True
            ).count()
            
            group_data['recent_reading_tasks'] = recent_tasks
            group_stats.append(group_data)
        
        # Membership trends
        membership_trend = ReportingService._get_membership_trend(community_id, date_range_days)
        
        # Admin statistics
        admins = community.get_community_admins()
        admin_stats = {
            'total_admins': len(admins),
            'community_admins': len([a for a in admins if a.role_type == 'community_admin']),
            'community_super_admins': len([a for a in admins if a.role_type == 'community_super_admin'])
        }
        
        # Reading activity summary
        reading_activity = ReportingService._get_reading_activity_summary(community_id, date_range_days)
        
        return {
            'community': {
                'id': community.id,
                'name': community.name,
                'description': community.description,
                'created_at': community.created_at
            },
            'summary': {
                'total_groups': len(groups),
                'total_members': total_members,
                'total_active_participants': total_active_participants,
                'average_group_size': total_members / len(groups) if groups else 0,
                'capacity_utilization': (total_members / sum(g.max_members for g in groups)) * 100 if groups else 0
            },
            'groups': group_stats,
            'membership_trend': membership_trend,
            'admin_stats': admin_stats,
            'reading_activity': reading_activity,
            'report_generated_at': datetime.utcnow(),
            'date_range': {
                'start_date': start_date,
                'end_date': end_date,
                'days': date_range_days
            }
        }
    
    @staticmethod
    def get_community_progress_report(community_id, date_range_days=30):
        """
        Generate community progress and performance report
        
        Args:
            community_id: Community ID
            date_range_days: Number of days for progress analysis
            
        Returns:
            dict: Community progress report data
        """
        community = Community.query.filter_by(id=community_id, is_active=True).first()
        if not community:
            return None
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=date_range_days)
        
        # Get all groups in community
        groups = community.get_active_groups()
        
        # Progress metrics per group
        group_progress = []
        total_chapters_assigned = 0
        total_chapters_completed = 0
        
        for group in groups:
            # Get reading tasks for this group in date range
            reading_tasks = ReadingTask.query.filter(
                ReadingTask.group_id == group.id,
                ReadingTask.created_at >= start_date,
                ReadingTask.is_active == True
            ).all()
            
            group_chapters_assigned = 0
            group_chapters_completed = 0
            
            for task in reading_tasks:
                # Count chapter assignments
                assignments = ChapterAssignment.query.filter_by(
                    reading_task_id=task.id,
                    is_active=True
                ).all()
                
                group_chapters_assigned += len(assignments)
                group_chapters_completed += len([a for a in assignments if a.completion_date])
            
            completion_rate = (group_chapters_completed / group_chapters_assigned * 100) if group_chapters_assigned > 0 else 0
            
            group_data = {
                'id': group.id,
                'name': group.name,
                'member_count': group.get_member_count(),
                'active_participants': group.get_active_participants_count(),
                'reading_tasks_count': len(reading_tasks),
                'chapters_assigned': group_chapters_assigned,
                'chapters_completed': group_chapters_completed,
                'completion_rate': completion_rate,
                'participation_rate': (group.get_active_participants_count() / group.get_member_count() * 100) if group.get_member_count() > 0 else 0
            }
            
            group_progress.append(group_data)
            total_chapters_assigned += group_chapters_assigned
            total_chapters_completed += group_chapters_completed
        
        # Overall community progress
        overall_completion_rate = (total_chapters_completed / total_chapters_assigned * 100) if total_chapters_assigned > 0 else 0
        
        # Top performing groups
        top_groups = sorted(group_progress, key=lambda x: x['completion_rate'], reverse=True)[:5]
        
        # Groups needing attention (low completion rates)
        attention_groups = [g for g in group_progress if g['completion_rate'] < 50 and g['chapters_assigned'] > 0]
        
        return {
            'community': {
                'id': community.id,
                'name': community.name
            },
            'overall_progress': {
                'total_chapters_assigned': total_chapters_assigned,
                'total_chapters_completed': total_chapters_completed,
                'completion_rate': overall_completion_rate,
                'total_reading_tasks': sum(g['reading_tasks_count'] for g in group_progress)
            },
            'group_progress': group_progress,
            'top_performing_groups': top_groups,
            'groups_needing_attention': attention_groups,
            'report_generated_at': datetime.utcnow(),
            'date_range': {
                'start_date': start_date,
                'end_date': end_date,
                'days': date_range_days
            }
        }
    
    @staticmethod
    def get_community_member_analytics(community_id):
        """
        Generate member analytics and engagement report
        
        Args:
            community_id: Community ID
            
        Returns:
            dict: Member analytics data
        """
        community = Community.query.filter_by(id=community_id, is_active=True).first()
        if not community:
            return None
        
        groups = community.get_active_groups()
        
        # Member distribution across groups
        member_distribution = []
        total_members = 0
        
        for group in groups:
            member_count = group.get_member_count()
            active_count = group.get_active_participants_count()
            
            member_distribution.append({
                'group_id': group.id,
                'group_name': group.name,
                'total_members': member_count,
                'active_participants': active_count,
                'inactive_members': member_count - active_count,
                'capacity': group.max_members,
                'utilization_rate': (member_count / group.max_members) * 100
            })
            
            total_members += member_count
        
        # Get member join trends (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_joins = GroupMembership.query.join(Group).filter(
            Group.community_id == community_id,
            GroupMembership.joined_at >= thirty_days_ago,
            GroupMembership.is_active == True
        ).count()
        
        # Active vs inactive member ratio
        total_active = sum(g['active_participants'] for g in member_distribution)
        total_inactive = total_members - total_active
        
        return {
            'community': {
                'id': community.id,
                'name': community.name
            },
            'member_summary': {
                'total_members': total_members,
                'total_active_participants': total_active,
                'total_inactive_members': total_inactive,
                'activity_rate': (total_active / total_members * 100) if total_members > 0 else 0,
                'recent_joins_30_days': recent_joins
            },
            'group_distribution': member_distribution,
            'capacity_analysis': {
                'total_capacity': sum(g['capacity'] for g in member_distribution),
                'total_utilized': total_members,
                'available_spots': sum(g['capacity'] for g in member_distribution) - total_members,
                'overall_utilization': (total_members / sum(g['capacity'] for g in member_distribution) * 100) if member_distribution else 0
            },
            'report_generated_at': datetime.utcnow()
        }
    
    @staticmethod
    def _get_membership_trend(community_id, days=30):
        """Get membership growth trend over specified days"""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Get daily membership counts
        daily_counts = []
        current_date = start_date
        
        while current_date <= end_date:
            next_date = current_date + timedelta(days=1)
            
            # Count memberships that existed on this date
            count = GroupMembership.query.join(Group).filter(
                Group.community_id == community_id,
                GroupMembership.joined_at <= next_date,
                db.or_(
                    GroupMembership.is_active == True,
                    GroupMembership.joined_at > current_date  # Include those who joined and left same day
                )
            ).count()
            
            daily_counts.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'member_count': count
            })
            
            current_date = next_date
        
        return daily_counts
    
    @staticmethod
    def _get_reading_activity_summary(community_id, days=30):
        """Get reading activity summary for the community"""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Get all groups in community
        group_ids = [g.id for g in Community.query.get(community_id).get_active_groups()]
        
        if not group_ids:
            return {
                'total_reading_tasks': 0,
                'total_chapters_assigned': 0,
                'total_chapters_completed': 0,
                'completion_rate': 0,
                'recent_activity': []
            }
        
        # Count reading tasks created in date range
        reading_tasks = ReadingTask.query.filter(
            ReadingTask.group_id.in_(group_ids),
            ReadingTask.created_at >= start_date,
            ReadingTask.is_active == True
        ).all()
        
        # Count chapter assignments and completions
        total_assignments = 0
        total_completions = 0
        
        for task in reading_tasks:
            assignments = ChapterAssignment.query.filter_by(
                reading_task_id=task.id,
                is_active=True
            ).all()
            
            total_assignments += len(assignments)
            total_completions += len([a for a in assignments if a.completion_date])
        
        # Recent activity (last 7 days)
        week_ago = end_date - timedelta(days=7)
        recent_tasks = ReadingTask.query.filter(
            ReadingTask.group_id.in_(group_ids),
            ReadingTask.created_at >= week_ago,
            ReadingTask.is_active == True
        ).order_by(desc(ReadingTask.created_at)).limit(10).all()
        
        recent_activity = [{
            'task_id': task.id,
            'group_name': task.group.name,
            'created_at': task.created_at,
            'chapter_count': ChapterAssignment.query.filter_by(
                reading_task_id=task.id,
                is_active=True
            ).count()
        } for task in recent_tasks]
        
        return {
            'total_reading_tasks': len(reading_tasks),
            'total_chapters_assigned': total_assignments,
            'total_chapters_completed': total_completions,
            'completion_rate': (total_completions / total_assignments * 100) if total_assignments > 0 else 0,
            'recent_activity': recent_activity
        }
    
    @staticmethod
    def get_system_wide_report():
        """
        Generate system-wide analytics report (for system super admins)
        
        Returns:
            dict: System-wide report data
        """
        # Community statistics
        total_communities = Community.query.filter_by(is_active=True).count()
        total_groups = Group.query.filter_by(is_active=True).count()
        total_users = User.query.filter_by(is_active=True).count()
        total_memberships = GroupMembership.query.filter_by(is_active=True).count()
        
        # Admin statistics
        admin_counts = {
            'system_super_admins': AdminRole.query.filter_by(
                role_type='system_super_admin',
                is_active=True
            ).count(),
            'community_super_admins': AdminRole.query.filter_by(
                role_type='community_super_admin',
                is_active=True
            ).count(),
            'community_admins': AdminRole.query.filter_by(
                role_type='community_admin',
                is_active=True
            ).count(),
            'group_admins': AdminRole.query.filter_by(
                role_type='group_admin',
                is_active=True
            ).count()
        }
        
        # Top communities by member count
        top_communities = db.session.query(
            Community.id,
            Community.name,
            func.count(GroupMembership.id).label('member_count')
        ).join(Group).join(GroupMembership).filter(
            Community.is_active == True,
            Group.is_active == True,
            GroupMembership.is_active == True
        ).group_by(Community.id, Community.name).order_by(
            desc('member_count')
        ).limit(10).all()
        
        # Recent growth (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_communities = Community.query.filter(
            Community.created_at >= thirty_days_ago,
            Community.is_active == True
        ).count()
        
        recent_groups = Group.query.filter(
            Group.created_at >= thirty_days_ago,
            Group.is_active == True
        ).count()
        
        recent_memberships = GroupMembership.query.filter(
            GroupMembership.joined_at >= thirty_days_ago,
            GroupMembership.is_active == True
        ).count()
        
        return {
            'system_summary': {
                'total_communities': total_communities,
                'total_groups': total_groups,
                'total_users': total_users,
                'total_memberships': total_memberships,
                'average_groups_per_community': total_groups / total_communities if total_communities > 0 else 0,
                'average_members_per_group': total_memberships / total_groups if total_groups > 0 else 0
            },
            'admin_statistics': admin_counts,
            'top_communities': [{
                'id': comm.id,
                'name': comm.name,
                'member_count': comm.member_count
            } for comm in top_communities],
            'recent_growth': {
                'new_communities_30_days': recent_communities,
                'new_groups_30_days': recent_groups,
                'new_memberships_30_days': recent_memberships
            },
            'report_generated_at': datetime.utcnow()
        }