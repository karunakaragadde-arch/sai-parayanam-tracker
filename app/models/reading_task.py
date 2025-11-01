"""
Reading task and assignment models for Sai Parayanam Tracker
"""
from datetime import datetime, date, timedelta
from app import db
from app.utils.constants import SAI_PARAYANAM_CHAPTERS, CYCLE_TYPES, CYCLE_STATUSES


class ReadingTask(db.Model):
    """Reading task model for managing Sai Parayanam reading cycles"""
    __tablename__ = 'reading_tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('groups.id'), nullable=False)
    cycle_type = db.Column(
        db.Enum('daily', 'weekly', 'monthly', name='cycle_types'), 
        nullable=False
    )
    is_recurring = db.Column(db.Boolean, default=False, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=True)  # For recurring tasks
    deadline_days = db.Column(db.Integer, default=7, nullable=False)  # Days to complete
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    group = db.relationship('Group', back_populates='reading_tasks')
    creator = db.relationship('User')
    reading_cycles = db.relationship('ReadingCycle', back_populates='reading_task', lazy='dynamic')
    
    def __repr__(self):
        return f'<ReadingTask {self.name} for {self.group.name}>'
    
    def get_active_cycles(self):
        """Get all active reading cycles for this task"""
        return self.reading_cycles.filter_by(is_active=True).all()
    
    def get_current_cycle(self):
        """Get the current active reading cycle"""
        today = date.today()
        return self.reading_cycles.filter(
            db.and_(
                ReadingCycle.start_date <= today,
                ReadingCycle.end_date >= today,
                ReadingCycle.is_active == True
            )
        ).first()
    
    def get_next_cycle_start_date(self):
        """Calculate the start date for the next cycle"""
        if not self.is_recurring:
            return None
        
        last_cycle = self.reading_cycles.order_by(ReadingCycle.end_date.desc()).first()
        
        if not last_cycle:
            return self.start_date
        
        if self.cycle_type == 'daily':
            return last_cycle.end_date + timedelta(days=1)
        elif self.cycle_type == 'weekly':
            return last_cycle.end_date + timedelta(days=1)
        elif self.cycle_type == 'monthly':
            # Add one month (approximately 30 days)
            return last_cycle.end_date + timedelta(days=30)
        
        return None
    
    def should_create_next_cycle(self):
        """Check if a new cycle should be created"""
        if not self.is_recurring or not self.is_active:
            return False
        
        if self.end_date and date.today() > self.end_date:
            return False
        
        next_start = self.get_next_cycle_start_date()
        if not next_start:
            return False
        
        # Check if next cycle already exists
        existing_cycle = self.reading_cycles.filter_by(
            start_date=next_start,
            is_active=True
        ).first()
        
        return existing_cycle is None
    
    def create_next_cycle(self):
        """Create the next reading cycle"""
        if not self.should_create_next_cycle():
            return None
        
        next_start = self.get_next_cycle_start_date()
        if not next_start:
            return None
        
        # Calculate end date based on cycle type
        if self.cycle_type == 'daily':
            end_date = next_start
        elif self.cycle_type == 'weekly':
            end_date = next_start + timedelta(days=6)
        elif self.cycle_type == 'monthly':
            end_date = next_start + timedelta(days=29)
        else:
            end_date = next_start + timedelta(days=self.deadline_days - 1)
        
        # Get next cycle number
        last_cycle = self.reading_cycles.order_by(ReadingCycle.cycle_number.desc()).first()
        cycle_number = (last_cycle.cycle_number + 1) if last_cycle else 1
        
        # Create new cycle
        new_cycle = ReadingCycle(
            reading_task_id=self.id,
            cycle_number=cycle_number,
            start_date=next_start,
            end_date=end_date,
            status='pending'
        )
        
        db.session.add(new_cycle)
        db.session.flush()  # Get the ID
        
        # Create chapter assignments for this cycle
        new_cycle.create_chapter_assignments()
        
        return new_cycle


