import json
import os
import tempfile
import unittest

from endohelper.core.services.operation_service import (
    BASES_FILE_NAME,
    OperationBase,
    OperationBasesPayload,
    build_operation_fields,
    load_operation_bases,
    resolve_operation_default_filename,
    save_operation_bases,
    validate_time_hhmm,
)


class TestOperationService(unittest.TestCase):
    def test_validate_time_hhmm(self):
        self.assertEqual(validate_time_hhmm("9:05"), "09:05")
        self.assertEqual(validate_time_hhmm("23:59"), "23:59")
        with self.assertRaises(ValueError):
            validate_time_hhmm("24:00")
        with self.assertRaises(ValueError):
            validate_time_hhmm("ab:cd")

    def test_build_operation_fields_same_day(self):
        base_fields = {
            "PatientName": "Patient Name",
            "BirthDate": "18.03.1951",
            "Date": "26.02.2026",
            "ProtocolNum": "777",
            "DoctorName": "Doctor",
            "NurseName": "Nurse",
        }
        base = OperationBase(
            title="Base",
            table_source_id="gastro_main",
            service_code="A 16.14.042.002",
            operation_name="Operation name",
            main_disease="Disease",
            operation_description="Description",
            operation_course="Course",
            medical_devices="Devices",
        )

        fields = build_operation_fields(
            base_fields,
            {
                "operation_protocol_no": "64",
                "study_no": "777",
                "start_time": "13:30",
                "end_time": "14:30",
                "anesthesiologist": "Anesthesiologist",
                "base": base,
            },
        )

        self.assertEqual(fields["ProtocolNum"], "64")
        self.assertEqual(fields["OperationProtocolNum"], "64")
        self.assertEqual(fields["StudyNum"], "777")
        self.assertEqual(fields["BirthDate"], "18.03.1951 г.")
        self.assertEqual(fields["OperationStartDateTime"], "26.02.2026 г. 13 час. 30 мин.")
        self.assertEqual(fields["OperationEndDateTime"], "26.02.2026 г. 14 час. 30 мин.")
        self.assertEqual(fields["OperationDuration"], "01 час. 00 мин.")
        self.assertEqual(fields["OperationCode"], "A 16.14.042.002")
        self.assertEqual(fields["OperationMainDisease"], "Disease")
        self.assertEqual(fields["OperationDescription"], "Description")
        self.assertEqual(fields["OperationCourse"], "Course")
        self.assertEqual(fields["OperationMedicalDevices"], "Devices")
        self.assertEqual(fields["AnesthesiologistName"], "Anesthesiologist")
        self.assertEqual(fields["AssistantName"], "")

    def test_build_operation_fields_cross_midnight(self):
        fields = build_operation_fields(
            {
                "PatientName": "Patient",
                "BirthDate": "01.01.1970",
                "Date": "26.02.2026",
                "ProtocolNum": "10",
            },
            {
                "operation_protocol_no": "64",
                "study_no": "10",
                "start_time": "23:30",
                "end_time": "00:30",
                "anesthesiologist": "Anesthesiologist",
                "base": {
                    "title": "Base",
                    "service_code": "X",
                    "operation_name": "Operation",
                    "main_disease": "Disease",
                    "operation_description": "Description",
                    "operation_course": "Course",
                    "medical_devices": "Devices",
                },
            },
        )

        self.assertEqual(fields["OperationStartDateTime"], "26.02.2026 г. 23 час. 30 мин.")
        self.assertEqual(fields["OperationEndDateTime"], "27.02.2026 г. 00 час. 30 мин.")
        self.assertEqual(fields["OperationDuration"], "01 час. 00 мин.")

    def test_build_operation_fields_allows_empty_anesthesiologist(self):
        fields = build_operation_fields(
            {"Date": "26.02.2026", "BirthDate": "01.01.1970"},
            {
                "operation_protocol_no": "1",
                "study_no": "2",
                "start_time": "10:00",
                "end_time": "11:00",
                "anesthesiologist": "",
                "base": {"title": "x"},
            },
        )
        self.assertEqual(fields["AnesthesiologistName"], "")

    def test_build_operation_fields_rejects_zero_duration(self):
        with self.assertRaises(ValueError):
            build_operation_fields(
                {"Date": "26.02.2026", "BirthDate": "01.01.1970"},
                {
                    "operation_protocol_no": "1",
                    "study_no": "2",
                    "start_time": "10:00",
                    "end_time": "10:00",
                    "anesthesiologist": "A",
                    "base": {"title": "x"},
                },
            )

    def test_build_operation_fields_uses_overrides_from_ui(self):
        fields = build_operation_fields(
            {
                "PatientName": "Patient",
                "BirthDate": "01.01.1970",
                "Date": "26.02.2026",
                "ProtocolNum": "10",
            },
            {
                "operation_protocol_no": "64",
                "study_no": "10",
                "start_time": "10:00",
                "end_time": "11:30",
                "anesthesiologist": "Anesthesiologist",
                "base": {
                    "title": "Base",
                    "service_code": "X",
                    "operation_name": "Operation",
                    "main_disease": "Disease",
                    "operation_description": "Description from base",
                    "operation_course": "Course from base",
                    "medical_devices": "Devices",
                },
                "operation_description": "Description from UI",
                "operation_course": "Course from UI",
                "operation_medical_devices": "Devices from UI",
            },
        )

        self.assertEqual(fields["OperationDescription"], "Description from UI")
        self.assertEqual(fields["OperationCourse"], "Course from UI")
        self.assertEqual(fields["OperationMedicalDevices"], "Devices from UI")

    def test_build_operation_fields_sets_assistant_name(self):
        fields = build_operation_fields(
            {
                "PatientName": "Patient",
                "BirthDate": "01.01.1970",
                "Date": "26.02.2026",
                "ProtocolNum": "10",
            },
            {
                "operation_protocol_no": "64",
                "study_no": "10",
                "start_time": "10:00",
                "end_time": "11:00",
                "base": {"title": "Base"},
                "assistant": "Иванов И.И.",
            },
        )
        self.assertEqual(fields["AssistantName"], "Иванов И.И.")

    def test_load_and_save_operation_bases(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, BASES_FILE_NAME)
            payload = OperationBasesPayload(
                default_base="Base 1",
                items=[
                    OperationBase(
                        title="Base 1",
                        table_source_id="gastro_main",
                        service_code="C1",
                        operation_name="Operation 1",
                        main_disease="Disease 1",
                        operation_description="Description 1",
                        operation_course="Course 1",
                        medical_devices="Devices 1",
                    ),
                    OperationBase(
                        title="Base 2",
                        table_source_id="colon_main",
                        service_code="C2",
                        operation_name="Operation 2",
                        main_disease="Disease 2",
                        operation_description="Description 2",
                        operation_course="Course 2",
                        medical_devices="Devices 2",
                    ),
                ],
            )
            saved = save_operation_bases(path, payload)
            loaded = load_operation_bases(path)
            self.assertEqual(saved.default_base, "Base 1")
            self.assertEqual(loaded.default_base, "Base 1")
            self.assertEqual(len(loaded.items), 2)
            self.assertEqual(loaded.items[0].operation_name, "Operation 1")
            self.assertEqual(loaded.items[0].operation_course, "Course 1")
            self.assertEqual(loaded.items[0].table_source_id, "gastro_main")
            self.assertEqual(loaded.items[1].table_source_id, "colon_main")

    def test_load_operation_bases_old_schema_without_course(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, BASES_FILE_NAME)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "default_base": "Legacy",
                        "items": [
                            {
                                "title": "Legacy",
                                "service_code": "C1",
                                "operation_name": "Operation",
                                "main_disease": "Disease",
                                "operation_description": "Description",
                                "medical_devices": "Devices",
                            }
                        ],
                    },
                    fh,
                    ensure_ascii=False,
                    indent=2,
                )

            loaded = load_operation_bases(path)
            self.assertEqual(loaded.default_base, "Legacy")
            self.assertEqual(len(loaded.items), 1)
            self.assertEqual(loaded.items[0].operation_course, "")
            self.assertEqual(loaded.items[0].table_source_id, "")

    def test_resolve_operation_default_filename(self):
        self.assertEqual(
            resolve_operation_default_filename("Patient", "64", ".docx"),
            "Patient №64.docx",
        )
        self.assertEqual(
            resolve_operation_default_filename("Patient", "64", ".doc"),
            "Patient №64.docx",
        )


if __name__ == "__main__":
    unittest.main()
