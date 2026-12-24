"""Проверка рабочего окна на синтетических данных в тестовой ветке Windows."""
import os
import traceback
from pathlib import Path
from tkinter import messagebox

from endohelper.app import create_app


def capture(app, name=None):
    # Снимаем только клиентскую область тестового окна без рабочего стола.
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    import win32con
    import struct
    import zlib
    import win32gui
    import ctypes as ct

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    w, h = app.winfo_width(), app.winfo_height()
    hwnd = app.winfo_id()
    handle = win32gui.GetDC(hwnd)
    gdi = ct.windll.gdi32
    ptr = ct.c_void_p
    gdi.CreateCompatibleDC.restype = gdi.CreateCompatibleBitmap.restype = ptr
    gdi.SelectObject.restype = ptr
    dc = ptr(handle)
    mem = ptr(gdi.CreateCompatibleDC(dc))
    bitmap = ptr(gdi.CreateCompatibleBitmap(dc, w, h))
    old = ptr(gdi.SelectObject(mem, bitmap))
    try:
        if not gdi.BitBlt(mem, 0, 0, w, h, dc, 0, 0, win32con.SRCCOPY):
            raise OSError("BitBlt")
        gdi.SelectObject(mem, old)
        info = struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ct.create_string_buffer(w * h * 4)
        if gdi.GetDIBits(mem, bitmap, 0, h, buf, ct.create_string_buffer(info), 0) != h:
            raise OSError("GetDIBits")
        data = buf.raw
        rows = []
        for i in range(h):
            line = data[i * w * 4:(i + 1) * w * 4]
            rgb = bytearray(w * 3)
            rgb[0::3], rgb[1::3], rgb[2::3] = line[2::4], line[1::4], line[0::4]
            rows.append(b"\0" + rgb)
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b"")
        folder = Path("compact-test")
        folder.mkdir(exist_ok=True)
        (folder / ((name or str(app.profile_var.get())) + ".png")).write_bytes(png)
    finally:
        gdi.DeleteDC(mem)
        gdi.DeleteObject(bitmap)
        win32gui.ReleaseDC(hwnd, handle)


def check_dialogs(app, operation):
    import shutil
    import tempfile
    from endohelper.ui.windows_settings_hub import SettingsHubWindow
    from endohelper.ui.protocol_editor import ProtocolEditorWindow

    saved = []
    values = app.menu_controller._collect_settings_hub_values()
    hub = SettingsHubWindow(app, values, on_apply=saved.append,
                            mode_kind="operation" if operation else "endoscopy",
                            profile_label=app._get_active_profile_button_label())
    hub.update()
    assert hub._compact_dialog and hub.winfo_width() <= 1000 and hub.winfo_height() <= 660
    for page in hub._notebook.tabs():
        hub._notebook.select(page)
        hub.update()
        assert hub.apply_button.winfo_ismapped()
        assert hub.apply_button.winfo_rooty() + hub.apply_button.winfo_height() <= hub.winfo_rooty() + hub.winfo_height()
    hub._notebook.select(hub._tab_data)
    hub.update()
    capture(hub, "settings-op" if operation else "settings")
    hub._search_var.set("согласие")
    hub.update()
    assert hub._path_entries["consent_template_path"].winfo_ismapped()
    hub._search_var.set("")
    old = hub.conclusion_dragdrop_enabled_var.get()
    hub.conclusion_dragdrop_enabled_var.set(not old)
    assert hub._is_dirty()
    hub.apply_button.invoke()
    assert saved and saved[-1]["conclusion_dragdrop_enabled"] != old and not hub._is_dirty()
    from unittest.mock import patch
    assert hub.update_button.winfo_ismapped()
    with patch("endohelper.ui.online_updates.check_for_online_updates") as check:
        hub.update_button.invoke()
        app.update()
        check.assert_called_once_with(app)

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "texts"
        shutil.copytree(app.texts_dir_var.get(), folder)
        changes = []
        editor = ProtocolEditorWindow(app, str(folder), on_saved=lambda: changes.append(True))
        editor.update()
        assert editor._compact_dialog
        if not operation:
            visible = [t for t in editor.nb.tabs() if editor.nb.tab(t, "state") == "normal"]
            assert len(visible) == 3 and str(editor.exam_tab.frame) in visible
            editor._toggle_advanced_tabs()
            assert all(editor.nb.tab(t, "state") == "normal" for t in editor.nb.tabs())
        for tab in editor._tabs:
            editor.nb.select(tab.frame)
            editor.update()
            assert editor.save_button.winfo_ismapped()
            assert tab.frame.winfo_height() >= 400
            capture(editor, type(tab).__name__)
            if tab is editor.operation_bases_tab:
                assert tab.txt_medical_devices.winfo_height() >= 44
            if tab is editor.templates_tab:
                assert tab.txt_body.winfo_height() >= 225
            if tab is editor.modules_tab:
                assert tab.txt_value.winfo_height() >= 110
        if not operation:
            for tab, widget in [(editor.templates_tab, editor.templates_tab.txt_body),
                                (editor.modules_tab, editor.modules_tab.txt_value)]:
                editor.nb.select(tab.frame)
                editor.update()
                assert tab.current_key
                widget.insert("end", " TEST-COMPACT-3")
                editor.mark_dirty(tab.TAB_ID)
                if tab is editor.modules_tab:
                    tab._on_patch_form_changed()
                editor.save_button.invoke()
                editor.update()
                assert tab.TAB_ID not in editor._dirty_tabs
                tab.load_file()
                assert "TEST-COMPACT-3" in widget.get("1.0", "end"), tab.TAB_ID
            assert len(changes) == 2
            # Две правки до одного сохранения. Повторное чтение с диска должно вернуть обе.
            tab = editor.modules_tab
            assert len(tab.mod_items_order) >= 2
            tab.ent_concl.insert("end", " FIRST-EDIT")
            editor.mark_dirty(tab.TAB_ID)
            tab._select_list_index(1)
            tab.lst.event_generate("<<ListboxSelect>>")
            editor.update()
            assert tab.current_key == tab.mod_items_order[1]
            tab.ent_concl.insert("end", " SECOND-EDIT")
            editor.save_button.invoke()
            tab.load_file()
            assert "FIRST-EDIT" in tab.ent_concl.get()
            tab._select_list_index(1)
            tab.lst.event_generate("<<ListboxSelect>>")
            editor.update()
            assert "SECOND-EDIT" in tab.ent_concl.get()
            assert len(changes) == 3
            # Неверное имя не должно приводить к записи или сообщению об успехе.
            tab.ent_name.delete(0, "end")
            editor.mark_dirty(tab.TAB_ID)
            editor.save_button.invoke()
            assert not editor._last_status_ok and len(changes) == 3
            assert tab.TAB_ID in editor._dirty_tabs
            print("DIALOGS: multi-edit and invalid input checked", flush=True)
        print("DIALOGS", editor.winfo_geometry(), "operation", operation, flush=True)
        editor.destroy()
        app.update()


