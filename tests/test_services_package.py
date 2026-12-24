import importlib
from pathlib import Path
import subprocess
import sys
import unittest


class TestServicesPackage(unittest.TestCase):
    def test_clean_process_imports_profile_service_and_config_in_any_order(self):
        project_root = Path(__file__).resolve().parents[1]
        import_orders = {
            "profile_service_first": (
                "endohelper.core.services.profile_service",
                "endohelper.config",
                "endohelper.config.profile_store",
            ),
            "config_first": (
                "endohelper.config.profile_store",
                "endohelper.config",
                "endohelper.core.services.profile_service",
            ),
        }

        for order_name, imports in import_orders.items():
            with self.subTest(order=order_name):
                result = subprocess.run(
                    [sys.executable, "-c", "; ".join(f"import {name}" for name in imports)],
                    cwd=project_root,
                    capture_output=True,
                    text=True,
                    timeout=20,
                )

                self.assertEqual(result.returncode, 0, result.stderr)

    def _reload_services_package(self):
        prefix = "endohelper.core.services"
        parent = importlib.import_module("endohelper.core")
        had_services_attr = "services" in parent.__dict__
        original_services_attr = parent.__dict__.get("services")
        original_modules = {
            name: module
            for name, module in sys.modules.items()
            if name == prefix or name.startswith(prefix + ".")
        }

        def restore():
            for name in list(sys.modules):
                if (name == prefix or name.startswith(prefix + ".")) and name not in original_modules:
                    sys.modules.pop(name, None)
            sys.modules.update(original_modules)
            if had_services_attr:
                setattr(parent, "services", original_services_attr)
            else:
                parent.__dict__.pop("services", None)

        self.addCleanup(restore)
        for name in (
            "endohelper.core.services",
            "endohelper.core.services.bundle_common",
            "endohelper.core.services.generation_service",
            "endohelper.core.services.profile_service",
            "endohelper.core.services.protocol_service",
        ):
            sys.modules.pop(name, None)
        return importlib.import_module("endohelper.core.services")

    def test_package_import_is_lazy_for_symbol_exports(self):
        services = self._reload_services_package()

        self.assertNotIn("GenerationRequest", services.__dict__)
        self.assertNotIn("endohelper.core.services.generation_service", sys.modules)

        generation_request = services.GenerationRequest

        self.assertIn("GenerationRequest", services.__dict__)
        self.assertIn("endohelper.core.services.generation_service", sys.modules)
        self.assertIs(generation_request, services.GenerationRequest)

    def test_package_exposes_submodules_for_backwards_compat(self):
        services = self._reload_services_package()

        generation_service = services.generation_service
        bundle_common = services.bundle_common

        self.assertEqual(generation_service.__name__, "endohelper.core.services.generation_service")
        self.assertEqual(bundle_common.__name__, "endohelper.core.services.bundle_common")
        self.assertIs(services.GenerationRequest, generation_service.GenerationRequest)

    def test_package_exposes_profile_service_symbol_exports(self):
        services = self._reload_services_package()

        self.assertNotIn("endohelper.core.services.profile_service", sys.modules)

        available_profile_ids = services.available_profile_ids
        resolve_section_template_files = services.resolve_section_template_files
        resolve_section_module_files = services.resolve_section_module_files

        profile_service = importlib.import_module("endohelper.core.services.profile_service")

        self.assertIn("endohelper.core.services.profile_service", sys.modules)
        self.assertIs(available_profile_ids, profile_service.available_profile_ids)
        self.assertIs(
            resolve_section_template_files,
            profile_service.resolve_section_template_files,
        )
        self.assertIs(
            resolve_section_module_files,
            profile_service.resolve_section_module_files,
        )

    def test_package_exposes_protocol_service_symbol_exports(self):
        services = self._reload_services_package()

        self.assertNotIn("endohelper.core.services.protocol_service", sys.modules)

        base_defaults_key = services.BASE_DEFAULTS_KEY
        section_modules = services.SectionModules
        module_param_keys = services.module_param_keys
        extract_base_defaults = services.extract_base_defaults

        protocol_service = importlib.import_module("endohelper.core.services.protocol_service")

        self.assertIn("endohelper.core.services.protocol_service", sys.modules)
        self.assertIs(base_defaults_key, protocol_service.BASE_DEFAULTS_KEY)
        self.assertIs(section_modules, protocol_service.SectionModules)
        self.assertIs(module_param_keys, protocol_service.module_param_keys)
        self.assertIs(extract_base_defaults, protocol_service.extract_base_defaults)

    def test_package_dir_contains_all_exports(self):
        services = self._reload_services_package()

        exported_names = set(services.__all__)

        self.assertTrue(exported_names.issubset(set(dir(services))))

    def test_package_all_contract_resolves_every_export(self):
        services = self._reload_services_package()

        for export_name in services.__all__:
            with self.subTest(export_name=export_name):
                value = getattr(services, export_name)
                self.assertIs(value, getattr(services, export_name))

                if export_name in services._EXPORT_TO_MODULE:
                    module_name = services._EXPORT_TO_MODULE[export_name]
                    module = importlib.import_module(
                        f"endohelper.core.services.{module_name}"
                    )
                    self.assertIs(value, getattr(module, export_name))
                else:
                    self.assertIn(export_name, services._SUBMODULE_EXPORTS)
                    self.assertEqual(
                        value.__name__,
                        f"endohelper.core.services.{export_name}",
                    )


if __name__ == "__main__":
    unittest.main()
