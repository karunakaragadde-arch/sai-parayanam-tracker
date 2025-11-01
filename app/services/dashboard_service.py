"""
Dashboard service for user dashboard functionality
"""
from datetime import date, datetime
from sqlalchemy import and_, or_
from app import db
from app.models.user import User
from app.models.group import Group, GroupMembership
from app.models.reading_task import ReadingTask, ReadingCycle, ChapterAssignment


class DashboardService:
    """Service for managing user dashboard data"""
    
    @staticmethod
    def get_user_dashboard_data(user_id):
        """Get comprehensive dashboard data for a user"""
        user = User.query.get_or_404(user_id)
        
        # Get user's active group memberships
        active_memberships = user.get_active_group_memberships()
        
        # Get current chapter assignments across all groups
        current_assignments = DashboardService.get_user_current_assignments(user_id)
        
        # Get upcoming assignments
        upcoming_assignments = DashboardService.get_user_upcoming_assignments(user_id)
        
        # Get completed assignments (recent)
        completed_assignments = DashboardService.get_user_recent_completed_assignments(user_id)
        
        # Get group overview data
        group_overview = DashboardService.get_user_group_overview(user_id)
        
        return {
            'user': user,
            'active_memberships': active_memberships,
            'current_assignments': current_assignments,
            'upcoming_assignments': upcoming_assignments,
            'completed_assignments': completed_assignments,
            'group_overview': group_overview,
            'total_groups': len(active_memberships),
            'can_join_more_groups': user.can_join_group()
        }
    
    @staticmethod
    def get_user_current_assignments(user_id):
        """Get user's current active chapter assignments"""
        today = date.today()
        
        assignments = ChapterAssignment.query.join(ReadingCycle).join(ReadingTask).filter(
            and_(
                ChapterAssignment.user_id == user_id,
                ChapterAssignment.is_completed == False,
                ReadingCycle.start_date <= today,
                ReadingCycle.end_date >= today,
                ReadingCycle.is_active == True,
                ReadingTask.is_active == True
            )
        ).order_by(ReadingCycle.end_date.asc()).all()
        
        return assignments
    
    @staticmethod
    def get_user_upcoming_assignments(user_id, limit=5):
        """Get user's upcoming chapter assignments"""
        today = date.today()
        
        assignments = ChapterAssignment.query.join(ReadingCycle).join(ReadingTask).filter(
            and_(
                ChapterAssignment.user_id == user_id,
                ReadingCycle.start_date > today,
                ReadingCycle.is_active == True,
                ReadingTask.is_active == True
            )
        ).order_by(ReadingCycle.start_date.asc()).limit(limit).all()
        
        return assignments
    
    @staticmethod
    def get_user_recent_completed_assignments(user_id, limit=10):
        """Get user's recently completed chapter assignments"""
        assignments = ChapterAssignment.query.join(ReadingCycle).join(ReadingTask).filter(
            and_(
                ChapterAssignment.user_id == user_id,
                ChapterAssignment.is_completed == True,
                ReadingTask.is_active == True
            )
        ).order_by(ChapterAssignment.completed_at.desc()).limit(limit).all()
        
        return assignments
    
    @staticmethod
    def get_user_group_overview(user_id):
        """Get overview of user's groups with reading task information"""
        user = User.query.get_or_404(user_id)
        group_data = []
        
        for membership in user.get_active_group_memberships():
            group = membership.group
            
            # Get current reading cycles for this group
            today = date.today()
            current_cycles = ReadingCycle.query.join(ReadingTask).filter(
                and_(
                    ReadingTask.group_id == group.id,
                    ReadingCycle.start_date <= today,
                    ReadingCycle.end_date >= today,
                    ReadingCycle.is_active == True,
                    ReadingTask.is_active == True
                )
            ).all()
            
            # Get user's assignments in current cycles
            current_assignments = []
            for cycle in current_cycles:
                assignments = ChapterAssignment.query.filter(
                    and_(
                        ChapterAssignment.reading_cycle_id == cycle.id,
                        ChapterAssignment.user_id == user_id
                    )
                ).all()
                current_assignments.extend(assignments)
            
            # Calculate completion stats for this group
            total_assignments = len(current_assignments)
            completed_assignments = len([a for a in current_assignments if a.is_completed])
            
            group_info = {
                'group': group,
                'membership': membership,
                'current_cycles': current_cycles,
                'current_assignments': current_assignments,
                'total_assignments': total_assignments,
                'completed_assignments': completed_assignments,
                'completion_percentage': round((completed_assignments / total_assignments * 100), 2) if total_assignments > 0 else 0,
                'member_count': group.get_member_count(),
                'is_full': group.is_full()
            }
            
            group_data.append(group_info)
        
        return group_data
    
    @staticmethod
    def get_assignment_summary_stats(user_id):
        """Get summary statistics for user's assignments"""
        user = User.query.get_or_404(user_id)
        
        # Total assignments ever
        total_assignments = ChapterAssignment.query.filter_by(user_id=user_id).count()
        
        # Completed assignments
        completed_assignments = ChapterAssignment.query.filter_by(
            user_id=user_id, 
            is_completed=True
        ).count()
        
        # Current active assignments
        today = date.today()
        active_assignments = ChapterAssignment.query.join(ReadingCycle).filter(
            and_(
                ChapterAssignment.user_id == user_id,
                ChapterAssignment.is_completed == False,
                ReadingCycle.start_date <= today,
                ReadingCycle.end_date >= today,
                ReadingCycle.is_active == True
            )
        ).count()
        
        # Overdue assignments
        overdue_assignments = ChapterAssignment.query.join(ReadingCycle).filter(
            and_(
                ChapterAssignment.user_id == user_id,
                ChapterAssignment.is_completed == False,
                ReadingCycle.end_date < today,
                ReadingCycle.is_active == True
            )
        ).count()
        
        return {
            'total_assignments': total_assignments,
            'completed_assignments': completed_assignments,
            'active_assignments': active_assignments,
            'overdue_assignments': overdue_assignments,
            'completion_rate': round((completed_assignments / total_assignments * 100), 2) if total_assignments > 0 else 0
        }
    
    @staticmethod
    def mark_chapter_completed(assignment_id, user_id):
        """Mark a chapter assignment as completed"""
        assignment = ChapterAssignment.query.filter_by(
            id=assignment_id,
            user_id=user_id
        ).first()
        
        if not assignment:
            raise ValueError("Assignment not found or not owned by user")
        
        if assignment.is_completed:
            raise ValueError("Assignment is already completed")
        
        assignment.mark_completed()
        db.session.commit()
        
        return assignment
    
    @staticmethod
    def mark_chapter_incomplete(assignment_id, user_id):
        """Mark a chapter assignment as incomplete (undo completion)"""
        assignment = ChapterAssignment.query.filter_by(
            id=assignment_id,
            user_id=user_id
        ).first()
        
        if not assignment:
            raise ValueError("Assignment not found or not owned by user")
        
        if not assignment.is_completed:
            raise ValueError("Assignment is not completed")
        
        assignment.mark_incomplete()
        db.session.commit()
        
        return assignment