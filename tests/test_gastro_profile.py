import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

from endohelper.core.finding_forms import (
    FindingModule, encode_rows, load_forms, render_row, render_rows, save_forms,
    validate_form,
)
from endohelper.core.services import profile_bundle_service as bundles
from endohelper.core.services.protocol_service import load_protocol_assets
from endohelper.ui.finding_forms_bridge import rebuild_finding_modules
from endohelper.ui.finding_hit import finding_at
from endohelper.ui.protocol_controller import ProtocolController
from endohelper.ui.protocol_sections import ProtocolSectionsMixin

TEXTS = Path(__file__).resolve().parents[1] / "scripts" / "gastro_profile"
PROFILE = "gastroscopy"


def example(form, **changes):
    values = {f["key"]: f.get("options", ["2"])[0] for f in form["fields"]
              if f.get("required")}
    return render_row(form, dict(values, **changes))


class GastroProfileTest(unittest.TestCase):
    def setUp(self):
        self.forms = load_forms(TEXTS, PROFILE)

    def test_editable_without_duplicate_modules(self):
        self.assertEqual(list(self.forms["esophagus"]), [
            "Неэрозивный эзофагит", "Эрозивный эзофагит", "ГПОД", "ВРВП"])
        counts = {"esophagus": 4, "stomach": 7, "duodenum": 6}
        self.assertIn("ДГР", self.forms["stomach"])
        defaults = json.loads((TEXTS / "defaults.json").read_text("utf-8"))
        for section, count in counts.items():
            self.assertEqual(len(self.forms[section]), count)
            self.assertEqual(defaults["__base_default__"][section], "Норма")
            template = (TEXTS / (section + ".txt")).read_text("utf-8")
            self.assertNotIn("С находками - {", template)
            self.assertIn("Норма - {", template)
            modules = TEXTS / (section + "_modules.json")
            self.assertEqual(json.loads(modules.read_text("utf-8"))["modules"], {})
            for name, form in self.forms[section].items():
                with self.subTest(section=section, name=name):
                    for field in form["fields"]:
                        for option in field.get("options", []):
                            self.assertNotIn(";", option)
                            desc, concl = example(form, **{field["key"]: option})
                            self.assertTrue(desc)
                            for line in (desc, concl):
                                if not line:
                                    continue
                                self.assertNotRegex(line, r"\b(ДПК|ГПОД|ДГР|ВРВП|LA)\b")
                                self.assertNotRegex(line, r"\[|\]|  |\.\.| [,.]")

    def test_los_angeles(self):
        form = self.forms["esophagus"]["Эрозивный эзофагит"]
        extent = next(f for f in form["fields"] if f["key"] == "extent")
        self.assertEqual(len(extent["options"]), 3)
        for size, index, grade in (("5", 0, "A"), ("5.1", 0, "B"), ("12,3", 1, "C"), ("8", 2, "D")):
            desc, concl = example(form, mm=size, extent=extent["options"][index])
            self.assertIn(size.replace(".", ",") + " мм", desc)
            self.assertNotIn("LA", desc)
            self.assertEqual(concl, f"Эрозивный эзофагит (степень {grade} по Лос-Анджелесской классификации).")

    def test_erosive_description(self):
        form = self.forms["esophagus"]["Эрозивный эзофагит"]
        for amount in ("единичными эрозивными дефектами", "множественными эрозивными дефектами"):
            desc, concl = example(form, site="в нижней трети пищевода",
                                  sign="гиперемирована и отёчна", amount=amount, mm="5.1")
            self.assertEqual(desc, "Слизистая оболочка в нижней трети пищевода "
                             f"гиперемирована и отёчна, с {amount} длиной до 5,1 мм. "
                             "Поражение не распространяется между вершинами соседних складок.")
            self.assertEqual(concl, "Эрозивный эзофагит (степень B по Лос-Анджелесской классификации).")
        app = self.make_app()
        name = "Эрозивный эзофагит"
        row = {f["key"]: f.get("options", ["5"])[0] for f in form["fields"] if f.get("required")}
        app.module_params["esophagus"] = {name: {"__rows": encode_rows([row])}}
        initial = app.protocol_build_section_text("esophagus", [])
        phrase = app.defaults_by_section["esophagus"]["NORM_MUCOSA"]
        desc, _ = render_row(form, row)
        self.assertEqual(app.protocol_build_section_text("esophagus", [name]),
                         initial.replace(phrase, desc))

    def test_varices(self):
        form = self.forms["esophagus"]["ВРВП"]
        for size, grade in (("0,49", "I"), ("0,5", "II"), ("1", "II"), ("1.01", "III")):
            desc, concl = example(form, cm=size, site="В нижней трети", shape="извитой")
            self.assertEqual(desc, "В нижней трети пищевода определяются варикозно расширенные "
                             "вены размером до " + size.replace(".", ",") + " см. Ход вен извитой.")
            self.assertNotIn("степени", desc)
            self.assertIn(f"пищевода {grade} степени", concl)
            self.assertIn("Soehendra", concl)

    def test_legacy_grading(self):
        old = dict(self.forms["esophagus"]["ВРВП"], fields=[
            {"key": "mm", "label": "Диаметр, мм", "type": "number", "required": True}],
            description="До [mm] мм.")
        validate_form(old)
        for mm, cm in (("4,9", "0.49"), ("5", "0,5"), ("10", "1"), ("10.1", "1.01")):
            self.assertEqual(example(old, mm=mm)[1],
                             example(self.forms["esophagus"]["ВРВП"], cm=cm)[1])
        form = self.forms["esophagus"]["Эрозивный эзофагит"]
        field = next(f for f in form["fields"] if f["key"] == "extent")
        field["options"] = ["без перехода между вершинами складок",
                            "переход между вершинами складок, менее 75% окружности",
                            "поражение 75% окружности или более"]
        validate_form(form)
        for option, grade in zip(field["options"], "ACD"):
            self.assertIn("степень " + grade, example(form, extent=option)[1])

    def test_highest_grade_and_builder_validation(self):
        form = self.forms["esophagus"]["ВРВП"]
        rows = [{"cm": value, "site": "В нижней трети"} for value in ("0,8", "1,1", "0,2")]
        desc, concl = render_rows(form, {"__rows": encode_rows(rows)})
        self.assertEqual(desc.count("см"), 3)
        self.assertIn("III степени", concl)
        self.assertEqual(concl.count("степени"), 1)
        for changes in ({"grading": "other"}, {"omit_norm": ["OTHER"]},
                        {"fields": [f for f in form["fields"] if f["key"] != "cm"]}):
            with self.assertRaises(ValueError):
                validate_form(dict(form, **changes))

    def test_erosion_bed_subset_and_validation(self):
        form = self.forms["stomach"]["Эрозии"]
        reduced = dict(form, fields=[
            dict(f, options=[o for o in f["options"] if o != "с чистым дном"])
            if f["key"] == "bed" else f for f in form["fields"]])
        validate_form(reduced)
        self.assertEqual(example(reduced)[1], "Эрозивная гастропатия.")
        self.assertEqual(
            example(reduced, bed="с гематином на дне")[1], "Геморрагическая гастропатия.")
        extended = dict(form, fields=[
            dict(f, options=f["options"] + ["другое", "с кровью на дне"])
            if f["key"] == "bed" else f for f in form["fields"]])
        validate_form(extended)
        self.assertEqual(example(extended, bed="другое")[1], "Эрозивная гастропатия.")
        self.assertEqual(example(extended, bed="с кровью на дне")[1],
                         "Геморрагическая гастропатия.")

    def test_ulcer_amount_subset(self):
        for section, name, expected in (
                ("stomach", "Язва", "Язвенный дефект антрального отдела желудка."),
                ("duodenum", "Язва ДПК", "Язвенный дефект луковицы двенадцатиперстной кишки.")):
            form = self.forms[section][name]
            reduced = dict(form, fields=[
                dict(f, options=["одна язва"]) if f["key"] == "amount" else f
                for f in form["fields"]])
            validate_form(reduced)
            site = next(f["options"][0] for f in reduced["fields"] if f["key"] == "site")
            self.assertEqual(example(reduced, site=site)[1], expected)
            extended = dict(form, fields=[
                dict(f, options=["один язвенный дефект", "два язвенных дефекта"])
                if f["key"] == "amount" else f for f in form["fields"]])
            validate_form(extended)
            desc, concl = example(extended, site=site)
            self.assertIn("определяется язвенный дефект", desc)
            self.assertEqual(concl, expected)
            desc, concl = example(extended, site=site, amount="два язвенных дефекта")
            self.assertIn("определяются два язвенных дефекта", desc)
            self.assertEqual(concl, "Два язвенных дефекта " + expected[len("Язвенный дефект "):])

    def test_invalid_diameters(self):
        for name in ("ВРВП", "Эрозивный эзофагит"):
            form = self.forms["esophagus"][name]
            self.assertNotIn("grade", [f["key"] for f in form["fields"]])
            for size in ("", "0", "0,0", "-2", "1 мм", "nan", "1.2.3"):
                with self.assertRaises(ValueError):
                    example(form, **{"cm" if name == "ВРВП" else "mm": size})

    def test_gastric_choices(self):
        forms = self.forms["stomach"]
        self.assertEqual(set(forms), {
            "ДГР", "Гастрит", "Атрофия", "Эрозии", "Язва",
            "Эпителиальное образование", "Субэпителиальное образование"})
        self.assertEqual(set(self.forms["duodenum"]), {
            "Язва ДПК", "Эрозии ДПК", "Лимфангиоэктазии", "Рубец ДПК",
            "Эритематозная дуоденопатия", "Эпителиальное образование"})
        self.assertEqual(example(forms["Гастрит"])[1], "Эритематозная гастропатия.")
        form = forms["Атрофия"]
        options = form["fields"][0]["options"]
        self.assertEqual(len(options), 6)
        for extent, grade in zip(options, ("C-1", "C-2", "C-3", "O-1", "O-2", "O-3")):
            desc, concl = render_row(form, {"extent": extent})
            self.assertIn(grade, concl)
            self.assertNotIn(grade, desc)
            self.assertIn("мелкопятнистая, с чередованием", desc)
            self.assertIn("Сосудистый рисунок резко выражен.", desc)
            self.assertEqual("с распространением" in desc, grade != "C-1")
        options.reverse()
        self.assertIn("O-3", example(form)[1])
        options[0] = "неизвестная граница"
        validate_form(form)
        self.assertIn("неизвестная граница", example(form)[1].casefold())
        extended = dict(form, fields=[
            dict(form["fields"][0], options=["Моя граница"])] + form["fields"][1:])
        validate_form(extended)
        self.assertIn("Моя граница", example(extended)[1])

    def test_custom_site_and_la_variants(self):
        form = self.forms["stomach"]["Язва"]
        extended = dict(form, fields=[
            dict(f, options=f["options"] + ["В пилорическом отделе желудка"])
            if f["key"] == "site" else f for f in form["fields"]])
        validate_form(extended)
        desc, concl = example(extended, site="В пилорическом отделе желудка")
        self.assertIn("В пилорическом отделе желудка определяется язвенный дефект", desc)
        self.assertEqual(concl, "Язвенный дефект пилорического отдела желудка.")
        la = self.forms["esophagus"]["Эрозивный эзофагит"]
        custom = dict(la, fields=[
            dict(f, options=["тотальное поражение"]) if f["key"] == "extent" else f
            for f in la["fields"]])
        validate_form(custom)
        self.assertIn("степень D", example(custom, mm="5")[1])

    def test_stomach_position_and_partial_norm(self):
        app = self.make_app()
        name = "Гастрит"
        form = self.forms["stomach"][name]
        original = app.protocol_build_section_text("stomach", [])
        normal = app.defaults_by_section["stomach"]["NORM_MUCOSA"]
        sites = form["fields"][0]["options"]
        self.assertEqual(len(sites), 5)
        rows = [{"site": site, "sign": "гиперемирована, отёчна"} for site in sites]
        app._selected_modules_list = lambda s: [name]
        for selection, preserved in zip([[row] for row in rows] + [rows[:2]], (
                "Слизистая оболочка тела желудка розовая.",
                "Слизистая оболочка антрального отдела желудка розовая.",
                normal, normal, "", "")):
            app.module_params["stomach"] = {name: {"__rows": encode_rows(selection)}}
            text = app.protocol_build_section_text("stomach")
            self.assertEqual(text.count("розовая"), int(bool(preserved)))
            self.assertIn(preserved, text)
            for i, row in enumerate(selection):
                pos = text.index(row["site"])
                self.assertLess(pos, text.index("Привратник"))
                self.assertEqual(finding_at(app, "stomach", pos), (name, i))
        self.assertEqual(app.protocol_build_section_text("stomach", []), original)

    def test_manual_gastropathy(self):
        app = self.make_app()
        controller = ProtocolController(app)
        name = "Гастрит"
        row = {"site": "В антральном отделе желудка", "sign": "гиперемирована, отёчна"}
        app.module_params["stomach"] = {name: {"__rows": encode_rows([row])}}
        initial = app.protocol_build_section_text("stomach", []) + " Уточнение врача."
        for text in (initial, initial.replace("розовая", "изменена вручную")):
            state = self.manual_state(app, text)
            controller._sync_manual_section_text_with_findings("stomach", [name])
            self.assertLess(state["text"].index("гиперемирована"), state["text"].index("Привратник"))
            controller._sync_manual_section_text_with_findings("stomach", [])
            self.assertEqual(state["text"], text)
        state = self.manual_state(app, initial)
        controller._sync_manual_section_text_with_findings("stomach", [name])
        state["text"] = state["text"].replace("отёчна", "изменена вручную")
        controller._sync_manual_section_text_with_findings("stomach", [name])
        self.assertEqual(state["text"].count("гиперемирована"), 1)
        self.assertIn("изменена вручную", state["text"])

    def test_bile_toggle(self):
        app = self.make_app()
        self.assertIsInstance(app.stomach_modules["ДГР"], FindingModule)
        for variant in ("Норма", "Оперированный желудок"):
            app.stomach_choice.get = lambda: variant
            text = app.protocol_build_section_text("stomach", [])
            app.module_params["stomach"] = {"ДГР": {"__rows": encode_rows([
                {"note": "", "diagnosis": ""}])}}
            self.assertEqual(app.protocol_build_section_text("stomach", ["ДГР"]),
                             text.replace("светлая мутная жидкость", "желчь"))
            self.assertEqual(app.protocol_build_section_text("stomach", []), text)
        app.module_params["stomach"] = {"ДГР": {"__rows": encode_rows([
            {"note": "с примесью желчи", "diagnosis": "1"}])}}
        updated = app.protocol_build_section_text("stomach", ["ДГР"])
        self.assertIn("В желудке желчь (с примесью желчи).", updated)

    def test_duodenum(self):
        forms = self.forms["duodenum"]
        self.assertEqual(example(forms["Язва ДПК"])[1], "Язвенный дефект луковицы двенадцатиперстной кишки.")
        self.assertEqual(example(forms["Лимфангиоэктазии"])[1],
                         "Лимфангиоэктазии двенадцатиперстной кишки.")
        form = forms["Эритематозная дуоденопатия"]
        self.assertEqual(form["fields"][2]["type"], "check")
        for sign in ("очагово гиперемирована", "диффузно гиперемирована"):
            self.assertIn(sign + ", отёчна.", example(form, sign=sign, edema="1")[0])
            self.assertNotIn("отёчна", example(form, sign=sign)[0])
        form = forms["Эпителиальное образование"]
        for hour in ("на 5 часов", "на 9 часов"):
            desc, concl = example(form, clock=hour, paris="0-Is")
            self.assertIn(hour + " определяется эпителиальное образование", desc)
            self.assertEqual(concl, "Эпителиальное образование 0-Is луковицы двенадцатиперстной кишки.")

    def test_defects_and_erosion_conclusions(self):
        for section, erosion, ulcer in (("stomach", "Эрозии", "Язва"),
                                        ("duodenum", "Эрозии ДПК", "Язва ДПК")):
            forms = self.forms[section]
            diagnosis = "гастропатия" if section == "stomach" else "дуоденопатия"
            self.assertIn("определяется язвенный дефект", example(forms[ulcer])[0])
            form = forms[erosion]
            self.assertIn("по передней стенке определяются единичные эрозии",
                          example(form, wall="по передней стенке", amount="единичные эрозии")[0])
            self.assertEqual(example(form)[1], f"Эрозивная {diagnosis}.")
            for bed in ("с гематином на дне", "с фибрином и гематином на дне"):
                self.assertEqual(example(form, bed=bed)[1], f"Геморрагическая {diagnosis}.")
            row = {f["key"]: f["options"][0] for f in form["fields"] if f.get("required")}
            rows = [row, dict(row, bed="с гематином на дне"), row]
            self.assertEqual(render_rows(form, {"__rows": encode_rows(rows)})[1],
                             f"Геморрагическая {diagnosis}.")

    def make_app(self):
        app = ProtocolSectionsMixin()
        assets = load_protocol_assets(str(TEXTS))
        app._section_text_cache = {}
        app.defaults_by_section = assets.defaults_by_section
        app.profile_var = SimpleNamespace(get=lambda: PROFILE)
        app._compact = True
        app.module_params = {}
        app.module_param_vars = {}
        app.protocol_is_section_manual_override = lambda section: False
        for section in self.forms:
            setattr(app, section + "_modules", getattr(assets, section + "_modules"))
            setattr(app, "txt_" + section, None)
            setattr(app, section + "_variants", getattr(assets, section + "_variants"))
            setattr(app, section + "_choice", SimpleNamespace(get=lambda: "Норма"))
        rebuild_finding_modules(app, self.forms)
        app.protocol_get_section_text = app.protocol_build_section_text
        return app

    def manual_state(self, app, initial):
        state = dict(text=initial, items=[], suffix="")
        app.protocol_get_section_text = lambda s: state["text"]
        app.protocol_set_section_text = lambda s, v: state.update(text=v)
        app.protocol_get_section_auto_findings = lambda s: state["items"]
        app.protocol_set_section_auto_findings = lambda s, v: state.update(items=v)
        app.protocol_get_section_auto_suffix = lambda s: state["suffix"]
        app.protocol_set_section_auto_suffix = lambda s, v: state.update(suffix=v)
        return state

    def test_manual_text(self):
        app = self.make_app()
        controller = ProtocolController(app)
        section = "esophagus"
        app.module_params[section] = {"ВРВП": {"__rows": encode_rows([{"cm": "0,8", "site": "В нижней трети"}])}}
        initial = app.protocol_build_section_text(section, []) + " Уточнение врача."
        state = self.manual_state(app, initial)
        for _ in range(2):
            controller._sync_manual_section_text_with_findings(section, ["ВРВП"])
            self.assertIn("светло-розовая", state["text"])
            self.assertIn("Уточнение врача.", state["text"])
            self.assertIn("0,8 см", state["text"])
            controller._sync_manual_section_text_with_findings(section, [])
            self.assertEqual(state["text"], initial)

    def test_manual_mucosa_replacement(self):
        app = self.make_app()
        controller = ProtocolController(app)
        section = "esophagus"
        name = "Неэрозивный эзофагит"
        row = {"site": "В средней трети пищевода", "sign": "отёчна"}
        app.module_params[section] = {name: {"__rows": encode_rows([row])}}
        initial = app.protocol_build_section_text(section, [])
        auto = app.protocol_build_section_text(section, [name])
        self.assertIn("слизистая оболочка отёчна", auto)
        state = self.manual_state(app, initial + " Правка.")
        app.protocol_selected_modules_list = lambda s: [name]
        controller._sync_manual_section_text_with_findings(section, [name])
        self.assertEqual(state["text"], auto + " Правка.")
        controller._prime_section_auto_findings_for_manual_override(section)
        state["text"] = state["text"].replace("отёчна", "изменена вручную")
        for _ in range(2):
            controller._sync_manual_section_text_with_findings(section, [name])
            self.assertEqual(state["text"].count("слизистая оболочка"), 1)
            self.assertIn("изменена вручную", state["text"])
        state["text"] = auto + " Правка."
        controller._prime_section_auto_findings_for_manual_override(section)
        controller._sync_manual_section_text_with_findings(section, [])
        self.assertEqual(state["text"], initial + " Правка.")
        state["text"] = initial.replace("светло-розовая", "изменена вручную")
        controller._sync_manual_section_text_with_findings(section, [name])
        self.assertIn("изменена вручную", state["text"])
        self.assertEqual(state["text"].count("слизистая оболочка"), 1)

    def test_normal_text_and_editing(self):
        app = self.make_app()
        for section, names, normal, preserved in (
            ("esophagus", ["Эрозивный эзофагит", "ВРВП"], "светло-розовая", "Устье"),
            ("stomach", ["Гастрит", "Эрозии"], "тела и антрального отдела", "Перистальтика"),
            ("duodenum", ["Язва ДПК", "Эрозии ДПК"], "ворсинчатая", "Перистальтика"),
        ):
            initial = app.protocol_build_section_text(section, [])
            self.assertIn(normal, initial)
            app.module_params[section] = {}
            for name in names:
                form = self.forms[section][name]
                values = {f["key"]: f.get("options", ["2"])[0] for f in form["fields"]
                          if f.get("required")}
                app.module_params[section][name] = {"__rows": encode_rows([values])}
            for active in (names, names[1:]):
                app._selected_modules_list = lambda section: active
                text = app.protocol_build_section_text(section)
                if section == "esophagus" and active == names[1:]:
                    self.assertIn(normal, text)
                else:
                    self.assertNotIn(normal, text)
                self.assertIn(preserved, text)
                self.assertNotIn("  ", text)
                offset = text.index("варикозно" if section == "esophagus" else "эрозия")
                self.assertEqual(finding_at(app, section, offset), (names[-1], 0))
            self.assertEqual(app.protocol_build_section_text(section, []), initial)
        app.stomach_choice.get = lambda: "Оперированный желудок"
        text = app.protocol_build_section_text("stomach", ["Эрозии"])
        self.assertIn("оперирован", text)
        self.assertNotIn("розовая", text)

    def test_nonerosive_form(self):
        form = self.forms["esophagus"]["Неэрозивный эзофагит"]
        self.assertEqual([f["key"] for f in form["fields"]], ["site", "sign", "note"])
        rows = [{"site": site, "sign": sign}
                for site in form["fields"][0]["options"]
                for sign in form["fields"][1]["options"]]
        for row in rows:
            desc, concl = render_row(form, row)
            self.assertIn(row["site"], desc)
            self.assertIn(row["sign"], desc)
            self.assertEqual(concl, "Неэрозивный эзофагит.")
        self.assertEqual(render_rows(form, {"__rows": encode_rows(rows)})[1],
                         "Неэрозивный эзофагит.")

    def test_nonerosive_position_and_editing(self):
        app = self.make_app()
        section = "esophagus"
        name = "Неэрозивный эзофагит"
        row = {"site": "В средней трети пищевода", "sign": "отёчна"}
        app.module_params[section] = {
            name: {"__rows": encode_rows([row, row])},
            "ВРВП": {"__rows": encode_rows([{"cm": "0,8", "site": "В нижней трети"}])},
        }
        initial = app.protocol_build_section_text(section, [])
        phrase = app.defaults_by_section[section]["NORM_MUCOSA"]
        desc = "В средней трети пищевода слизистая оболочка отёчна."
        app._selected_modules_list = lambda s: [name]
        text = app.protocol_build_section_text(section)
        self.assertEqual(text, initial.replace(phrase, desc + " " + desc))
        for active in ([name], ["ВРВП", name], [name, "ВРВП"]):
            app._selected_modules_list = lambda s: active
            text = app.protocol_build_section_text(section)
            self.assertLess(text.rindex(desc), text.index("Пищеводно-желудочный"))
            self.assertEqual(finding_at(app, section, text.index(desc)), (name, 0))
            self.assertEqual(finding_at(app, section, text.rindex(desc)), (name, 1))
            self.assertIsNone(finding_at(app, section, text.index("Кардия")))
            if "ВРВП" in active:
                self.assertEqual(finding_at(app, section, text.index("0,8 см")), ("ВРВП", 0))
        self.assertEqual(app.protocol_build_section_text(section, []), initial)

    def test_axial_hernia(self):
        app = self.make_app()
        name = "ГПОД"
        section = "esophagus"
        form = self.forms[section][name]
        self.assertEqual([f["key"] for f in form["fields"]], ["cm", "cardia"])
        options = ["смыкается не полностью", "не смыкается"]
        self.assertEqual(form["fields"][1]["options"], options)
        initial = app.protocol_build_section_text(section, [])
        defaults = app.defaults_by_section[section]
        normal = defaults["NORM_JUNCTION"] + " " + defaults["NORM_CARDIA"]
        for cardia in options:
            row = {"cm": "3,5", "cardia": cardia}
            desc, concl = render_row(form, row)
            self.assertEqual(desc, "Пищеводно-желудочный переход и Z-линия определяются "
                             f"на 3,5 см выше диафрагмального сужения. Кардия {cardia}.")
            self.assertEqual(concl, "Аксиальная грыжа пищеводного отверстия диафрагмы.")
            app.module_params[section] = {name: {"__rows": encode_rows([row])}}
            self.assertEqual(app.protocol_build_section_text(section, [name]),
                             initial.replace(normal, desc))
        for cm in ("0", "-1", "0,0"):
            with self.assertRaises(ValueError):
                example(form, cm=cm)

    def test_esophagus_order_and_restore(self):
        app = self.make_app()
        section = "esophagus"
        normal = app.protocol_build_section_text(section, [])
        params = app.module_params[section] = {}
        names = ["ГПОД", "Эрозивный эзофагит", "ВРВП"]
        for name in names:
            form = self.forms[section][name]
            values = {f["key"]: f.get("options", ["2"])[0] for f in form["fields"]
                      if f.get("required")}
            params[name] = {"__rows": encode_rows([values])}
        app._selected_modules_list = lambda s: names
        text = app.protocol_build_section_text(section)
        self.assertLess(text.index("варикозно"), text.index("Слизистая"))
        self.assertLess(text.index("Слизистая"), text.index("Z-линия"))
        self.assertEqual(text.count("Кардия"), 1)
        self.assertEqual(finding_at(app, section, text.index("Кардия")), ("ГПОД", 0))
        state = self.manual_state(app, text + " Правка.")
        app.protocol_selected_modules_list = app._selected_modules_list
        controller = ProtocolController(app)
        controller._prime_section_auto_findings_for_manual_override(section)
        for active in (names[1:], names[2:], []):
            controller._sync_manual_section_text_with_findings(section, active)
            self.assertEqual(state["text"], app.protocol_build_section_text(section, active) + " Правка.")
        self.assertEqual(state["text"], normal + " Правка.")

    def test_selected_findings_and_classifications(self):
        esophagus = self.forms["esophagus"]
        cases = [
            (esophagus["ГПОД"], {"cm": "3,5"}, "3,5 см"),
            (self.forms["stomach"]["ДГР"], {"note": "с примесью", "diagnosis": "1"}, "с примесью"),
        ]
        for form, changes, token in cases:
            self.assertTrue(any(token in line for line in example(form, **changes)))

    def test_erosion_bed_and_paris(self):
        for section, name in (("stomach", "Эрозии"), ("duodenum", "Эрозии ДПК")):
            form = self.forms[section][name]
            bed = next(f["options"] for f in form["fields"] if f["key"] == "bed")
            self.assertIn("с гематином на дне", bed)
            self.assertIn("с фибрином на дне", bed)
            desc, _ = example(form, bed="с фибрином и гематином на дне")
            self.assertIn("фибрином и гематином", desc)
        form = self.forms["stomach"]["Эпителиальное образование"]
        desc, concl = example(form, paris="0-IIa+IIc", cm="0,8")
        self.assertIn("определяется эпителиальное образование размером 0,8 см", desc)
        self.assertEqual(concl, "Эпителиальное образование 0-IIa+IIc антрального отдела желудка.")
        sub = self.forms["stomach"]["Субэпителиальное образование"]
        self.assertEqual(example(sub, site="В теле желудка")[1],
                         "Субэпителиальное образование тела желудка.")

    def test_edit_and_bundle_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "protocol_texts_gastroscopy"
            shutil.copytree(TEXTS, folder)
            self.forms["duodenum"]["Лимфангиоэктазии"]["conclusion"] = "Правка."
            save_forms(folder, PROFILE, self.forms)
            replacements = root / "profiles" / PROFILE / "replacements.json"
            replacements.parent.mkdir(parents=True)
            replacements.write_text('{"device":{"42":"example"}}', encoding="utf-8")
            bundle = str(root / "test.ehprofile.zip")
            bundles.export_profile_bundle(tmp, PROFILE, bundle)
            new = root / "installed"
            bundles.import_profiles_bundle(str(new), bundle, "merge")
            self.assertEqual(load_forms(new / folder.name, PROFILE), self.forms)
            second = str(root / "second.ehprofile.zip")
            bundles.export_profile_bundle(str(new), PROFILE, second)
            with zipfile.ZipFile(second) as archive:
                data = json.loads(archive.read("profiles/gastroscopy/replacements.json"))
                self.assertEqual(data["device"], {"42": "example"})
