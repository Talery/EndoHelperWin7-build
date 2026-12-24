import unittest

from endohelper.core.colon_findings import colon_forms
from endohelper.core.finding_forms import (
    encode_rows, render_row, render_rows, validate_form)


class ColonFindingsTest(unittest.TestCase):
    def test_sections_fields_and_validation(self):
        forms = colon_forms()
        self.assertEqual(set(forms), {"stomach", "esophagus"})
        self.assertEqual(list(forms["stomach"]), ["Дивертикулы", "Эрозии", "Язвы"])
        self.assertEqual(list(forms["esophagus"]), ["Эрозии", "Язвы"])
        for section in forms.values():
            for form in section.values():
                validate_form(form)

        diverticulum = forms["stomach"]["Дивертикулы"]
        fields = {f["key"]: f for f in diverticulum["fields"]}
        self.assertEqual([f["key"] for f in diverticulum["fields"]],
                         ["site", "amount", "cm", "note"])
        self.assertEqual(fields["site"]["label"], "Локализация")
        self.assertEqual(fields["site"]["options"], [
            "В сигмовидной кишке", "В нисходящей ободочной кишке",
            "В области селезёночного изгиба", "В поперечной ободочной кишке",
            "В области печёночного изгиба", "В восходящей ободочной кишке",
            "В слепой кишке", "В ободочной кишке"])
        self.assertTrue(fields["site"]["required"])
        self.assertEqual(fields["amount"]["label"], "Количество")
        self.assertTrue(fields["amount"]["required"])
        self.assertEqual(fields["amount"]["options"], [
            "один дивертикул", "единичные дивертикулы", "множественные дивертикулы"])
        self.assertEqual((fields["cm"]["label"], fields["cm"]["type"]),
                         ("Размер до, см", "number"))
        self.assertEqual((fields["note"]["label"], fields["note"]["type"]),
                         ("Уточнение", "text"))
        self.assertEqual(forms["stomach"]["Эрозии"]["fields"][1]["options"], [
            "одна эрозия", "единичные эрозии", "множественные эрозии"])
        self.assertEqual(forms["stomach"]["Язвы"]["fields"][1]["options"], [
            "одна язва", "единичные язвы", "множественные язвы"])

        rectum = forms["esophagus"]["Эрозии"]
        self.assertEqual([f["key"] for f in rectum["fields"]], ["amount", "cm", "note"])
        self.assertEqual(rectum["description"],
                         "В прямой кишке — [amount][?cm] размером до [cm] см[/cm]"
                         "[?note], [note][/note].")
        self.assertEqual(rectum["conclusion"], "В прямой кишке — [amount].")

    def test_forms_are_independent(self):
        first = colon_forms()
        second = colon_forms()
        first["stomach"]["Дивертикулы"]["fields"][0]["options"].append("Лишнее")
        first["stomach"]["Дивертикулы"]["fields"].pop()
        first["esophagus"]["Язвы"]["description"] = "Изменено"
        self.assertNotIn("Лишнее", second["stomach"]["Дивертикулы"]["fields"][0]["options"])
        self.assertEqual(len(second["stomach"]["Дивертикулы"]["fields"]), 4)
        self.assertNotEqual(second["esophagus"]["Язвы"]["description"], "Изменено")
        self.assertNotIn("Лишнее", colon_forms()["stomach"]["Дивертикулы"]["fields"][0]["options"])

    def test_render_colon_with_optional_fields(self):
        form = colon_forms()["stomach"]["Дивертикулы"]
        desc, concl = render_row(form, {
            "site": "В сигмовидной кишке",
            "amount": "множественные дивертикулы",
            "cm": "0,8",
            "note": "по задней стенке",
        })
        self.assertEqual(desc, "В сигмовидной кишке — множественные дивертикулы "
                               "размером до 0,8 см, по задней стенке.")
        self.assertEqual(concl, "В сигмовидной кишке — множественные дивертикулы.")

    def test_render_colon_without_optional_fields(self):
        form = colon_forms()["stomach"]["Язвы"]
        desc, concl = render_row(form, {
            "site": "В слепой кишке", "amount": "одна язва"})
        self.assertEqual(desc, "В слепой кишке — одна язва.")
        self.assertEqual(concl, "В слепой кишке — одна язва.")

    def test_render_rectum_fixed_site(self):
        form = colon_forms()["esophagus"]["Эрозии"]
        desc, concl = render_row(form, {"amount": "одна эрозия", "cm": "0,5"})
        self.assertEqual(desc, "В прямой кишке — одна эрозия размером до 0,5 см.")
        self.assertEqual(concl, "В прямой кишке — одна эрозия.")
        desc, _ = render_row(form, {"amount": "единичные эрозии", "note": "слизистая"})
        self.assertEqual(desc, "В прямой кишке — единичные эрозии, слизистая.")

    def test_render_rows_multiple_records(self):
        form = colon_forms()["stomach"]["Эрозии"]
        rows = [
            {"site": "В восходящей ободочной кишке", "amount": "единичные эрозии",
             "cm": "0,4"},
            {"site": "В области печёночного изгиба", "amount": "одна эрозия",
             "note": "до 0,3 см"},
        ]
        desc, concl = render_rows(form, {"__rows": encode_rows(rows)})
        self.assertEqual(desc,
                         "В восходящей ободочной кишке — единичные эрозии размером до 0,4 см. "
                         "В области печёночного изгиба — одна эрозия, до 0,3 см.")
        self.assertEqual(concl,
                         "В восходящей ободочной кишке — единичные эрозии. "
                         "В области печёночного изгиба — одна эрозия.")

    def test_size_and_note(self):
        form = colon_forms()["esophagus"]["Язвы"]
        for cm in ("0", "0,0", "-1"):
            with self.assertRaises(ValueError):
                render_row(form, {"amount": "одна язва", "cm": cm})
        text, _ = render_row(form, {"amount": "одна язва", "cm": "0.5", "note": "по задней стенке."})
        self.assertEqual(text, "В прямой кишке — одна язва размером до 0,5 см, по задней стенке.")

    def test_choice_and_required_errors(self):
        colon = colon_forms()["stomach"]["Дивертикулы"]
        rectum = colon_forms()["esophagus"]["Язвы"]
        with self.assertRaises(ValueError):
            render_row(colon, {"amount": "один дивертикул"})
        with self.assertRaises(ValueError):
            render_row(colon, {"site": "В ободочной кишке", "amount": ""})
        with self.assertRaises(ValueError):
            render_row(colon, {"site": "Неизвестно", "amount": "один дивертикул"})
        with self.assertRaises(ValueError):
            render_row(colon, {"site": "В ободочной кишке",
                               "amount": "один дивертикулов"})
        with self.assertRaises(ValueError):
            render_row(colon, {"site": "В ободочной кишке",
                               "amount": "один дивертикул", "cm": "много"})
        with self.assertRaises(ValueError):
            render_row(rectum, {"amount": "одна эрозия"})
        with self.assertRaises(ValueError):
            render_row(rectum, {"amount": "одна язва", "site": "В прямой кишке"})


if __name__ == "__main__":
    unittest.main()
