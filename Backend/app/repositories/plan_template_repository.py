"""
Plan template repository module.

Read-only data access for the suggested plans in plan_templates and
plan_template_items, and the degree_programs they belong to.
"""

from typing import List, Optional
from sqlmodel import Session, select
from app.models.schema import DegreeProgram, PlanTemplate, PlanTemplateItem


class PlanTemplateRepository:
    """
    Repository responsible for reading PlanTemplate entities.
    """

    def __init__(self, session: Session):
        """
        Initialize the repository with an active DB session.

        Args:
            session: SQLModel session instance, used to execute queries.
        """
        self.session = session

    ##------------------------Read Operations-----------------------##
    def getTemplates(self) -> List[tuple[PlanTemplate, DegreeProgram]]:
        """
        Retrieves every template with the degree program it belongs to.

        Returns:
            List of (PlanTemplate, DegreeProgram), ordered by program, length and track.
        """
        statement = (
            select(PlanTemplate, DegreeProgram)
            .join(DegreeProgram, PlanTemplate.program_code == DegreeProgram.code)
            .order_by(DegreeProgram.code, PlanTemplate.semester_count, PlanTemplate.track)
        )
        return list(self.session.exec(statement).all())

    def getTemplateById(self, template_id: int) -> Optional[PlanTemplate]:
        """
        Retrieves a template by its primary key.

        Args:
            template_id: Unique identifier of the template.

        Returns:
            The matching PlanTemplate if found, otherwise None.
        """
        return self.session.get(PlanTemplate, template_id)

    def getItemsForTemplates(self, template_ids: List[int]) -> List[PlanTemplateItem]:
        """
        Retrieves the items of several templates in a single query.

        Args:
            template_ids: IDs of the templates.

        Returns:
            Their items, ordered by template, semester and position in the semester.
        """
        if not template_ids:
            return []
        statement = (
            select(PlanTemplateItem)
            .where(PlanTemplateItem.template_id.in_(template_ids))
            .order_by(PlanTemplateItem.template_id, PlanTemplateItem.semester_index, PlanTemplateItem.sort_order)
        )
        return list(self.session.exec(statement).all())