class ReadingCycle(db.Model):
    """Individual reading cycle instance for a reading task"""
    __tablename__ = 'reading_cycles'
    
    id = db.Column(db.Integer, primary_key=True)
    reading_task_id = db.Column(db.Integer, db.ForeignKey('reading_tasks.id'), nullable=False)
    cycle_number = db.Column(db.Integer, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(
        db.Enum('pending', 'active', 'completed', 'overdue', name='cycle_statuses'), 
        default='pending', 
        nullable=False
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    reading_task = db.relationship('ReadingTask', back_populates='reading_cycles')
    chapter_assignments = db.relationship('ChapterAssignment', back_populates='reading_cycle', lazy='dynamic')
    
    def __repr__(self):
        return f'<ReadingCycle {self.cycle_number} for {self.reading_task.name}>'
    
    def update_status(self):
        """Update cycle status based on current date and completion"""
        today = date.today()
        
        if today < self.start_date:
            self.status = 'pending'
        elif today > self.end_date:
            if self.is_completed():
                self.status = 'completed'
            else:
                self.status = 'overdue'
        else:
            if self.is_completed():
                self.status = 'completed'
            else:
                self.status = 'active'
    
    def is_completed(self):
        """Check if all chapters in this cycle are completed"""
        total_assignments = self.chapter_assignments.count()
        completed_assignments = self.chapter_assignments.filter_by(is_completed=True).count()
        return total_assignments > 0 and total_assignments == completed_assignments
    
    def get_completion_percentage(self):
        """Get completion percentage for this cycle"""
        total_assignments = self.chapter_assignments.count()
        if total_assignments == 0:
            return 0
        
        completed_assignments = self.chapter_assignments.filter_by(is_completed=True).count()
        return round((completed_assignments / total_assignments) * 100, 2)
    
    def get_pending_assignments(self):
        """Get all pending chapter assignments"""
        return self.chapter_assignments.filter_by(is_completed=False).all()
    
    def get_completed_assignments(self):
        """Get all completed chapter assignments"""
        return self.chapter_assignments.filter_by(is_completed=True).all()
    
    def create_chapter_assignments(self):
        """Create chapter assignments for this cycle using active participants"""
        from app.models.group import ActiveParticipant
        import random
        
        # Get active participants for the group
        active_participants = ActiveParticipant.query.filter_by(
            group_id=self.reading_task.group_id,
            is_active=True
        ).all()
        
        if len(active_participants) != 51:
            raise ValueError(f"Expected 51 active participants, found {len(active_participants)}")
        
        # Get all 51 chapters
        chapters = list(SAI_PARAYANAM_CHAPTERS.keys())
        
        # Shuffle participants for random assignment
        participants = active_participants.copy()
        random.shuffle(participants)
        
        # Create assignments
        for i, participant in enumerate(participants):
            chapter_number = chapters[i]
            chapter_name = SAI_PARAYANAM_CHAPTERS[chapter_number]
            
            assignment = ChapterAssignment(
                reading_cycle_id=self.id,
                user_id=participant.user_id,
                chapter_number=chapter_number,
                chapter_name=chapter_name
            )
            
            db.session.add(assignment)
    
    def reassign_chapter(self, from_user_id, to_user_id, chapter_number=None):
        """Reassign a chapter from one user to another"""
        # Find the assignment to reassign
        if chapter_number:
            assignment = self.chapter_assignments.filter_by(
                user_id=from_user_id,
                chapter_number=chapter_number
            ).first()
        else:
            assignment = self.chapter_assignments.filter_by(
                user_id=from_user_id
            ).first()
        
        if not assignment:
            raise ValueError("Assignment not found")
        
        if assignment.is_completed:
            raise ValueError("Cannot reassign completed chapter")
        
        # Check if target user already has an assignment
        existing_assignment = self.chapter_assignments.filter_by(
            user_id=to_user_id
        ).first()
        
        if existing_assignment:
            # User already has an assignment, they'll get multiple chapters
            pass
        
        # Update the assignment
        assignment.user_id = to_user_id
        assignment.assigned_at = datetime.utcnow()
        
        return assignment


class ChapterAssignment(db.Model):
    """Individual chapter assignment for a reading cycle"""
    __tablename__ = 'chapter_assignments'
    
    id = db.Column(db.Integer, primary_key=True)
    reading_cycle_id = db.Column(db.Integer, db.ForeignKey('reading_cycles.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    chapter_number = db.Column(db.Integer, nullable=False)  # 1-51
    chapter_name = db.Column(db.String(100), nullable=False)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    
    # Relationships
    reading_cycle = db.relationship('ReadingCycle', back_populates='chapter_assignments')
    user = db.relationship('User', back_populates='chapter_assignments')
    reassignment_history = db.relationship('ChapterReassignmentHistory', back_populates='assignment', lazy='dynamic')
    
    def __repr__(self):
        return f'<ChapterAssignment {self.chapter_name} to {self.user.name}>'
    
    def mark_completed(self):
        """Mark this chapter assignment as completed"""
        if not self.is_completed:
            self.is_completed = True
            self.completed_at = datetime.utcnow()
            
            # Update the reading cycle status
            self.reading_cycle.update_status()
    
    def mark_incomplete(self):
        """Mark this chapter assignment as incomplete"""
        if self.is_completed:
            self.is_completed = False
            self.completed_at = None
            
            # Update the reading cycle status
            self.reading_cycle.update_status()
    
    def is_overdue(self):
        """Check if this assignment is overdue"""
        if self.is_completed:
            return False
        
        return date.today() > self.reading_cycle.end_date
    
    def days_until_deadline(self):
        """Get number of days until deadline"""
        if self.is_completed:
            return None
        
        delta = self.reading_cycle.end_date - date.today()
        return delta.days
    
    def get_reminder_date(self, days_before=2):
        """Get the date when reminder should be sent"""
        return self.reading_cycle.end_date - timedelta(days=days_before)
    
    def should_send_reminder(self, days_before=2):
        """Check if reminder should be sent for this assignment"""
        if self.is_completed:
            return False
        
        reminder_date = self.get_reminder_date(days_before)
        return date.today() >= reminder_date and date.today() <= self.reading_cycle.end_date


class ChapterReassignmentHistory(db.Model):
    """Track history of chapter reassignments"""
    __tablename__ = 'chapter_reassignment_history'
    
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey('chapter_assignments.id'), nullable=False)
    from_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    to_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reassigned_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reassigned_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    reason = db.Column(db.String(500), nullable=True)
    
    # Relationships
    assignment = db.relationship('ChapterAssignment', back_populates='reassignment_history')
    from_user = db.relationship('User', foreign_keys=[from_user_id])
    to_user = db.relationship('User', foreign_keys=[to_user_id])
    reassigned_by = db.relationship('User', foreign_keys=[reassigned_by_user_id])
    
    def __repr__(self):
        return f'<ChapterReassignmentHistory {self.assignment.chapter_name} from {self.from_user.name} to {self.to_user.name}>'