def check_smart(app):
    from unittest.mock import patch
    import tkinter as tk
    from endohelper.ui.finding_hit import finding_at

    ui = app._compact
    session = ui.drafts
    previous_no = app.study_no_var.get()
    app.study_no_var.set("111")
    app._cancel_pending_study_lookup()
    app.reset_protocol_defaults()
    app.update()
    session.found("test.xlsx", "111", "Test", False, "Test A", "01.01.1990")
    app.update()
    assert session.identity()
    assert not ui.review.inspect(), ui.review.inspect()
    first = session.identity()
    form = ui.side.open_form("stomach", "Эрозии")
    app.update()
    assert form.special and form.apply["state"] == "disabled"
    for key, value in dict(site="В теле желудка", count="Множественные", cm="0.4",
                           shape="округлой формы", bed="с фибрином на дне").items():
        form.fields[key].set(value)
    app.update()
    assert form.apply["state"] == "normal"
    capture(form, "form")
    form.apply.invoke()
    app.update()
    data = {s: ui.editor.read(s) for s in app._sections()}
    conclusion = app.protocol_get_conclusion_text()
    assert "В теле желудка множественные эрозии" in data["stomach"]
    assert "0,4 см" in data["stomach"]
    assert "Эрозивная" in conclusion
    assert not ui.review.inspect(), ui.review.inspect()
    # Проверяем меню на добавленном фрагменте. Нельзя заменить фразу вне основы.
    start = ui.editor.search("0,4 см", "stomach_start", stopindex="stomach_end")
    assert start
    offset = len(ui.editor.get("stomach_start", start))
    assert finding_at(app, "stomach", offset) == ("Эрозии", 0)
    ui.editor.tag_add("sel", start, start + "+6c")
    menu = tk.Menu(app, tearoff=0)
    ui._selection_actions(menu)
    menu.invoke("Сделать число изменяемым…")
    app.update()
    dialog = app.grab_current()
    dialog.name_var.set("Проба замены")
    dialog.save_button.invoke()
    assert dialog.winfo_exists() and dialog.error_label.cget("text")
    dialog.cancel_button.invoke()
    menu.invoke("Создать находку…")
    app.update()
    dialog = app.grab_current()
    assert dialog.variable_check.winfo_ismapped()
    dialog.variable_check.invoke()
    capture(dialog, "inline")
    dialog.cancel_button.invoke()
    menu.destroy()
    ui.editor.tag_remove("sel", "1.0", "end")
    assert {s: ui.editor.read(s) for s in app._sections()} == data
    assert app.protocol_get_conclusion_text() == conclusion
    ui.editor.insert("stomach_end", " Проверка 121.")
    app.update()
    session.changed()
    assert "Проверка 121" in ui.editor.read("stomach")
    # Сценарий проверки при эрозиях и пустом заключении до сброса на первом пациенте.
    app.protocol_mark_conclusion_manual_override()
    app.protocol_set_conclusion_text("")
    ui.editor.insert("stomach_end", " Размер до [cm] см. Размер до [cm] см.")
    app.update()
    issues = ui.review.inspect()
    assert {"field", "duplicate", "mismatch"}.issubset({x.code for x in issues}), issues
    assert not any(x.code == "label" for x in issues), issues
    panel = ui.review.dialog(issues, "Печатать")
    app.update()
    capture(panel, "review")
    panel.destroy()
    with patch.object(ui.review, "run", return_value=False) as check:
        app.print_last()
        app.generate()
        assert check.call_count == 2
    app.study_no_var.set("222")
    app._cancel_pending_study_lookup()
    session.found("test.xlsx", "222", "Test", False, "Test B", "01.01.1991")
    app.update()
    assert session.mismatch()
    assert session.identity() and session.identity() != first
    assert ui.review.inspect()[0].code == "patient"
    app.reset_protocol_defaults()
    app.study_no_var.set("111")
    app._cancel_pending_study_lookup()
    session.found("test.xlsx", "111", "Test", False, "Test A", "01.01.1990")
    app.update()
    assert "Проверка 121" not in ui.editor.read("stomach")
    assert "Эрозивная" not in app.protocol_get_conclusion_text()
    assert not list(Path(os.environ["LOCALAPPDATA"]).rglob("*.ehdraft"))
    form = ui.side.open_form("duodenum", "Эрозии ДПК")
    assert form.special
    for k, v in dict(site="В луковице ДПК", count="Одна", cm="0,3").items():
        form.fields[k].set(v)
    form.apply.invoke()
    app.update()
    assert "одна эрозия размером до 0,3 см" in ui.editor.read("duodenum")
    assert not ui.review.inspect(), ui.review.inspect()
    app.reset_protocol_defaults()
    app.study_no_var.set(previous_no)
    app.reset_protocol_defaults()
    app.update()
    print("SMART: review, constructor and patient isolation OK", flush=True)


