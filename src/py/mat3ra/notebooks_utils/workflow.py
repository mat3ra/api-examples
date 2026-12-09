from typing import List, Optional

from mat3ra.made.material import Material
from mat3ra.wode import Workflow
from mat3ra.wode.context.providers import PointsGridDataProvider
from mat3ra.wode.tools.espresso import PW_RELAX_UNIT_NAME, PW_SCF_UNIT_NAME, patch_workflow_qe_input
from mat3ra.wode.tools.espresso.helpers import FORTRAN_NUMBER_PATTERN
from mat3ra.wode.tools.workflow import (
    apply_kgrid_to_unit_context_by_name,
    apply_planewave_cutoffs_to_unit_context_by_name,
    set_assignment_value,
)


def apply_scf_kgrid(
    workflow: Workflow,
    scf_kgrid: Optional[List[int]] = None,
    *,
    material: Optional[Material] = None,
    unit_name: str = PW_SCF_UNIT_NAME,
    first_only: bool = False,
) -> Workflow:
    """
    `apply_kgrid_to_unit_context_by_name` of mat3ra.wode for the `pw_scf` unit by default.
    """
    return apply_kgrid_to_unit_context_by_name(workflow, scf_kgrid, unit_name, material=material, first_only=first_only)


def apply_planewave_cutoffs(
    workflow: Workflow, wavefunction: float, density: float, *, unit_name: str = PW_RELAX_UNIT_NAME
) -> Workflow:
    """
    `apply_planewave_cutoffs_to_unit_context_by_name` of mat3ra.wode for the `pw_relax` unit by default.
    """
    return apply_planewave_cutoffs_to_unit_context_by_name(workflow, wavefunction, density, unit_name)


def kgrid_from_density(material: Material, density: float, periodic_dims: tuple = (0, 1, 2)) -> List[int]:
    """
    `calculate_dimensions_from_density` of the mat3ra.wode PointsGridDataProvider holding the material.
    """
    return PointsGridDataProvider(material=material).calculate_dimensions_from_density(density, periodic_dims)


__all__ = [
    "FORTRAN_NUMBER_PATTERN",
    "apply_planewave_cutoffs",
    "apply_scf_kgrid",
    "kgrid_from_density",
    "patch_workflow_qe_input",
    "set_assignment_value",
]
