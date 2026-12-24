from tkinter import ttk


def handle_defaults_double_click(tab, event, *, ui) -> None:
    region = tab.tree.identify("region", event.x, event.y)
    if region != "cell":
        return
    row_id = tab.tree.identify_row(event.y)
    col = tab.tree.identify_column(event.x)
    if not row_id:
        return

    bbox = tab.tree.bbox(row_id, col)
    if not bbox:
        return
    x, y, w, h = bbox

    values = list(tab.tree.item(row_id, "values"))
    cur_field = values[0]
    cur_value = values[1]

    if tab._edit_entry is not None:
        try:
            tab._edit_entry.destroy()
        except Exception:
            pass
        tab._edit_entry = None

    sec = tab._selected_section()
    vars_list = tab.available_vars_by_section.get(sec, []) or []

    if col == "#1":
        cmb = ttk.Combobox(tab.tree, values=vars_list, state="normal")
        cmb.set(cur_field)
        cmb.place(x=x, y=y, width=w, height=h)
        cmb.focus_set()
        tab._edit_entry = cmb

        def commit_field(_=None):
            new_field = (cmb.get() or "").strip()
            if not new_field:
                try:
                    cmb.destroy()
                except Exception:
                    pass
                tab._edit_entry = None
                return

            section_defaults = tab.data.get(sec, {}) or {}
            old = cur_field
            val = section_defaults.get(old, "")
            if new_field != old:
                if new_field in section_defaults:
                    tab.owner._set_status(ui["field_exists"], ok=False)
                else:
                    section_defaults.pop(old, None)
                    section_defaults[new_field] = val
                    tab.data[sec] = section_defaults
                    tab.refresh_table()
                    tab.owner.mark_dirty(tab.TAB_ID)
                    tab.owner._set_status(
                        ui["field_renamed"].format(section=sec, old=old, new=new_field),
                        ok=True,
                    )

            try:
                cmb.destroy()
            except Exception:
                pass
            tab._edit_entry = None

        cmb.bind("<Return>", commit_field)
        cmb.bind("<Escape>", lambda _e: (cmb.destroy(), setattr(tab, "_edit_entry", None)))
        cmb.bind("<FocusOut>", commit_field)
        return

    entry = ttk.Entry(tab.tree)
    entry.insert(0, cur_value)
    entry.select_range(0, "end")
    entry.focus_set()
    entry.place(x=x, y=y, width=w, height=h)
    tab._edit_entry = entry

    def commit_value(_=None):
        new_val = entry.get()
        section_defaults = tab.data.get(sec, {}) or {}
        section_defaults[cur_field] = new_val
        tab.data[sec] = section_defaults
        tab.refresh_table()
        tab.owner.mark_dirty(tab.TAB_ID)

        try:
            entry.destroy()
        except Exception:
            pass
        tab._edit_entry = None
        tab.owner._set_status(
            ui["field_updated"].format(section=sec, field=cur_field),
            ok=True,
        )

    entry.bind("<Return>", commit_value)
    entry.bind("<Escape>", lambda _e: (entry.destroy(), setattr(tab, "_edit_entry", None)))
    entry.bind("<FocusOut>", commit_value)
