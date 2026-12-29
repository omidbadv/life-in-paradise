from pathlib import Path
import pytest
from life_in_paradise.systems.clinical_simulation import ClinicalSimulation, ClinicalSimulationError
from life_in_paradise.systems.healthcare import build_national_healthcare_network
from life_in_paradise.systems.insurance import load_insurance_plans

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture
def clinic(tmp_path):
    network = build_national_healthcare_network(ROOT)
    return ClinicalSimulation(ROOT, network, load_insurance_plans(ROOT),
                              state_path=tmp_path / "save" / "clinical.json")

def register(clinic):
    return clinic.register_patient("player-1", "Alex", 30, next(iter(clinic.settlements)))

def test_patient_injury_and_persistent_medical_history(clinic):
    register(clinic)
    event = clinic.apply_injury("player-1", "severe", "Road accident", minute=90)
    assert event["health_points_after"] == 70
    restored = ClinicalSimulation(ROOT, build_national_healthcare_network(ROOT),
                                   load_insurance_plans(ROOT), state_path=clinic.state_path)
    assert restored.patient_status("player-1")["health_points"] == 70
    assert restored.patient_history("player-1")[0]["description"] == "Road accident"

def test_appointment_and_checkin_require_staff(clinic):
    register(clinic); facility = next(iter(clinic.facilities))
    clinic.set_staffing(facility, doctors=1, nurses=1, pharmacists=0)
    appointment = clinic.book_appointment("player-1", facility, 180, "Consultation")
    assert clinic.check_in(appointment["appointment_id"], minute=175)["status"] == "checked_in"

def test_admission_uses_bed_and_discharge_releases_it(clinic):
    register(clinic); hospital = next(iter(clinic.hospitals))
    clinic.set_staffing(hospital, doctors=1, nurses=2, pharmacists=1, bed_capacity=1)
    admission = clinic.admit_patient("player-1", hospital, "Fracture", minute=200)
    assert clinic.patient_status("player-1")["status"] == "hospitalized"
    assert admission["claim"]["service_code"] == "inpatient"
    assert clinic.patient_status("player-1")["annual_insurer_paid"] > 0
    with pytest.raises(ClinicalSimulationError, match="already admitted"):
        clinic.admit_patient("player-1", hospital, "Other", minute=201)
    clinic.discharge_patient("player-1", minute=1600)
    assert clinic.state["facilities"][hospital]["occupied_beds"] == 0
    assert clinic.state["admissions"][admission["admission_id"]]["status"] == "discharged"

def test_prescription_reduces_stock_and_updates_insurance(clinic):
    register(clinic); facility = next(iter(clinic.facilities))
    clinic.set_staffing(facility, doctors=1, nurses=1, pharmacists=1)
    item = clinic.dispense_medication("player-1", facility, "paracetamol", 3, minute=250)
    assert item["gross_cost"] == 24
    assert clinic.pharmacy_inventory(facility)["paracetamol"] == 97
    assert clinic.patient_status("player-1")["annual_insurer_paid"] > 0

def test_invalid_patient_injury_and_medicine_are_rejected(clinic):
    with pytest.raises(ClinicalSimulationError, match="Unknown patient"):
        clinic.patient_status("missing")
    register(clinic)
    with pytest.raises(ClinicalSimulationError, match="Unknown medicine"):
        clinic.dispense_medication("player-1", next(iter(clinic.facilities)), "magic-pill", 1, minute=0)
    with pytest.raises(ClinicalSimulationError, match="Unknown injury severity"):
        clinic.apply_injury("player-1", "extreme", "Test", minute=1)
