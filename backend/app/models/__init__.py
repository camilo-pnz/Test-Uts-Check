"""Modelos ORM de HU-CHECK UTS — exportados para que Alembic los detecte."""

from app.models.evaluation import EvaluationResult
from app.models.expert_review import ExpertReview
from app.models.project import Project, ProjectCriterion, ProjectRequirement
from app.models.security_block import SecurityBlock
from app.models.story import AcceptanceCriteria, UserStory
from app.models.team import Team, TeamMember
from app.models.user import User

__all__ = [
    "User",
    "Project",
    "ProjectCriterion",
    "ProjectRequirement",
    "Team",
    "TeamMember",
    "UserStory",
    "AcceptanceCriteria",
    "EvaluationResult",
    "ExpertReview",
    "SecurityBlock",
]
