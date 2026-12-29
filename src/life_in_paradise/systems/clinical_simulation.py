"""Persistent patient, injury, appointment, inpatient and pharmacy simulation."""
from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Any

class ClinicalSimulationError(ValueError):
    """Invalid clinical simulation action or save data."""

FORMULARY = {
    "paracetamol": {"name": "Paracetamol", "price": 8},
    "ibuprofen": {"name": "Ibuprofen", "price": 10},
    "amoxicillin": {"name": "Amoxicillin", "price": 18},
    "salbutamol": {"name": "Salbutamol inhaler", "price": 22},
    "insulin": {"name": "Insulin", "price": 40},
    "oral_rehydration": {"name": "Oral rehydration salts", "price": 6},
}
INJURY_DAMAGE = {"minor": 5, "moderate": 15, "severe": 30, "critical": 55}

def _empty_state():
    return {"schema_version": 1, "next_id": 1, "patients": {}, "appointments": {},
            "admissions": {}, "encounters": [], "claims": [], "facilities": {},
            "pharmacy_inventory": {}, "prescriptions": []}

class ClinicalSimulation:
    """Save-backed clinical workflows; canonical world data remains read-only."""
    def __init__(self, repository_root: str | Path, healthcare: dict[str, Any],
                 insurance_plans: dict[str, dict[str, Any]], state_path: str | Path | None = None):
        self.repository_root = Path(repository_root).expanduser().resolve()
        self.state_path = Path(state_path) if state_path else self.repository_root / "saves" / "clinical_state.json"
        self.insurance_plans = insurance_plans
        self.facilities = {x["id"]: x for x in healthcare.get("facilities", [])}
        self.hospitals = {x["id"]: x for x in healthcare.get("hospitals", [])}
        self.settlements = {x["id"]: x for x in healthcare.get("settlements", [])}
        self.state = self._load()

    def _load(self):
        if not self.state_path.exists():
            return _empty_state()
        try:
            with self.state_path.open(encoding="utf-8") as stream:
                state = json.load(stream)
        except (OSError, json.JSONDecodeError) as exc:
            raise ClinicalSimulationError("Clinical save file is unreadable") from exc
        if not isinstance(state, dict) or state.get("schema_version") != 1:
            raise ClinicalSimulationError("Unsupported clinical save schema")
        for key, value in _empty_state().items():
            state.setdefault(key, value)
        return state

    def _save(self):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.state_path.with_suffix(self.state_path.suffix + ".tmp")
        try:
            with temp.open("w", encoding="utf-8") as stream:
                json.dump(self.state, stream, ensure_ascii=False, indent=2, sort_keys=True)
                stream.write("\n")
            os.replace(temp, self.state_path)
        except OSError as exc:
            temp.unlink(missing_ok=True)
            raise ClinicalSimulationError("Unable to persist clinical save data") from exc

    @staticmethod
    def _minute(value):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ClinicalSimulationError("Simulation minute must be a non-negative integer")
        return value

    def _patient(self, patient_id):
        try:
            return self.state["patients"][patient_id]
        except KeyError as exc:
            raise ClinicalSimulationError(f"Unknown patient: {patient_id}") from exc

    def _facility(self, facility_id):
        try:
            return self.facilities[facility_id]
        except KeyError as exc:
            raise ClinicalSimulationError(f"Unknown care facility: {facility_id}") from exc

    def _runtime(self, facility_id):
        if facility_id not in self.state["facilities"]:
            facility = self._facility(facility_id)
            beds = int(facility.get("beds", 0) or 0)
            self.state["facilities"][facility_id] = {
                "doctors": max(1, beds // 40) if beds else 1,
                "nurses": max(2, beds // 8) if beds else 2,
                "pharmacists": max(1, beds // 120) if beds else 1,
                "bed_capacity": beds, "occupied_beds": 0,
            }
        return self.state["facilities"][facility_id]

    def set_staffing(self, facility_id, *, doctors, nurses, pharmacists, bed_capacity=None):
        self._facility(facility_id)
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (doctors, nurses, pharmacists)):
            raise ClinicalSimulationError("Staff counts must be non-negative integers")
        runtime = self._runtime(facility_id)
        capacity = runtime["bed_capacity"] if bed_capacity is None else bed_capacity
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < runtime["occupied_beds"]:
            raise ClinicalSimulationError("Bed capacity cannot be below current occupancy")
        runtime.update(doctors=doctors, nurses=nurses, pharmacists=pharmacists, bed_capacity=capacity)
        self._save()
        return dict(runtime)

    def register_patient(self, patient_id, name, age_years, settlement_id,
                         insurance_plan_id="public_basic", *, minute=0):
        if not patient_id.strip() or not name.strip():
            raise ClinicalSimulationError("Patient ID and name are required")
        if patient_id in self.state["patients"]:
            raise ClinicalSimulationError(f"Patient already exists: {patient_id}")
        if isinstance(age_years, bool) or not isinstance(age_years, int) or not 0 <= age_years <= 120:
            raise ClinicalSimulationError("Age must be a whole number from 0 to 120")
        if settlement_id not in self.settlements:
            raise ClinicalSimulationError(f"Unknown settlement: {settlement_id}")
        if insurance_plan_id not in self.insurance_plans:
            raise ClinicalSimulationError(f"Unknown insurance plan: {insurance_plan_id}")
        patient = {"patient_id": patient_id, "name": name.strip(), "age_years": age_years,
                   "settlement_id": settlement_id, "insurance_plan_id": insurance_plan_id,
                   "health_points": 100, "status": "well", "active_admission_id": None,
                   "created_minute": self._minute(minute), "annual_insurer_paid": 0.0,
                   "annual_deductible_paid": 0.0, "medical_history": []}
        self.state["patients"][patient_id] = patient
        self._save()
        return dict(patient)

    def patient_status(self, patient_id):
        patient = dict(self._patient(patient_id))
        patient["medical_history"] = list(patient["medical_history"])
        return patient

    def patient_history(self, patient_id):
        self._patient(patient_id)
        return ([dict(x) for x in self.state["encounters"] if x["patient_id"] == patient_id]
                + [dict(x) for x in self.state["prescriptions"] if x["patient_id"] == patient_id])

    def apply_injury(self, patient_id, severity, description, *, minute):
        patient = self._patient(patient_id)
        if severity not in INJURY_DAMAGE:
            raise ClinicalSimulationError(f"Unknown injury severity: {severity}")
        if not description.strip():
            raise ClinicalSimulationError("Injury description is required")
        damage = INJURY_DAMAGE[severity]
        patient["health_points"] = max(0, patient["health_points"] - damage)
        patient["status"] = "critical" if patient["health_points"] == 0 or severity == "critical" else "injured"
        event = {"patient_id": patient_id, "event_type": "injury", "minute": self._minute(minute),
                 "severity": severity, "description": description.strip(),
                 "health_change": -damage, "health_points_after": patient["health_points"]}
        patient["medical_history"].append(event)
        self.state["encounters"].append(dict(event))
        self._save()
        return dict(event)

    def book_appointment(self, patient_id, facility_id, appointment_minute, reason):
        self._patient(patient_id); self._facility(facility_id)
        when = self._minute(appointment_minute)
        if not reason.strip():
            raise ClinicalSimulationError("Appointment reason is required")
        staff = self._runtime(facility_id)
        if staff["doctors"] < 1 or staff["nurses"] < 1:
            raise ClinicalSimulationError("Facility has no available clinical team")
        day = when // 1440
        booked = sum(1 for x in self.state["appointments"].values()
                     if x["facility_id"] == facility_id and x["appointment_minute"] // 1440 == day
                     and x["status"] in {"scheduled", "checked_in"})
        if booked >= staff["doctors"] * 8:
            raise ClinicalSimulationError("No appointment capacity remains on that day")
        appointment_id = f"appointment-{self.state['next_id']:06d}"
        self.state["next_id"] += 1
        item = {"appointment_id": appointment_id, "patient_id": patient_id,
                "facility_id": facility_id, "appointment_minute": when,
                "reason": reason.strip(), "status": "scheduled"}
        self.state["appointments"][appointment_id] = item
        self._save()
        return dict(item)

    def check_in(self, appointment_id, *, minute):
        when = self._minute(minute)
        try:
            item = self.state["appointments"][appointment_id]
        except KeyError as exc:
            raise ClinicalSimulationError(f"Unknown appointment: {appointment_id}") from exc
        if item["status"] != "scheduled":
            raise ClinicalSimulationError("Appointment is not awaiting check-in")
        if self._runtime(item["facility_id"])["nurses"] < 1:
            raise ClinicalSimulationError("No nurse is available for check-in")
        item.update(status="checked_in", checked_in_minute=when)
        self._save()
        return dict(item)

    def _claim(self, patient, service, gross_cost):
        from life_in_paradise.systems.insurance import calculate_insurance_claim
        claim = calculate_insurance_claim(
            self.insurance_plans[patient["insurance_plan_id"]], service, gross_cost,
            annual_paid_so_far=patient["annual_insurer_paid"],
            annual_deductible_paid_so_far=patient["annual_deductible_paid"])
        patient["annual_insurer_paid"] += float(claim["insurer_payment"])
        patient["annual_deductible_paid"] += float(claim["deductible_applied"])
        return claim

    def record_visit(self, patient_id, facility_id, diagnosis, *, minute, gross_cost=100.0):
        patient = self._patient(patient_id); self._facility(facility_id)
        if not diagnosis.strip() or gross_cost < 0:
            raise ClinicalSimulationError("A diagnosis and non-negative visit cost are required")
        if self._runtime(facility_id)["doctors"] < 1:
            raise ClinicalSimulationError("No doctor is available at this facility")
        when = self._minute(minute)
        claim = self._claim(patient, "primary_care", float(gross_cost))
        event = {"patient_id": patient_id, "event_type": "clinical_visit", "minute": when,
                 "facility_id": facility_id, "diagnosis": diagnosis.strip(), "claim": claim}
        patient["medical_history"].append(event); self.state["encounters"].append(dict(event))
        self.state["claims"].append({"patient_id": patient_id, "minute": when, **claim})
        self._save()
        return dict(event)

    def admit_patient(self, patient_id, hospital_id, diagnosis, *, minute, estimated_days=1):
        patient = self._patient(patient_id)
        if patient["active_admission_id"]:
            raise ClinicalSimulationError("Patient is already admitted")
        if hospital_id not in self.hospitals:
            raise ClinicalSimulationError(f"Unknown hospital: {hospital_id}")
        if isinstance(estimated_days, bool) or not isinstance(estimated_days, int) or estimated_days < 1:
            raise ClinicalSimulationError("Estimated stay must be at least one whole day")
        if not diagnosis.strip():
            raise ClinicalSimulationError("Admission diagnosis is required")
        when = self._minute(minute); staff = self._runtime(hospital_id)
        if staff["occupied_beds"] >= staff["bed_capacity"]:
            raise ClinicalSimulationError("No inpatient bed is available")
        if staff["doctors"] < 1 or staff["nurses"] < 1:
            raise ClinicalSimulationError("Hospital cannot admit without doctors and nurses")
        admission_id = f"admission-{self.state['next_id']:06d}"; self.state["next_id"] += 1
        claim = self._claim(patient, "inpatient", float(estimated_days * 450))
        admission = {"admission_id": admission_id, "patient_id": patient_id,
                     "hospital_id": hospital_id, "diagnosis": diagnosis.strip(),
                     "admitted_minute": when, "estimated_days": estimated_days,
                     "claim": claim, "status": "admitted"}
        self.state["claims"].append({"patient_id": patient_id, "minute": when, **claim})
        staff["occupied_beds"] += 1
        patient["active_admission_id"] = admission_id; patient["status"] = "hospitalized"
        patient["medical_history"].append({"event_type": "hospital_admission", "minute": when,
                                           "hospital_id": hospital_id, "diagnosis": diagnosis.strip()})
        self.state["admissions"][admission_id] = admission; self._save()
        return dict(admission)

    def discharge_patient(self, patient_id, *, minute):
        patient = self._patient(patient_id); admission_id = patient["active_admission_id"]
        if not admission_id:
            raise ClinicalSimulationError("Patient has no active admission")
        when = self._minute(minute); admission = self.state["admissions"][admission_id]
        staff = self._runtime(admission["hospital_id"])
        staff["occupied_beds"] = max(0, staff["occupied_beds"] - 1)
        admission.update(status="discharged", discharged_minute=when)
        patient["active_admission_id"] = None
        patient["health_points"] = min(100, patient["health_points"] + 15)
        patient["status"] = "recovering" if patient["health_points"] < 100 else "well"
        event = {"patient_id": patient_id, "event_type": "hospital_discharge", "minute": when,
                 "hospital_id": admission["hospital_id"], "health_points_after": patient["health_points"]}
        patient["medical_history"].append(event); self.state["encounters"].append(event)
        self._save()
        return dict(admission)

    def dispense_medication(self, patient_id, facility_id, medicine_code, quantity, *, minute):
        patient = self._patient(patient_id); self._facility(facility_id)
        if medicine_code not in FORMULARY:
            raise ClinicalSimulationError(f"Unknown medicine: {medicine_code}")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            raise ClinicalSimulationError("Medicine quantity must be a positive whole number")
        if self._runtime(facility_id)["pharmacists"] < 1:
            raise ClinicalSimulationError("No pharmacist is available at this facility")
        when = self._minute(minute)
        stock = self.state["pharmacy_inventory"].setdefault(facility_id, {key: 100 for key in FORMULARY})
        if stock.get(medicine_code, 0) < quantity:
            raise ClinicalSimulationError("Insufficient pharmacy stock")
        gross = float(FORMULARY[medicine_code]["price"] * quantity)
        claim = self._claim(patient, "prescription", gross)
        stock[medicine_code] -= quantity
        item = {"patient_id": patient_id, "facility_id": facility_id, "medicine_code": medicine_code,
                "medicine_name": FORMULARY[medicine_code]["name"], "quantity": quantity,
                "minute": when, "gross_cost": gross, "claim": claim}
        self.state["prescriptions"].append(item); self.state["claims"].append(
            {"patient_id": patient_id, "minute": when, **claim})
        patient["medical_history"].append({"event_type": "medication_dispensed", **item})
        self._save()
        return dict(item)

    def pharmacy_inventory(self, facility_id):
        self._facility(facility_id)
        if self._runtime(facility_id)["pharmacists"] < 1:
            raise ClinicalSimulationError("No pharmacist is assigned to this facility")
        stock = self.state["pharmacy_inventory"].setdefault(facility_id, {key: 100 for key in FORMULARY})
        self._save()
        return dict(stock)

    def restock_pharmacy(self, facility_id, medicine_code, quantity):
        self._facility(facility_id)
        if medicine_code not in FORMULARY:
            raise ClinicalSimulationError(f"Unknown medicine: {medicine_code}")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            raise ClinicalSimulationError("Restock quantity must be a positive whole number")
        stock = self.state["pharmacy_inventory"].setdefault(facility_id, {key: 100 for key in FORMULARY})
        stock[medicine_code] = stock.get(medicine_code, 0) + quantity
        self._save()
        return stock[medicine_code]