def check_toolbar(app, operation):
    buttons = [app.btn_preview, app.btn_generate, app.btn_print]
    if not operation:
        buttons[:0] = [app._compact.reset, app.btn_consent]
    assert getattr(app, "chk_auto_conclusion", None) is None
    assert app.auto_conclusion_var.get()
    assert app.study_lookup_label.winfo_width() >= 130, app.study_lookup_label.winfo_geometry()
    right = app.study_lookup_label.winfo_rootx() + app.study_lookup_label.winfo_width()
    mid = app.ent_no.winfo_rooty() + app.ent_no.winfo_height() // 2
    for button in buttons:
        assert button.winfo_ismapped() and button.winfo_rootx() >= right
        assert button.winfo_rooty() <= mid < button.winfo_rooty() + button.winfo_height()
        right = button.winfo_rootx() + button.winfo_width()
    assert right <= app.winfo_rootx() + app.winfo_width()


def check():
    import tempfile
    from unittest.mock import patch

    errors = []

    def unexpected(*args, **kwargs):
        raise AssertionError("Unexpected dialog: " + str(args[:1]))

    messagebox.showerror = messagebox.showwarning = unexpected
    messagebox.askyesno = lambda *a, **k: True
    with tempfile.TemporaryDirectory() as local_data, patch.dict(os.environ, {"LOCALAPPDATA": local_data}):
        _check_running_app(local_data, errors)


