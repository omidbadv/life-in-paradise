"""Section H: Realistic, Fully Interconnected Sample School Builder."""

from __future__ import annotations

from decimal import Decimal

from .curriculum import (
    Assignment,
    AssignmentType,
    BellPeriod,
    EducationTrack,
    GradeRecord,
    InstructionalResource,
    SchoolClass,
    Subject,
    Textbook,
    TimetableSlot,
)
from .facilities import Facility, FacilityType, FaultPriority, MaintenanceTask
from .guidance import GuidanceSession
from .i18n import BilingualText
from .infrastructure import (
    AcademicCalendar,
    AcademicHoliday,
    AcademicSemester,
    BudgetAllocation,
    EducationDistrict,
    EducationOffice,
    EducationRegulation,
    HolidayType,
    InspectionReport,
    OfficeLevel,
)
from .schools import School, SchoolType
from .staff import (
    InServiceCourse,
    LeaveRequest,
    PerformanceEvaluation,
    StaffMember,
    StaffRelationship,
    StaffRole,
    TeachersCouncilMeeting,
    TeacherStudentInteraction,
)
from .students import (
    AcademicCompetition,
    AttendanceStatus,
    CommunicationLogEntry,
    CounselingRecord,
    ExtracurricularClub,
    FamilyLink,
    SchoolEvent,
    Student,
    StudentElection,
    TranscriptEntry,
)
from .system import EducationSystem


