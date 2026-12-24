import inspect
from typing import Callable, Dict, Optional


def _supports_named_fill_call(fn: Callable) -> Optional[bool]:
    # Determine whether callable supports named args template_path/output_path/fields.
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return None

    params = sig.parameters.values()
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params):
        return True

    names = set(sig.parameters.keys())
    return {"template_path", "output_path", "fields"}.issubset(names)


def fill_template_document(
    template_path: str,
    output_path: str,
    fields: Dict[str, str],
    fill_func: Optional[Callable] = None,
) -> None:
    fn = fill_func
    if fn is None:
        from endohelper.word.engine_word import fill_template_word

        fn = fill_template_word

    named_supported = _supports_named_fill_call(fn)
    if named_supported is True:
        fn(template_path=template_path, output_path=output_path, fields=fields)
        return
    if named_supported is False:
        fn(template_path, output_path, fields)
        return

    # Fallback for callables without reliable signature introspection.
    try:
        fn(template_path, output_path, fields)
    except TypeError as original_error:
        try:
            fn(template_path=template_path, output_path=output_path, fields=fields)
        except TypeError:
            raise original_error


def preview_template_document(
    template_path: str,
    fields: Dict[str, str],
    preview_func: Optional[Callable] = None,
) -> None:
    fn = preview_func
    if fn is None:
        from endohelper.word.engine_word import preview_template_word

        fn = preview_template_word
    fn(template_path, fields)


def print_document_with_dialog(
    path: str,
    print_func: Optional[Callable] = None,
) -> None:
    fn = print_func
    if fn is None:
        from endohelper.word.engine_word import print_dialog_for_file

        fn = print_dialog_for_file
    fn(path)


def print_template_with_dialog(template_path: str, fields: Dict[str, str]) -> bool:
    """Fill a template and request the editor's print dialog."""
    from endohelper.word.engine_word import _print_dialog_for_template

    return _print_dialog_for_template(template_path, fields)
