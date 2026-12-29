"""National healthcare, insurance, aviation and emergency systems.

All modules are deterministic domain services. They do not depend on audio,
terminal UI, or a graphical backend.
"""

from .healthcare import HealthcareDataError, build_national_healthcare_network
from .insurance import InsuranceDataError, calculate_insurance_claim, load_insurance_plans
from .aviation import AviationDataError, build_national_aviation_network
from .emergency import EmergencyDispatchError, dispatch_medical_emergency

__all__ = [
    "HealthcareDataError",
    "build_national_healthcare_network",
    "InsuranceDataError",
    "calculate_insurance_claim",
    "load_insurance_plans",
    "AviationDataError",
    "build_national_aviation_network",
    "EmergencyDispatchError",
    "dispatch_medical_emergency",
    "ClinicalSimulation",
    "ClinicalSimulationError",
]

from .clinical_simulation import ClinicalSimulation, ClinicalSimulationError
