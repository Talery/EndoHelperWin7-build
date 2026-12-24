from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Dict

from endohelper.core.protocol_modules import ModuleDef, module_is_insert
from endohelper.core.services.protocol_service import build_module_rows


class ProtocolModulesEditorRenderMixin:
    def _render_modules_checkboxes(self, section: str):
        frame = None
        defs: Dict[str, ModuleDef] = {}

        if section == "esophagus":
            frame = self.frm_esophagus_modules
            defs = self.esophagus_modules
        elif section == "stomach":
            frame = self.frm_stomach_modules
            defs = self.stomach_modules
        elif section == "duodenum":
            frame = self.frm_duodenum_modules
            defs = self.duodenum_modules

        self._clear_frame(frame)

        if section not in self.modules_vars:
            self.modules_vars[section] = {}

        if section not in self.module_param_vars:
            self.module_param_vars[section] = {}
        if section not in self._module_param_traces:
            self._module_param_traces[section] = {}
        if section not in self.module_param_entries:
            self.module_param_entries[section] = {}
        self.module_param_vars[section] = {}
        self._module_param_traces[section] = {}
        self.module_param_entries[section] = {}

        preselected = self.selected_modules.get(section, [])
        rows = build_module_rows(defs, preselected, self.module_params.get(section, {}) or {})
        self._set_modules_block_visibility(section, bool(defs))

        compact = getattr(self, "_compact", None)
        if compact is not None:
            compact.render_rows(section, rows)
            return

        if not defs:
            self.selected_modules[section] = []
            applied = getattr(self, "insert_modules_applied", {}) or {}
            if section in applied:
                applied[section] = []
            return

        insert_names = [name for name, md in defs.items() if module_is_insert(md)]
        body = ttk.Frame(frame)
        body.pack(fill="x")
        regular_count = 0
        for row_state in rows:
            if not bool(getattr(row_state, "is_insert", False)):
                regular_count += 1
        regular_col_count = (regular_count + self.REGULAR_MODULES_PER_COLUMN - 1) // self.REGULAR_MODULES_PER_COLUMN
        regular_cols = []
        for col_idx in range(regular_col_count):
            col_frame = ttk.Frame(body)
            col_padx = (0, 12) if col_idx < (regular_col_count - 1) else 0
            col_frame.pack(side="left", fill="y", padx=col_padx)
            regular_cols.append(col_frame)

        insert_col = None
        if insert_names:
            insert_col = ttk.Frame(body)
            insert_col.pack(side="left", fill="y", padx=((16 if regular_col_count else 0), 0))

        regular_index = 0
        for row_state in rows:
            name = row_state.name
            is_insert_mode = bool(getattr(row_state, "is_insert", False))
            if is_insert_mode:
                self.modules_vars[section].pop(name, None)
            else:
                if name not in self.modules_vars[section]:
                    self.modules_vars[section][name] = tk.BooleanVar(value=row_state.selected)
                else:
                    if row_state.selected:
                        self.modules_vars[section][name].set(True)

            if is_insert_mode and insert_col is not None:
                parent_col = insert_col
            else:
                col_index = self._regular_module_column_index(regular_index)
                if col_index >= len(regular_cols):
                    col_index = max(0, len(regular_cols) - 1)
                parent_col = regular_cols[col_index] if regular_cols else body
                regular_index += 1
            row = ttk.Frame(parent_col)
            row.pack(anchor="w", fill="x", pady=(0, 2) if is_insert_mode else 0)

            cb = None
            if is_insert_mode:
                ttk.Button(
                    row,
                    text="+",
                    width=2,
                    style="InsertSquare.TButton",
                    command=lambda s=section, n=name: self.on_insert_module_clicked(s, n),
                ).pack(side="left")
                ttk.Label(row, text=name).pack(side="left", padx=(6, 0))
            else:
                cb = ttk.Checkbutton(
                    row,
                    text=row_state.label,
                    variable=self.modules_vars[section][name],
                    command=lambda s=section: self.on_modules_changed(s),
                )
                cb.pack(side="left")

            if row_state.needs_cm:
                values_by_key = dict(row_state.param_values or ())
                vars_by_key = {}
                traces_by_key = {}
                holder = ttk.Frame(row)
                self.module_param_entries[section][name] = holder

                for idx, param_key in enumerate(row_state.param_keys or ("cm",)):
                    var = tk.StringVar(value=str(values_by_key.get(param_key, "") or ""))
                    vars_by_key[param_key] = var
                    ttk.Label(
                        holder,
                        text=str(param_key),
                    ).pack(side="left", padx=((6, 0) if idx == 0 else (4, 0)))
                    ent = ttk.Entry(holder, textvariable=var, width=6)
                    ent.pack(side="left", padx=(2, 0))

                    def _on_change(*_args, s=section, n=name, p=param_key, v=var, cb_ref=cb):
                        self._on_module_param_changed(s, n, p, v, cb_ref)

                    traces_by_key[param_key] = var.trace_add("write", _on_change)

                self.module_param_vars[section][name] = vars_by_key
                self._module_param_traces[section][name] = traces_by_key
                if cb is not None:
                    self._update_module_checkbox_label(cb, name)
                if is_insert_mode:
                    holder.pack(side="left", padx=(6, 0))
                elif self.modules_vars[section][name].get():
                    holder.pack(side="left")
            elif cb is not None:
                self._update_module_checkbox_label(cb, name)

        self.selected_modules[section] = [
            module_name
            for module_name in (self.selected_modules.get(section, []) or [])
            if module_name in self.modules_vars[section]
        ]
        self._sync_module_param_visibility(section)