def _check_running_app(local_data, errors):
    def failed(*args):
        errors.append(args)
        traceback.print_exception(*args)

    app = create_app()
    app.report_callback_exception = failed
    try:
        app.state("normal")
        app.geometry("1000x660+0+0")
        app.update()
        ui = app._compact
        # Загрузка старой настройки с отключённым автозаключением.
        app.auto_conclusion_var.set(False)
        assert app.auto_conclusion_var.get()
        check_dialogs(app, False)
        check_smart(app)
        for profile in ("gastroscopy", "colonoscopy", "bronchoscopy", "operation", "gastroscopy"):
            if app.profile_var.get() != profile:
                app.switch_profile(profile)
            app.state("normal")
            app.geometry("1000x660+0+0")
            app.update()
            assert app.profile_var.get() == profile, profile
            app.update_idletasks()
            print("COMPACT", profile, app.winfo_geometry(),
                  "editor", ui.editor.winfo_geometry(), "findings", ui.side.inner.winfo_reqheight(),
                  ui.side.canvas.winfo_height(), "conclusion", app.txt_conclusion.winfo_geometry(),
                  "actions", app.btn_print.winfo_geometry(), flush=True)
            check_toolbar(app, profile == "operation")
            assert app.txt_conclusion.winfo_ismapped()
            if profile == "operation":
                check_dialogs(app, True)
                assert not ui.editor.winfo_ismapped()
                assert app.ent_operation_assistant.winfo_ismapped()
                assert app.txt_operation_course.winfo_ismapped()
            else:
                assert ui.editor.winfo_ismapped() and ui.editor.winfo_height() >= 315
                assert tuple(ui.editor.titles) == app._sections()
                assert app.btn_consent.winfo_ismapped()
                for key in app._sections():
                    assert ui.editor.read(key).strip() == app.protocol_build_section_text(key).strip(), key
            if profile == "colonoscopy":
                values = {"level": "сигмовидной кишки", "reason": "Проверка"}
                assert ui.side.change_parameter("duodenum", "__incomplete__", values)
                assert "до сигмовидной кишки" in ui.editor.read("duodenum")
                assert not app.protocol_build_conclusion_text()
                ui.side.choose_variant("duodenum", "ТОПК")
                assert "терминального" in ui.editor.read("duodenum")
                assert ui.side.change_parameter("duodenum", "__incomplete__", values)
                assert "Проверка" in ui.editor.read("duodenum")
                ui.side.choose_variant("duodenum", "Купол")
                assert "до купола" in ui.editor.read("duodenum")
                assert {"Эрозии", "Язвы"} <= set(app.stomach_modules)
                assert {"Эрозии", "Язвы"} <= set(app.esophagus_modules)
                win = ui.side.open_instances("stomach", "Дивертикулы", app.stomach_modules["Дивертикулы"].form)
                app.update()
                win.variables["site"].set("В сигмовидной кишке")
                win.variables["amount"].set("множественные дивертикулы")
                win.variables["cm"].set("0,5")
                app.update()
                capture(win, "diverticula")
                win._apply()
                app.update()
                assert "В сигмовидной кишке — множественные дивертикулы размером до 0,5 см." in ui.editor.read("stomach")
                assert "В сигмовидной кишке — множественные дивертикулы." in app.protocol_build_conclusion_text()
            if profile == "bronchoscopy":
                ui.side.choose_variant("esophagus", "Через ТСТ")
                assert "через ТСТ" in ui.editor.read("esophagus")
                assert "трансназально" not in ui.editor.read("esophagus")
            if profile == "gastroscopy":
                app.reset_protocol_defaults()
                app.update()
                initial = app.collect_protocol_texts()
                assert all(initial[k] for k in ("EsophagusText", "StomachText", "DuodenumText"))
                ui.side._toggle("stomach", "Рефлюкс")
                # Дождаться обычной отложенной реакции на изменение находок.
                app.after(450, app.quit)
                app.mainloop()
                after = app.collect_protocol_texts()
                assert after["StomachText"] != initial["StomachText"]
                assert after["EsophagusText"] == initial["EsophagusText"]
                assert after["DuodenumText"] == initial["DuodenumText"]
                assert after["ConclusionText"] and after["ConclusionText"] != initial["ConclusionText"]
                height = ui.editor.winfo_height()
                caption = app.study_lookup_caption_var.get()
                app.study_lookup_caption_var.set("Пациент: Учебная запись для проверки длинной строки")
                app.update()
                check_toolbar(app, False)
                assert ui.editor.winfo_height() == height
                assert app.study_lookup_label.winfo_reqheight() <= app.study_lookup_label.winfo_height()
                app.study_lookup_caption_var.set(caption)
                app.update()
                capture(app)
                ui.editor.insert("stomach_end", "\nCHECK-123")
                ui.side._toggle("stomach", "Рефлюкс")
                app.update()
                assert "CHECK-123" in app.collect_protocol_texts()["StomachText"]
                app.reset_protocol_defaults()
                ui.side._toggle("stomach", "Эрозии")
                params = app.module_param_vars["stomach"]["Эрозии"]
                params["cm"].set("0,4")
                app.update()
                assert "0,4" in app.collect_protocol_texts()["StomachText"]
                app.reset_protocol_defaults()
                ui.toggle_panel()
                app.update()
                assert not ui.side.winfo_ismapped()
                ui.toggle_panel()
            else:
                capture(app)
            assert not errors, errors
            print("Checked", profile, flush=True)
    finally:
        app._on_close()
        app.mainloop()
        print("Closed application", flush=True)
        assert not list(Path(local_data).rglob("*.ehdraft"))
        assert not errors, errors


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("Run in an isolated CI checkout only")
    try:
        check()
    except Exception:
        print(ascii(traceback.format_exc()), flush=True)
        raise
