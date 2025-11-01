"""
Community model for Sai Parayanam Tracker
"""
from datetime import datetime
from app import db


class Community(db.Model):
    """Community model - top level organization containing groups"""
    __tablename__ = 'communities'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    groups = db.relationship('Group', back_populates='community', lazy='dynamic')
    admin_roles = db.relationship('AdminRole', back_populates='community', lazy='dynamic')
    
    def __repr__(self):
        return f'<Community {self.name}>'
    
    def get_active_groups(self):
        """Get all active groups in this community"""
        return self.groups.filter_by(is_active=True).all()
    
    def get_group_count(self):
        """Get count of active groups in this community"""
        return self.groups.filter_by(is_active=True).count()
    
    def get_total_members(self):
        """Get total number of members across all groups in community"""
        total = 0
        for group in self.get_active_groups():
            total += group.get_member_count()
        return total
    
    def get_community_admins(self):
        """Get all community administrators"""
        from app.models.admin import AdminRole
        return self.admin_roles.filter(
            db.and_(
                AdminRole.is_active == True,
                db.or_(
                    AdminRole.role_type == 'community_admin',
                    AdminRole.role_type == 'community_super_admin'
                )
            )
        ).all()