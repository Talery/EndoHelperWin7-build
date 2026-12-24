from endohelper.app import main

if __name__ == "__main__":
    import os
    import sys

    if getattr(sys, "frozen", False):
        import multiprocessing

        multiprocessing.freeze_support()
        # Тестовая сборка не должна перехватывать отложенные обновления рабочей версии.
        os.environ["ENDOHELPER_UPDATE_DIR"] = os.path.join(
            os.path.dirname(sys.executable), "compact-test-updates"
        )
    raise SystemExit(main())
