import unittest
from types import SimpleNamespace

from endohelper.core.finding_forms import FindingModule, encode_rows, render_rows
from endohelper.core.protocol_modules import ModuleDef, apply_modules_to_template
from endohelper.core.smart_protocol import erosion_text, structured
from endohelper.ui.finding_hit import finding_at

FORM = {
    "fields": [{"key": "site", "label": "Место", "type": "text"},
               {"key": "size", "label": "Размер", "type": "text"}],
    "description": "[site] — [size].",
    "conclusion": "",
}


class FakeApp:
    def __init__(self, base, modules, selected, params, editable=None,
                 compact=False, profile="stomach", override=None):
        self.base = base
        self.stomach_modules = modules
        self.selected = list(selected)
        self.module_params = {"stomach": params}
        self.module_param_vars = {"stomach": editable or {}}
        self._compact = compact
        self.profile_var = SimpleNamespace(get=lambda: profile)
        self.override = override

    def _selected_modules_list(self, section):
        return list(self.selected)

    def protocol_is_section_manual_override(self, section):
        return self.override is not None

    def protocol_get_section_text(self, section):
        if self.override is not None:
            return self.override
        return self.protocol_build_section_text(section)

    def protocol_build_section_text(self, section, selected_modules=None):
        selected = list(self.selected if selected_modules is None else selected_modules)
        definitions = getattr(self, section + "_modules")
        regular, descriptions = [], []
        for name in selected:
            module = definitions.get(name)
            if isinstance(module, FindingModule):
                description, _ = render_rows(module.form, self.module_params[section].get(name, {}))
                if description:
                    descriptions.append(description)
            else:
                regular.append(name)
        additions = []
        if self._compact:
            for name in list(regular):
                module = definitions.get(name)
                values = self.module_params[section].get(name, {})
                if (self.profile_var.get() == "gastroscopy" and values.get("site")
                        and values.get("count") and structured(section, name, module)):
                    additions.append(erosion_text(values))
                    regular.remove(name)
        text = apply_modules_to_template(
            "[MUCOSA]", {"MUCOSA": self.base}, regular, definitions,
            self.module_params[section])
        if descriptions:
            additions.append(" ".join(descriptions))
        return " ".join([text] + additions).strip() if additions else text


class FindingHitTest(unittest.TestCase):
    def test_duplicate_rows_by_position(self):
        rows = [{"site": "Тело", "size": "5"}] * 3
        module = FindingModule("Полип", "", [], FORM)
        text = "Слизистая розовая. Тело — 5. Тело — 5. Тело — 5."
        app = FakeApp("Слизистая розовая.", {"Полип": module}, ["Полип"],
                      {"Полип": {"__rows": encode_rows(rows)}})
        self.assertEqual(app.protocol_build_section_text("stomach"), text)
        first = text.index("Тело")
        second = text.index("Тело", first + 1)
        third = text.index("Тело", second + 1)
        self.assertEqual(finding_at(app, "stomach", first + 2), ("Полип", 0))
        self.assertEqual(finding_at(app, "stomach", second + 2), ("Полип", 1))
        self.assertEqual(finding_at(app, "stomach", third + 2), ("Полип", 2))
        self.assertIsNone(finding_at(app, "stomach", first - 1))
        self.assertIsNone(finding_at(app, "stomach", len(text)))

    def test_structured_erosion_and_finding_order(self):
        erosion = ModuleDef("Эрозии", "", [{
            "op": "append_field", "field": "ANTRUM_MUCOSA",
            "value": "с единичными/множественными эрозивными дефектами по стенкам, "
                     "размерами до [cm] см, с фибрином на дне"}])
        finding = FindingModule("Полип", "", [], FORM)
        values = {"site": "Антральный отдел", "count": "одна", "cm": "0,5",
                  "shape": "", "bed": ""}
        rows = [{"site": "Тело", "size": "5"}]
        modules = {"Эрозии": erosion, "Полип": finding}
        params = {"Эрозии": values, "Полип": {"__rows": encode_rows(rows)}}
        app = FakeApp("Слизистая розовая.", modules, ["Эрозии", "Полип"], params,
                      compact=True, profile="gastroscopy")
        erosion_text_value = erosion_text(values)
        text = "Слизистая розовая. " + erosion_text_value + " Тело — 5."
        self.assertEqual(app.protocol_build_section_text("stomach"), text)
        self.assertEqual(finding_at(app, "stomach", text.index("Тело")),
                         ("Полип", 0))
        self.assertIsNone(finding_at(app, "stomach", text.index("розовая")))
        start = text.index(erosion_text_value)
        self.assertEqual(finding_at(app, "stomach", start + 3), ("Эрозии", 0))

    def test_ordinary_module_only_with_editable_vars(self):
        module = ModuleDef("Модуль", "", [{
            "op": "append_field", "field": "MUCOSA",
            "value": "с признаками [cm]"}])
        params = {"Модуль": {"cm": "1"}}
        editable = {"Модуль": {"cm": object()}}
        app = FakeApp("Слизистая розовая", {"Модуль": module}, ["Модуль"],
                      params, editable=editable)
        text = "Слизистая розовая, с признаками 1"
        self.assertEqual(app.protocol_build_section_text("stomach"), text)
        self.assertEqual(finding_at(app, "stomach", text.index("признаками")),
                         ("Модуль", 0))
        self.assertIsNone(finding_at(app, "stomach", text.index("Слизистая")))
        app.module_param_vars["stomach"] = {}
        self.assertIsNone(finding_at(app, "stomach", text.index("признаками")))

    def test_manual_mismatch_returns_none(self):
        rows = [{"site": "Тело", "size": "5"}]
        module = FindingModule("Полип", "", [], FORM)
        app = FakeApp("Слизистая розовая.", {"Полип": module}, ["Полип"],
                      {"Полип": {"__rows": encode_rows(rows)}},
                      override="Ручной текст")
        self.assertIsNone(finding_at(app, "stomach", 2))
        app.override = None
        app.module_params["stomach"]["Полип"]["__rows"] = "[]"
        self.assertIsNone(finding_at(app, "stomach", 0))


if __name__ == "__main__":
    unittest.main()
