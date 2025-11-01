"""
Reading task management service
"""
from datetime import datetime, date, timedelta
from flask import current_app
from sqlalchemy.exc import IntegrityError
from app import db
from app.models.reading_task import ReadingTask, ReadingCycle, ChapterAssignment
from app.models.group import Group, ActiveParticipant
from app.models.user import User
from app.utils.constants import SAI_PARAYANAM_CHAPTERS, CYCLE_TYPES


class ReadingTaskService:
    """Service class for reading task management operations"""
    
    @staticmethod
    def create_reading_task(group_id, name, cycle_type, is_recurring=False, start_date=None, 
                          end_date=None, deadline_days=7, participant_user_ids=None, 
                          created_by_user_id=None):
        """
        Create a new reading task
        
        Args:
            group_id: Group ID where task will be created
            name: Task name
            cycle_type: Type of cycle ('daily', 'weekly', 'monthly')
            is_recurring: Whether task repeats
            start_date: Task start date (defaults to today)
            end_date: Task end date (required for recurring tasks)
            deadline_days: Days to complete each cycle
            participant_user_ids: List of user IDs to participate (defaults to active participants)
            created_by_user_id: ID of user creating the task
            
        Returns:
            tuple: (reading_task, success, message)
        """
        try:
            # Validate group exists
            group = Group.query.filter_by(id=group_id, is_active=True).first()
            if not group:
                return None, False, "Group not found"
            
            # Validate cycle type
            if cycle_type not in CYCLE_TYPES.values():
                return None, False, f"Invalid cycle type. Must be one of: {', '.join(CYCLE_TYPES.values())}"
            
            # Validate dates
            if not start_date:
                start_date = date.today()
            elif isinstance(start_date, str):
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            
            if is_recurring and not end_date:
                return None, False, "End date is required for recurring tasks"
            
            if end_date:
                if isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                if end_date <= start_date:
                    return None, False, "End date must be after start date"
            
            # Validate deadline days
            if deadline_days < 1 or deadline_days > 365:
                return None, False, "Deadline days must be between 1 and 365"
            
            # Get participants
            if participant_user_ids:
                # Validate provided participants
                if len(participant_user_ids) != 51:
                    return None, False, "Exactly 51 participants are required"
                
                # Verify all participants are group members
                group_member_ids = [m.user_id for m in group.get_active_memberships()]
                invalid_participants = set(participant_user_ids) - set(group_member_ids)
                if invalid_participants:
                    return None, False, f"Some participants are not group members: {invalid_participants}"
            else:
                # Use active participants
                active_participants = ActiveParticipant.query.filter_by(
                    group_id=group_id,
                    is_active=True
                ).all()
                
                if len(active_participants) != 51:
                    return None, False, f"Group must have exactly 51 active participants. Found {len(active_participants)}"
                
                participant_user_ids = [p.user_id for p in active_participants]
            
            # Check if task name already exists in this group
            existing = ReadingTask.query.filter_by(
                group_id=group_id,
                name=name.strip(),
                is_active=True
            ).first()
            if existing:
                return None, False, f"Reading task with name '{name}' already exists in this group"
            
            # Create new reading task
            reading_task = ReadingTask(
                group_id=group_id,
                name=name.strip(),
                cycle_type=cycle_type,
                is_recurring=is_recurring,
                start_date=start_date,
                end_date=end_date,
                deadline_days=deadline_days,
                created_by=created_by_user_id
            )
            
            db.session.add(reading_task)
            db.session.flush()  # Get the ID
            
            # Create first reading cycle
            first_cycle = ReadingTaskService._create_reading_cycle(
                reading_task, 1, start_date, participant_user_ids
            )
            
            if not first_cycle:
                db.session.rollback()
                return None, False, "Failed to create initial reading cycle"
            
            db.session.commit()
            
            current_app.logger.info(
                f"Reading task '{name}' created for group {group_id} by user {created_by_user_id}"
            )
            
            return reading_task, True, "Reading task created successfully"
            
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error creating reading task: {e}")
            return None, False, "Database error occurred while creating reading task"
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error creating reading task: {e}")
            return None, False, "An error occurred while creating the reading task"
    
    @staticmethod
    def _create_reading_cycle(reading_task, cycle_number, start_date, participant_user_ids):
        """
        Create a reading cycle for a reading task
        
        Args:
            reading_task: ReadingTask instance
            cycle_number: Cycle number
            start_date: Cycle start date
            participant_user_ids: List of participant user IDs
            
        Returns:
            ReadingCycle instance or None
        """
        try:
            # Calculate end date based on cycle type
            if reading_task.cycle_type == 'daily':
                end_date = start_date
            elif reading_task.cycle_type == 'weekly':
                end_date = start_date + timedelta(days=6)
            elif reading_task.cycle_type == 'monthly':
                end_date = start_date + timedelta(days=29)
            else:
                end_date = start_date + timedelta(days=reading_task.deadline_days - 1)
            
            # Create reading cycle
            reading_cycle = ReadingCycle(
                reading_task_id=reading_task.id,
                cycle_number=cycle_number,
                start_date=start_date,
                end_date=end_date,
                status='pending'
            )
            
            db.session.add(reading_cycle)
            db.session.flush()  # Get the ID
            
            # Create chapter assignments
            ReadingTaskService._create_chapter_assignments(reading_cycle, participant_user_ids)
            
            return reading_cycle
            
        except Exception as e:
            current_app.logger.error(f"Error creating reading cycle: {e}")
            return None
    
    @staticmethod
    def _create_chapter_assignments(reading_cycle, participant_user_ids):
        """
        Create chapter assignments for a reading cycle
        
        Args:
            reading_cycle: ReadingCycle instance
            participant_user_ids: List of participant user IDs
        """
        import random
        
        # Get all 51 chapters
        chapters = list(SAI_PARAYANAM_CHAPTERS.keys())
        
        # Shuffle participants for random assignment
        participants = participant_user_ids.copy()
        random.shuffle(participants)
        
        # Create assignments
        for i, user_id in enumerate(participants):
            chapter_number = chapters[i]
            chapter_name = SAI_PARAYANAM_CHAPTERS[chapter_number]
            
            assignment = ChapterAssignment(
                reading_cycle_id=reading_cycle.id,
                user_id=user_id,
                chapter_number=chapter_number,
                chapter_name=chapter_name
            )
            
            db.session.add(assignment)
    
    @staticmethod
    def get_reading_task(task_id):
        """
        Get reading task by ID
        
        Args:
            task_id: Reading task ID
            
        Returns:
            ReadingTask object or None
        """
        return ReadingTask.query.filter_by(id=task_id, is_active=True).first()
    
    @staticmethod
    def get_group_reading_tasks(group_id):
        """
        Get all reading tasks for a group
        
        Args:
            group_id: Group ID
            
        Returns:
            List of ReadingTask objects
        """
        return ReadingTask.query.filter_by(
            group_id=group_id,
            is_active=True
        ).order_by(ReadingTask.created_at.desc()).all()
    
    @staticmethod
    def update_reading_task(task_id, name=None, deadline_days=None, end_date=None, 
                          updated_by_user_id=None):
        """
        Update reading task information
        
        Args:
            task_id: Reading task ID to update
            name: New task name (optional)
            deadline_days: New deadline days (optional)
            end_date: New end date for recurring tasks (optional)
            updated_by_user_id: ID of user making the update
            
        Returns:
            tuple: (reading_task, success, message)
        """
        try:
            reading_task = ReadingTask.query.filter_by(id=task_id, is_active=True).first()
            if not reading_task:
                return None, False, "Reading task not found"
            
            # Check if new name conflicts with existing task in same group
            if name and name.strip() != reading_task.name:
                existing = ReadingTask.query.filter(
                    ReadingTask.group_id == reading_task.group_id,
                    ReadingTask.name == name.strip(),
                    ReadingTask.id != task_id,
                    ReadingTask.is_active == True
                ).first()
                if existing:
                    return None, False, f"Reading task with name '{name}' already exists in this group"
                
                reading_task.name = name.strip()
            
            # Update deadline days
            if deadline_days is not None:
                if deadline_days < 1 or deadline_days > 365:
                    return None, False, "Deadline days must be between 1 and 365"
                reading_task.deadline_days = deadline_days
            
            # Update end date for recurring tasks
            if end_date is not None:
                if isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                
                if reading_task.is_recurring:
                    if end_date <= reading_task.start_date:
                        return None, False, "End date must be after start date"
                    reading_task.end_date = end_date
                else:
                    return None, False, "Cannot set end date for non-recurring tasks"
            
            db.session.commit()
            
            current_app.logger.info(
                f"Reading task {task_id} updated by user {updated_by_user_id}"
            )
            
            return reading_task, True, "Reading task updated successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating reading task: {e}")
            return None, False, "An error occurred while updating the reading task"
    
    @staticmethod
    def delete_reading_task(task_id, deleted_by_user_id=None):
        """
        Soft delete a reading task (mark as inactive)
        
        Args:
            task_id: Reading task ID to delete
            deleted_by_user_id: ID of user performing the deletion
            
        Returns:
            tuple: (success, message)
        """
        try:
            reading_task = ReadingTask.query.filter_by(id=task_id, is_active=True).first()
            if not reading_task:
                return False, "Reading task not found"
            
            # Check if task has active cycles with completions
            active_cycles = reading_task.reading_cycles.filter_by(is_active=True).all()
            has_completions = any(
                cycle.chapter_assignments.filter_by(is_completed=True).first()
                for cycle in active_cycles
            )
            
            if has_completions:
                return False, "Cannot delete reading task with completed chapters. Please archive instead."
            
            # Soft delete the task and all its cycles
            reading_task.is_active = False
            for cycle in active_cycles:
                cycle.is_active = False
            
            db.session.commit()
            
            current_app.logger.info(
                f"Reading task {task_id} deleted by user {deleted_by_user_id}"
            )
            
            return True, "Reading task deleted successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error deleting reading task: {e}")
            return False, "An error occurred while deleting the reading task"
    
    @staticmethod
    def get_task_statistics(task_id):
        """
        Get detailed statistics for a reading task
        
        Args:
            task_id: Reading task ID
            
        Returns:
            dict: Task statistics
        """
        reading_task = ReadingTask.query.filter_by(id=task_id, is_active=True).first()
        if not reading_task:
            return None
        
        # Get all cycles
        cycles = reading_task.reading_cycles.filter_by(is_active=True).all()
        
        # Calculate statistics
        total_cycles = len(cycles)
        completed_cycles = sum(1 for cycle in cycles if cycle.is_completed())
        active_cycles = sum(1 for cycle in cycles if cycle.status == 'active')
        overdue_cycles = sum(1 for cycle in cycles if cycle.status == 'overdue')
        
        # Get current cycle
        current_cycle = reading_task.get_current_cycle()
        
        # Calculate overall completion percentage
        if total_cycles > 0:
            total_assignments = sum(cycle.chapter_assignments.count() for cycle in cycles)
            completed_assignments = sum(
                cycle.chapter_assignments.filter_by(is_completed=True).count() 
                for cycle in cycles
            )
            overall_completion = (completed_assignments / total_assignments * 100) if total_assignments > 0 else 0
        else:
            overall_completion = 0
        
        return {
            'reading_task': reading_task,
            'total_cycles': total_cycles,
            'completed_cycles': completed_cycles,
            'active_cycles': active_cycles,
            'overdue_cycles': overdue_cycles,
            'current_cycle': current_cycle,
            'overall_completion': round(overall_completion, 2),
            'cycles': cycles
        }
    
    @staticmethod
    def reassign_chapter(cycle_id, from_user_id, to_user_id, chapter_number=None, 
                        reassigned_by_user_id=None):
        """
        Reassign a chapter from one user to another
        
        Args:
            cycle_id: Reading cycle ID
            from_user_id: User ID to reassign from
            to_user_id: User ID to reassign to
            chapter_number: Specific chapter number (optional)
            reassigned_by_user_id: ID of user performing reassignment
            
        Returns:
            tuple: (assignment, success, message)
        """
        try:
            cycle = ReadingCycle.query.filter_by(id=cycle_id, is_active=True).first()
            if not cycle:
                return None, False, "Reading cycle not found"
            
            # Find the assignment to reassign
            if chapter_number:
                assignment = cycle.chapter_assignments.filter_by(
                    user_id=from_user_id,
                    chapter_number=chapter_number
                ).first()
            else:
                assignment = cycle.chapter_assignments.filter_by(
                    user_id=from_user_id
                ).first()
            
            if not assignment:
                return None, False, "Chapter assignment not found"
            
            if assignment.is_completed:
                return None, False, "Cannot reassign completed chapter"
            
            # Verify target user exists and is group member
            to_user = User.query.filter_by(id=to_user_id, is_active=True).first()
            if not to_user:
                return None, False, "Target user not found"
            
            # Check if target user is group member
            from app.models.group import GroupMembership
            membership = GroupMembership.query.filter_by(
                user_id=to_user_id,
                group_id=cycle.reading_task.group_id,
                is_active=True
            ).first()
            
            if not membership:
                return None, False, "Target user is not a member of this group"
            
            # Create reassignment history record
            from app.models.reading_task import ChapterReassignmentHistory
            history = ChapterReassignmentHistory(
                assignment_id=assignment.id,
                from_user_id=assignment.user_id,
                to_user_id=to_user_id,
                reassigned_by_user_id=reassigned_by_user_id,
                reason=f"Manual reassignment by admin"
            )
            db.session.add(history)
            
            # Update the assignment
            old_user_id = assignment.user_id
            assignment.user_id = to_user_id
            assignment.assigned_at = datetime.utcnow()
            
            db.session.commit()
            
            current_app.logger.info(
                f"Chapter {assignment.chapter_number} reassigned from user {old_user_id} "
                f"to user {to_user_id} in cycle {cycle_id} by user {reassigned_by_user_id}"
            )
            
            return assignment, True, f"Chapter {assignment.chapter_name} reassigned successfully"
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error reassigning chapter: {e}")
            return None, False, "An error occurred while reassigning the chapter"
    
    @staticmethod
    def get_user_assignments(user_id, group_id=None, active_only=True):
        """
        Get chapter assignments for a user
        
        Args:
            user_id: User ID
            group_id: Optional group ID to filter by
            active_only: Whether to include only active assignments
            
        Returns:
            List of ChapterAssignment objects
        """
        query = ChapterAssignment.query.filter_by(user_id=user_id)
        
        if active_only:
            query = query.join(ReadingCycle).join(ReadingTask).filter(
                ReadingTask.is_active == True,
                ReadingCycle.is_active == True
            )
        
        if group_id:
            query = query.join(ReadingCycle).join(ReadingTask).filter(
                ReadingTask.group_id == group_id
            )
        
        return query.order_by(ChapterAssignment.assigned_at.desc()).all()
    
    @staticmethod
    def get_assignment_history(assignment_id):
        """
        Get reassignment history for a chapter assignment
        
        Args:
            assignment_id: ChapterAssignment ID
            
        Returns:
            List of ChapterReassignmentHistory objects
        """
        from app.models.reading_task import ChapterReassignmentHistory
        return ChapterReassignmentHistory.query.filter_by(
            assignment_id=assignment_id
        ).order_by(ChapterReassignmentHistory.reassigned_at.desc()).all()
    
    @staticmethod
    def get_cycle_reassignment_history(cycle_id):
        """
        Get all reassignment history for a reading cycle
        
        Args:
            cycle_id: ReadingCycle ID
            
        Returns:
            List of ChapterReassignmentHistory objects
        """
        from app.models.reading_task import ChapterReassignmentHistory, ChapterAssignment
        return ChapterReassignmentHistory.query.join(ChapterAssignment).filter(
            ChapterAssignment.reading_cycle_id == cycle_id
        ).order_by(ChapterReassignmentHistory.reassigned_at.desc()).all()
    
    @staticmethod
    def process_recurring_tasks():
        """
        Process all recurring reading tasks and create new cycles as needed
        
        Returns:
            dict: Processing results with counts and messages
        """
        try:
            # Get all active recurring reading tasks
            recurring_tasks = ReadingTask.query.filter_by(
                is_recurring=True,
                is_active=True
            ).all()
            
            created_cycles = 0
            terminated_tasks = 0
            updated_statuses = 0
            errors = []
            
            for task in recurring_tasks:
                try:
                    # Check if task should be terminated (past end date)
                    if task.end_date and date.today() > task.end_date:
                        task.is_active = False
                        terminated_tasks += 1
                        current_app.logger.info(f'Terminated recurring task {task.id}: {task.name} (past end date)')
                        continue
                    
                    # Check if new cycle should be created
                    if task.should_create_next_cycle():
                        new_cycle = task.create_next_cycle()
                        if new_cycle:
                            created_cycles += 1
                            current_app.logger.info(
                                f'Created cycle {new_cycle.cycle_number} for task {task.id}: {task.name}'
                            )
                        
                except Exception as e:
                    error_msg = f'Error processing task {task.id} ({task.name}): {str(e)}'
                    errors.append(error_msg)
                    current_app.logger.error(error_msg)
                    continue
            
            # Update cycle statuses
            status_updates = ReadingTaskService._update_cycle_statuses()
            updated_statuses = status_updates
            
            db.session.commit()
            
            result = {
                'success': True,
                'created_cycles': created_cycles,
                'terminated_tasks': terminated_tasks,
                'updated_statuses': updated_statuses,
                'errors': errors,
                'total_processed': len(recurring_tasks)
            }
            
            current_app.logger.info(
                f'Recurring task processing complete: {created_cycles} cycles created, '
                f'{terminated_tasks} tasks terminated, {updated_statuses} statuses updated'
            )
            
            return result
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f'Error in recurring task processing: {e}')
            return {
                'success': False,
                'error': str(e),
                'created_cycles': 0,
                'terminated_tasks': 0,
                'updated_statuses': 0,
                'errors': [str(e)]
            }
    
    @staticmethod
    def _update_cycle_statuses():
        """
        Update the status of all active reading cycles based on current date
        
        Returns:
            int: Number of cycles with updated status
        """
        active_cycles = ReadingCycle.query.filter_by(is_active=True).all()
        updated_count = 0
        
        for cycle in active_cycles:
            old_status = cycle.status
            cycle.update_status()
            
            if old_status != cycle.status:
                updated_count += 1
                current_app.logger.debug(
                    f'Updated cycle {cycle.id} status: {old_status} -> {cycle.status}'
                )
        
        return updated_count
    
    @staticmethod
    def get_recurring_tasks_summary():
        """
        Get summary of all recurring reading tasks
        
        Returns:
            dict: Summary information about recurring tasks
        """
        active_recurring = ReadingTask.query.filter_by(
            is_recurring=True,
            is_active=True
        ).count()
        
        inactive_recurring = ReadingTask.query.filter_by(
            is_recurring=True,
            is_active=False
        ).count()
        
        # Tasks that need new cycles
        tasks_needing_cycles = 0
        tasks_expiring_soon = 0
        
        for task in ReadingTask.query.filter_by(is_recurring=True, is_active=True).all():
            if task.should_create_next_cycle():
                tasks_needing_cycles += 1
            
            if task.end_date and (task.end_date - date.today()).days <= 7:
                tasks_expiring_soon += 1
        
        return {
            'active_recurring_tasks': active_recurring,
            'inactive_recurring_tasks': inactive_recurring,
            'tasks_needing_cycles': tasks_needing_cycles,
            'tasks_expiring_soon': tasks_expiring_soon
        }