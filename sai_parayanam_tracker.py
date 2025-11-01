"""
Main application entry point for Sai Parayanam Tracker
"""
import os
from app import create_app, db
from app.models import User, Community, Group, GroupMembership, AdminRole, ReadingTask, ReadingCycle, ChapterAssignment, ActiveParticipant
from app.cli import register_commands

app = create_app()

# Register CLI commands
register_commands(app)


@app.shell_context_processor
def make_shell_context():
    """Make database models available in flask shell"""
    return {
        'db': db,
        'User': User,
        'Community': Community,
        'Group': Group,
        'GroupMembership': GroupMembership,
        'AdminRole': AdminRole,
        'ReadingTask': ReadingTask,
        'ReadingCycle': ReadingCycle,
        'ChapterAssignment': ChapterAssignment,
        'ActiveParticipant': ActiveParticipant
    }


if __name__ == '__main__':
    app.run(debug=True)