def create_sample_school() -> EducationSystem:
    """Create a complete interconnected EducationSystem centered on Paradise Province."""
    system = EducationSystem()

    # ------------------------------------------------------------------
    # A. National Education Infrastructure
    # ------------------------------------------------------------------
    calendar = AcademicCalendar(
        academic_year="2026-2027",
        semesters=[
            AcademicSemester(
                number=1,
                name=BilingualText(en="First Semester", fa="نیم‌سال اول"),
                start_date="2026-09-23",
                end_date="2027-01-20",
            ),
            AcademicSemester(
                number=2,
                name=BilingualText(en="Second Semester", fa="نیم‌سال دوم"),
                start_date="2027-02-01",
                end_date="2027-06-21",
            ),
        ],
        holidays=[
            AcademicHoliday(
                id="hol_01",
                name=BilingualText(en="Founders Day", fa="روز بنیان‌گذاران"),
                date_str="2026-10-15",
                holiday_type=HolidayType.OFFICIAL,
            ),
            AcademicHoliday(
                id="hol_02",
                name=BilingualText(en="Winter Educational Break", fa="تعطیلات آموزشی زمستان"),
                date_str="2027-01-25",
                holiday_type=HolidayType.EDUCATIONAL,
            ),
        ],
        weekend_weekdays=[3, 4],
    )
    system.infrastructure.calendar = calendar

    prov_office = EducationOffice(
        id="off_paradise_prov",
        name=BilingualText(en="Paradise Province Education Office", fa="اداره کل آموزش و پرورش استان پردیس"),
        level=OfficeLevel.PROVINCIAL,
        region_code="PRV-PARADISE",
    )
    mun_office = EducationOffice(
        id="off_paradise_mun",
        name=BilingualText(en="Paradise City Education Office", fa="اداره آموزش و پرورش شهر پردیس"),
        level=OfficeLevel.MUNICIPAL,
        region_code="MUN-PARADISE-01",
        parent_office_id=prov_office.id,
    )
    system.infrastructure.add_office(prov_office)
    system.infrastructure.add_office(mun_office)

    district_1 = EducationDistrict(
        id="dist_01",
        name=BilingualText(en="Paradise District 1", fa="منطقه ۱ پردیس"),
        office_id=mun_office.id,
        max_schools=25,
        student_capacity=12000,
        annual_budget=Decimal("1500000.00"),
    )
    district_2 = EducationDistrict(
        id="dist_02",
        name=BilingualText(en="Paradise District 2", fa="منطقه ۲ پردیس"),
        office_id=mun_office.id,
        max_schools=20,
        student_capacity=9000,
        annual_budget=Decimal("1100000.00"),
    )
    system.infrastructure.add_district(district_1)
    system.infrastructure.add_district(district_2)

    system.infrastructure.add_regulation(
        EducationRegulation(
            id="reg_01",
            code="EDU-REG-101",
            title=BilingualText(en="Attendance & Punctuality Policy", fa="آیین‌نامه حضور و غیاب و انضباط"),
            category="attendance",
            summary=BilingualText(
                en="Students must attend at least 85% of scheduled sessions per semester.",
                fa="دانش‌آموزان باید حداقل در ۸۵ درصد جلسات هر نیم‌سال حضور داشته باشند.",
            ),
            effective_date="2026-09-01",
        )
    )
    system.infrastructure.add_budget(
        BudgetAllocation(
            id="bud_01",
            fiscal_year="2026-2027",
            category="instructional_operations",
            allocated_amount=Decimal("250000.00"),
            spent_amount=Decimal("42000.00"),
        )
    )

    # ------------------------------------------------------------------
    # B. Schools (Primary showcase + secondary school for transfers)
    # ------------------------------------------------------------------
    paradise_school = School(
        id="sch_paradise_01",
        name=BilingualText(en="Paradise High School & Conservatory", fa="دبیرستان و هنرستان پردیس"),
        school_type=SchoolType.THEORETICAL_HIGH_SCHOOL,
        secondary_types=[SchoolType.PUBLIC_SCHOOL, SchoolType.TECHNICAL_CONSERVATORY],
        district_id=district_1.id,
        address=BilingualText(en="12 Knowledge Blvd, Paradise City", fa="بلوار دانش، پلاک ۱۲، شهر پردیس"),
        capacity=120,
        classroom_count=12,
        tuition_fee=Decimal("0.00"),
        annual_operating_cost=Decimal("180000.00"),
        operating_hours="07:30-14:00",
        active=True,
    )
    horizon_school = School(
        id="sch_horizon_02",
        name=BilingualText(en="Horizon Theoretical High School", fa="دبیرستان نظری افق"),
        school_type=SchoolType.THEORETICAL_HIGH_SCHOOL,
        secondary_types=[SchoolType.PRIVATE_SCHOOL],
        district_id=district_2.id,
        address=BilingualText(en="48 Cedar Ave, Paradise City", fa="خیابان سرو، پلاک ۴۸، شهر پردیس"),
        capacity=80,
        classroom_count=8,
        tuition_fee=Decimal("3200.00"),
        annual_operating_cost=Decimal("210000.00"),
        operating_hours="08:00-14:30",
        active=True,
    )
    system.schools.register(paradise_school)
    system.schools.register(horizon_school)
    district_1.register_school(paradise_school.id)
    district_2.register_school(horizon_school.id)

    insp = InspectionReport(
        id="insp_01",
        school_id=paradise_school.id,
        inspector_name="Dr. Mina Rahimi",
        inspection_date="2026-11-10",
        academic_score=Decimal("91.50"),
        facilities_score=Decimal("87.00"),
        safety_score=Decimal("94.00"),
        findings="Strong STEM lab outcomes and active student council.",
        recommendations=["Upgrade projector lamp in Physics Lab."],
    )
    system.infrastructure.record_inspection(insp)
    acc = system.infrastructure.evaluate_accreditation(
        record_id="acc_01",
        school_id=paradise_school.id,
        score=insp.overall_score,
        evaluated_date="2026-11-15",
        valid_until="2028-11-15",
        evaluator_office_id=prov_office.id,
    )
    paradise_school.accreditation_id = acc.id

    # ------------------------------------------------------------------
    # C. School Buildings & Facilities (all 15 facility types)
    # ------------------------------------------------------------------
    facility_defs = [
        ("fac_classrooms", FacilityType.CLASSROOMS_BUILDING, "Classrooms Building", "ساختمان کلاس‌ها", 180, 12),
        ("fac_principal", FacilityType.PRINCIPAL_OFFICE, "Principal Office", "دفتر مدیریت", 6, 1),
        ("fac_vp", FacilityType.VICE_PRINCIPAL_OFFICE, "Vice Principal Office", "دفتر معاونت", 8, 1),
        ("fac_teachers", FacilityType.TEACHERS_ROOM, "Teachers Room", "اتاق معلمان", 25, 1),
        ("fac_library", FacilityType.LIBRARY, "Central Library", "کتابخانه مرکزی", 40, 1),
        ("fac_lab", FacilityType.LABORATORY, "Physics & Chemistry Lab", "آزمایشگاه فیزیک و شیمی", 28, 2),
        ("fac_workshop", FacilityType.TECHNICAL_WORKSHOP, "IT & Robotics Workshop", "کارگاه فناوری اطلاعات و رباتیک", 24, 1),
        ("fac_auditorium", FacilityType.AUDITORIUM, "Assembly Hall", "سالن اجتماعات", 200, 1),
        ("fac_courtyard", FacilityType.COURTYARD, "Main Courtyard", "حیاط اصلی", 250, 1),
        ("fac_gym", FacilityType.GYMNASIUM, "Sports Hall", "سالن ورزشی", 80, 1),
        ("fac_cafeteria", FacilityType.CAFETERIA, "School Cafeteria", "بوفه و سالن غذاخوری", 60, 1),
        ("fac_prayer", FacilityType.CULTURAL_PRAYER_SPACE, "Cultural & Prayer Space", "نمازخانه و فضای فرهنگی", 90, 1),
        ("fac_counseling", FacilityType.COUNSELING_ROOM, "Counseling Room", "اتاق مشاوره", 4, 1),
        ("fac_storage", FacilityType.EQUIPMENT_STORAGE, "Equipment Storage", "انبار تجهیزات", 5, 1),
        ("fac_restrooms", FacilityType.PUBLIC_RESTROOMS, "Public Restrooms", "سرویس‌های بهداشتی", 16, 4),
    ]
    for fid, ftype, en_name, fa_name, cap, rooms in facility_defs:
        fac = Facility(
            id=fid,
            school_id=paradise_school.id,
            facility_type=ftype,
            name=BilingualText(en=en_name, fa=fa_name),
            capacity=cap,
            room_count=rooms,
        )
        system.facilities.add_facility(fac)
        paradise_school.facility_ids.append(fid)

    system.facilities.facilities["fac_lab"].equipment.extend(["Optical Bench", "Projector-L1", "Safety Hood"])
    system.facilities.facilities["fac_workshop"].equipment.extend(["Workstation PCs x20", "Soldering Stations x6"])

    # ------------------------------------------------------------------
    # F. Staff (Principal, VP, Counselor, Librarian, Lab Tech, Admin, Custodial, Teachers)
    # ------------------------------------------------------------------
    staff_members = [
        StaffMember(
            id="stf_principal",
            full_name="Karim Azadi",
            role=StaffRole.PRINCIPAL,
            title="School Principal",
            school_id=paradise_school.id,
            education_degree="MSc Educational Leadership",
            years_experience=18,
            salary=Decimal("4200.00"),
            working_hours_per_week=40,
            shift="full_day",
        ),
        StaffMember(
            id="stf_vp",
            full_name="Nadia Shirazi",
            role=StaffRole.VICE_PRINCIPAL,
            title="Academic Vice Principal",
            school_id=paradise_school.id,
            education_degree="MSc Curriculum Studies",
            years_experience=12,
            salary=Decimal("3500.00"),
            working_hours_per_week=36,
            shift="morning",
        ),
        StaffMember(
            id="stf_math",
            full_name="Reza Moradi",
            role=StaffRole.TEACHER,
            title="Senior Mathematics Teacher",
            school_id=paradise_school.id,
            education_degree="MSc Applied Mathematics",
            years_experience=10,
            salary=Decimal("2950.00"),
            working_hours_per_week=24,
            shift="morning",
            subject_specializations=["sub_math_10", "sub_calc_11"],
            weekly_schedule={"Saturday": ["P1 cls_10a"], "Monday": ["P2 cls_10a"]},
        ),
        StaffMember(
            id="stf_phys",
            full_name="Leila Farhadi",
            role=StaffRole.TEACHER,
            title="Physics Teacher",
            school_id=paradise_school.id,
            education_degree="BSc Physics",
            years_experience=7,
            salary=Decimal("2700.00"),
            working_hours_per_week=24,
            shift="morning",
            subject_specializations=["sub_phys_10"],
            weekly_schedule={"Sunday": ["P1 cls_10a"], "Tuesday": ["P2 cls_10a"]},
        ),
        StaffMember(
            id="stf_it",
            full_name="Sina Bahrami",
            role=StaffRole.TEACHER,
            title="IT & Programming Instructor",
            school_id=paradise_school.id,
            education_degree="BSc Computer Engineering",
            years_experience=6,
            salary=Decimal("2800.00"),
            working_hours_per_week=24,
            shift="morning",
            subject_specializations=["sub_it_10"],
            weekly_schedule={"Wednesday": ["P1 cls_10a"]},
        ),
        StaffMember(
            id="stf_counselor",
            full_name="Maryam Jafari",
            role=StaffRole.COUNSELOR,
            title="Lead Academic Counselor",
            school_id=paradise_school.id,
            education_degree="MSc School Counseling",
            years_experience=9,
            salary=Decimal("3000.00"),
            working_hours_per_week=30,
            shift="morning",
        ),
        StaffMember(
            id="stf_librarian",
            full_name="Hassan Tavakoli",
            role=StaffRole.LIBRARIAN,
            title="Head Librarian",
            school_id=paradise_school.id,
            education_degree="BA Library Science",
            years_experience=11,
            salary=Decimal("2200.00"),
            working_hours_per_week=32,
            shift="full_day",
        ),
        StaffMember(
            id="stf_labtech",
            full_name="Parisa Nouri",
            role=StaffRole.LAB_TECHNICIAN,
            title="Laboratory Technician",
            school_id=paradise_school.id,
            education_degree="BSc Chemistry",
            years_experience=5,
            salary=Decimal("2150.00"),
            working_hours_per_week=30,
            shift="morning",
        ),
        StaffMember(
            id="stf_admin",
            full_name="Behzad Karimi",
            role=StaffRole.ADMIN_STAFF,
            title="Administrative Officer",
            school_id=paradise_school.id,
            education_degree="BA Public Administration",
            years_experience=8,
            salary=Decimal("2300.00"),
            working_hours_per_week=40,
            shift="full_day",
        ),
        StaffMember(
            id="stf_custodian",
            full_name="Majid Ahmadi",
            role=StaffRole.CUSTODIAL_STAFF,
            title="Facilities Caretaker",
            school_id=paradise_school.id,
            education_degree="High School Diploma",
            years_experience=14,
            salary=Decimal("1850.00"),
            working_hours_per_week=40,
            shift="full_day",
        ),
    ]
    for member in staff_members:
        system.staff.hire(member)
        paradise_school.add_staff_id(member.id)
    paradise_school.principal_id = "stf_principal"
    paradise_school.vice_principal_ids.append("stf_vp")

    # Cleaning log, maintenance task, and open fault ticket linked to real staff
    system.facilities.log_cleaning(
        log_id="cln_01",
        facility_id="fac_classrooms",
        staff_id="stf_custodian",
        cleaned_date="2026-12-28",
        checklist_passed=True,
        notes="All 12 classrooms sanitized.",
    )
    system.facilities.schedule_maintenance(
        MaintenanceTask(
            id="mnt_01",
            school_id=paradise_school.id,
            facility_id="fac_gym",
            title=BilingualText(en="HVAC Filter Inspection", fa="بازرسی فیلتر تهویه سالن ورزشی"),
            scheduled_date="2027-01-10",
            frequency_days=30,
            assigned_staff_id="stf_custodian",
        )
    )
    system.facilities.open_fault_ticket(
        ticket_id="tkt_01",
        facility_id="fac_lab",
        equipment_name="Projector-L1",
        description="Dim lamp brightness during lab demonstrations.",
        reported_by_id="stf_phys",
        reported_date="2026-12-27",
        priority=FaultPriority.MEDIUM,
    )

    # Staff records: training, evaluation, leave request, council meeting, relationships
    system.staff.add_training_course(
        "stf_math",
        InServiceCourse(
            id="crs_01",
            title="Accessible STEM Instruction",
            hours=16,
            completed_date="2026-10-05",
            provider="Paradise Provincial Training Center",
        ),
    )
    system.staff.record_evaluation(
        PerformanceEvaluation(
            id="ev_01",
            staff_id="stf_math",
            evaluator_id="stf_principal",
            eval_date="2026-11-20",
            score=Decimal("94.00"),
            strengths="Clear pacing and strong exam preparation.",
            areas_for_improvement="Expand group project rubrics.",
        )
    )
    system.staff.submit_leave_request(
        LeaveRequest(
            id="lv_01",
            staff_id="stf_phys",
            start_date="2027-01-05",
            end_date="2027-01-06",
            reason="Attending regional physics educators symposium.",
        )
    )
    system.staff.council_meetings.append(
        TeachersCouncilMeeting(
            id="mtg_01",
            school_id=paradise_school.id,
            meeting_date="2026-12-15",
            agenda="Semester 1 final exam schedule and lab safety review.",
            attendee_staff_ids=["stf_principal", "stf_vp", "stf_math", "stf_phys", "stf_it"],
            decisions=["Final exams start 2027-01-10.", "Replace Projector-L1 lamp before mid-January."],
        )
    )
    system.staff.relationships.append(
        StaffRelationship(
            staff_id="stf_math",
            other_staff_id="stf_phys",
            relationship_type="collaborator",
            notes="Co-organizing the annual Science Olympiad team.",
        )
    )

    # ------------------------------------------------------------------
    # D. Curriculum, Bell Schedule, Textbooks, Classes, Assignments & Grades
    # ------------------------------------------------------------------
    system.curriculum.bell_schedule = [
        BellPeriod(1, "07:45", "09:15", BilingualText(en="Period 1", fa="زنگ اول"), is_recess=False),
        BellPeriod(2, "09:15", "09:35", BilingualText(en="Morning Recess", fa="زنگ تفریح اول"), is_recess=True),
        BellPeriod(3, "09:35", "11:05", BilingualText(en="Period 2", fa="زنگ دوم"), is_recess=False),
        BellPeriod(4, "11:05", "11:25", BilingualText(en="Second Recess", fa="زنگ تفریح دوم"), is_recess=True),
        BellPeriod(5, "11:25", "12:55", BilingualText(en="Period 3", fa="زنگ سوم"), is_recess=False),
    ]

    subjects = [
        Subject(
            id="sub_math_10",
            code="MATH-101",
            name=BilingualText(en="Mathematics 10", fa="ریاضی دهم"),
            grade_level=10,
            track=EducationTrack.MATH_PHYSICS,
            credits=Decimal("4.00"),
            weekly_hours=4,
        ),
        Subject(
            id="sub_phys_10",
            code="PHYS-101",
            name=BilingualText(en="Physics 10", fa="فیزیک دهم"),
            grade_level=10,
            track=EducationTrack.MATH_PHYSICS,
            credits=Decimal("3.00"),
            weekly_hours=3,
        ),
        Subject(
            id="sub_it_10",
            code="IT-101",
            name=BilingualText(en="Foundations of Computing", fa="مبانی فناوری اطلاعات"),
            grade_level=10,
            track=EducationTrack.TECHNICAL_IT,
            credits=Decimal("2.00"),
            weekly_hours=2,
        ),
        Subject(
            id="sub_calc_11",
            code="MATH-201",
            name=BilingualText(en="Calculus 11", fa="حسابان یازدهم"),
            grade_level=11,
            track=EducationTrack.MATH_PHYSICS,
            credits=Decimal("4.00"),
            weekly_hours=4,
            prerequisite_subject_ids=["sub_math_10"],
        ),
    ]
    for s in subjects:
        system.curriculum.add_subject(s)

    system.curriculum.add_textbook(
        Textbook(
            id="tb_math_10",
            title=BilingualText(en="Foundations of Algebra & Geometry", fa="مبانی جبر و هندسه"),
            subject_id="sub_math_10",
            grade_level=10,
            author="Prof. D. Kavian",
            publisher="Paradise Academic Press",
            edition="3rd Edition (2026)",
            price=Decimal("18.50"),
        )
    )
    system.curriculum.add_resource(
        InstructionalResource(
            id="res_phys_kit",
            title=BilingualText(en="Mechanics Lab Kit", fa="مجموعه آزمایش مکانیک"),
            subject_id="sub_phys_10",
            resource_type="lab_kit",
            description="Inclined planes, spring scales, and timer gates.",
        )
    )

    cls_10a = SchoolClass(
        id="cls_10a",
        school_id=paradise_school.id,
        name=BilingualText(en="Grade 10-A Math & Physics", fa="دهم الف - ریاضی و فیزیک"),
        grade_level=10,
        track=EducationTrack.MATH_PHYSICS,
        capacity=25,
        homeroom_teacher_id="stf_math",
        subject_teacher_map={
            "sub_math_10": "stf_math",
            "sub_phys_10": "stf_phys",
            "sub_it_10": "stf_it",
        },
        timetable=[
            TimetableSlot("Saturday", 1, "sub_math_10", "stf_math", "fac_classrooms"),
            TimetableSlot("Sunday", 1, "sub_phys_10", "stf_phys", "fac_lab"),
            TimetableSlot("Monday", 2, "sub_math_10", "stf_math", "fac_classrooms"),
            TimetableSlot("Tuesday", 2, "sub_phys_10", "stf_phys", "fac_lab"),
            TimetableSlot("Wednesday", 1, "sub_it_10", "stf_it", "fac_workshop"),
        ],
    )
    cls_horizon_10 = SchoolClass(
        id="cls_horizon_10",
        school_id=horizon_school.id,
        name=BilingualText(en="Grade 10 Horizon Math", fa="دهم ریاضی افق"),
        grade_level=10,
        track=EducationTrack.MATH_PHYSICS,
        capacity=20,
    )
    system.curriculum.add_class(cls_10a)
    system.curriculum.add_class(cls_horizon_10)
    paradise_school.class_ids.append(cls_10a.id)
    horizon_school.class_ids.append(cls_horizon_10.id)

    assignments = [
        Assignment(
            id="asg_math_hw",
            class_id="cls_10a",
            subject_id="sub_math_10",
            title=BilingualText(en="Functions Homework Set", fa="تکلیف توابع"),
            assignment_type=AssignmentType.HOMEWORK,
            max_score=Decimal("20.00"),
            weight=Decimal("0.30"),
            due_date="2026-11-12",
            assigned_by_staff_id="stf_math",
        ),
        Assignment(
            id="asg_math_final",
            class_id="cls_10a",
            subject_id="sub_math_10",
            title=BilingualText(en="Mathematics 10 Final Exam", fa="امتحان نهایی ریاضی دهم"),
            assignment_type=AssignmentType.FINAL_EXAM,
            max_score=Decimal("20.00"),
            weight=Decimal("0.70"),
            due_date="2027-01-12",
            assigned_by_staff_id="stf_math",
        ),
        Assignment(
            id="asg_phys_quiz",
            class_id="cls_10a",
            subject_id="sub_phys_10",
            title=BilingualText(en="Kinematics Quiz", fa="آزمون کوتاه حرکت‌شناسی"),
            assignment_type=AssignmentType.QUIZ,
            max_score=Decimal("20.00"),
            weight=Decimal("1.00"),
            due_date="2026-12-01",
            assigned_by_staff_id="stf_phys",
        ),
        Assignment(
            id="asg_it_proj",
            class_id="cls_10a",
            subject_id="sub_it_10",
            title=BilingualText(en="CLI Accessibility Project", fa="پروژه دسترس‌پذیری خط فرمان"),
            assignment_type=AssignmentType.PROJECT,
            max_score=Decimal("20.00"),
            weight=Decimal("1.00"),
            due_date="2026-12-20",
            assigned_by_staff_id="stf_it",
        ),
    ]
    for a in assignments:
        system.curriculum.add_assignment(a)

    # ------------------------------------------------------------------
    # E. Students (sighted by default: is_blind=False) & School Life
    # ------------------------------------------------------------------
    sample_students = [
        Student(
            id="stu_01",
            full_name="Arash Kazemi",
            age=16,
            grade_level=10,
            school_id=paradise_school.id,
            track=EducationTrack.MATH_PHYSICS,
            is_blind=False,
            educational_interests=["algorithms", "robotics", "physics"],
            academic_aptitudes={
                "math": Decimal("92.00"),
                "logic": Decimal("90.00"),
                "physics": Decimal("88.00"),
                "technology": Decimal("91.00"),
                "practical": Decimal("82.00"),
            },
            friend_ids=["stu_02", "stu_03"],
            family_links=[
                FamilyLink("Farhad Kazemi", "father", "555-0101", is_primary=True),
                FamilyLink("Shirin Kazemi", "mother", "555-0102", is_primary=False),
            ],
        ),
        Student(
            id="stu_02",
            full_name="Sara Mohammadi",
            age=16,
            grade_level=10,
            school_id=paradise_school.id,
            track=EducationTrack.MATH_PHYSICS,
            is_blind=False,
            educational_interests=["astrophysics", "mathematics"],
            academic_aptitudes={"math": Decimal("95.00"), "physics": Decimal("91.00"), "logic": Decimal("93.00")},
            friend_ids=["stu_01"],
            family_links=[FamilyLink("Mitra Mohammadi", "mother", "555-0103", is_primary=True)],
        ),
        Student(
            id="stu_03",
            full_name="Darius Hosseini",
            age=16,
            grade_level=10,
            school_id=paradise_school.id,
            track=EducationTrack.MATH_PHYSICS,
            is_blind=False,
            educational_interests=["software engineering", "music"],
            academic_aptitudes={"technology": Decimal("89.00"), "creativity": Decimal("84.00"), "practical": Decimal("86.00")},
            friend_ids=["stu_01"],
            family_links=[FamilyLink("Kamran Hosseini", "father", "555-0104", is_primary=True)],
        ),
    ]
    for st in sample_students:
        system.students.add_student(st)
        system.enroll_student_in_class(st.id, paradise_school.id, cls_10a.id)

    # Record grades for Arash Kazemi (stu_01) and archive report card
    grade_entries = [
        GradeRecord("grd_01", "stu_01", paradise_school.id, "cls_10a", "sub_math_10", "2026-2027", 1, Decimal("18.00"), Decimal("20.00"), Decimal("0.30"), "stf_math", "2026-11-14", "asg_math_hw"),
        GradeRecord("grd_02", "stu_01", paradise_school.id, "cls_10a", "sub_math_10", "2026-2027", 1, Decimal("19.00"), Decimal("20.00"), Decimal("0.70"), "stf_math", "2027-01-13", "asg_math_final"),
        GradeRecord("grd_03", "stu_01", paradise_school.id, "cls_10a", "sub_phys_10", "2026-2027", 1, Decimal("17.50"), Decimal("20.00"), Decimal("1.00"), "stf_phys", "2026-12-03", "asg_phys_quiz"),
        GradeRecord("grd_04", "stu_01", paradise_school.id, "cls_10a", "sub_it_10", "2026-2027", 1, Decimal("19.50"), Decimal("20.00"), Decimal("1.00"), "stf_it", "2026-12-22", "asg_it_proj"),
    ]
    for g in grade_entries:
        system.curriculum.record_grade(g)
    system.generate_and_archive_report_card("stu_01", "2026-2027", 1)

    # Attendance & tardiness
    system.students.record_attendance("att_01", "stu_01", "2026-12-20", AttendanceStatus.PRESENT)
    system.students.record_attendance("att_02", "stu_01", "2026-12-21", AttendanceStatus.TARDY, minutes_late=10, note="Bus delay")
    system.students.record_attendance("att_03", "stu_02", "2026-12-20", AttendanceStatus.PRESENT)
    system.students.record_attendance("att_04", "stu_03", "2026-12-20", AttendanceStatus.EXCUSED, note="Medical appointment")

    # Club, competition, election, event
    club = ExtracurricularClub(
        id="clb_robotics",
        school_id=paradise_school.id,
        name=BilingualText(en="Robotics & Coding Club", fa="انجمن رباتیک و برنامه‌نویسی"),
        category="stem",
        advisor_staff_id="stf_it",
        meeting_schedule="Tuesdays 14:15-15:30",
    )
    system.students.clubs[club.id] = club
    system.students.add_club_member(club.id, "stu_01")
    system.students.add_club_member(club.id, "stu_03")

    system.students.competitions["cmp_01"] = AcademicCompetition(
        id="cmp_01",
        school_id=paradise_school.id,
        name=BilingualText(en="Paradise Provincial Math Olympiad", fa="المپیاد ریاضی استان پردیس"),
        subject_id="sub_math_10",
        event_date="2027-02-15",
        participant_student_ids=["stu_01", "stu_02"],
        winner_student_ids=["stu_02"],
    )
    election = StudentElection(
        id="elc_01",
        school_id=paradise_school.id,
        title=BilingualText(en="Student Council Election 2026-2027", fa="انتخابات شورای دانش‌آموزی ۱۴۰۵-۱۴۰۶"),
        academic_year="2026-2027",
        candidate_student_ids=["stu_01", "stu_02"],
    )
    election.cast_vote("stu_01", "stu_02")
    election.cast_vote("stu_02", "stu_02")
    election.cast_vote("stu_03", "stu_01")
    system.students.elections[election.id] = election

    system.students.events["evt_01"] = SchoolEvent(
        id="evt_01",
        school_id=paradise_school.id,
        title=BilingualText(en="Science Museum Field Trip", fa="اردوی علمی موزه علوم"),
        event_type="field_trip",
        event_date="2027-03-04",
        organizer_staff_id="stf_phys",
        location="Paradise Science Museum",
        fee=Decimal("15.00"),
        participant_student_ids=["stu_01", "stu_02", "stu_03"],
    )

    system.students.counseling_records.append(
        CounselingRecord(
            id="cns_01",
            student_id="stu_01",
            counselor_id="stf_counselor",
            session_date="2026-12-10",
            topic="University STEM planning",
            summary="Strong aptitude in mathematics and computing.",
            recommendations=["Continue Math & Physics track", "Participate in Robotics Club"],
        )
    )
    system.students.communication_logs.append(
        CommunicationLogEntry(
            id="com_01",
            student_id="stu_01",
            school_id=paradise_school.id,
            log_date="2026-12-21",
            channel="phone",
            staff_id="stf_vp",
            guardian_name="Farhad Kazemi",
            summary="Discussed morning bus delay causing 10-minute tardiness.",
            follow_up_needed=False,
        )
    )
    system.staff.student_interactions.append(
        TeacherStudentInteraction(
            id="int_01",
            staff_id="stf_it",
            student_id="stu_01",
            interaction_date="2026-12-22",
            interaction_type="praise",
            notes="Commended for clean screen-reader-friendly CLI design.",
        )
    )

    # ------------------------------------------------------------------
    # G. Guidance & Pathways
    # ------------------------------------------------------------------
    system.guidance.record_session(
        GuidanceSession(
            id="gds_01",
            student_id="stu_01",
            counselor_id="stf_counselor",
            session_date="2026-12-18",
            current_track=EducationTrack.MATH_PHYSICS,
            recommended_track=EducationTrack.MATH_PHYSICS,
            notes="Student excels in both theoretical math and practical IT.",
            action_plan=["Prepare for Grade 11 Calculus prerequisite completion."],
        )
    )

    # ------------------------------------------------------------------
    # H. Accessible Announcements Queue
    # ------------------------------------------------------------------
    system.announcements.push(
        announcement_id="ann_01",
        message_en="Semester 1 final exams begin on 2027-01-10. Check your weekly schedule.",
        message_fa="امتحانات نهایی نیم‌سال اول از تاریخ ۱۴۰۵/۱۰/۲۰ آغاز می‌شود. برنامه هفتگی خود را بررسی کنید.",
        aria_live="polite",
        category="schedule",
        audio_cue="calendar_chime",
        timestamp="2026-12-28T08:00:00",
    )
    system.announcements.push(
        announcement_id="ann_02",
        message_en="Maintenance ticket tkt_01 opened for Projector-L1 in Physics & Chemistry Lab.",
        message_fa="تیکت تعمیرات tkt_01 برای پروژکتور آزمایشگاه فیزیک و شیمی ثبت شد.",
        aria_live="assertive",
        category="maintenance",
        audio_cue="alert",
        timestamp="2026-12-27T11:30:00",
    )

    return system
