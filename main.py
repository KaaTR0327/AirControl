"""Launch AirControl. --self-check is non-interactive and never opens a camera."""
import os
import sys


def main() -> int:
    if sys.version_info[:2] != (3, 11):
        sys.exit("AirControl requires Python 3.11. Run setup.bat, then run.bat.")
    check = "--self-check" in sys.argv
    if check:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from utils.logger import configure, log

    configure()
    try:
        from PyQt6.QtWidgets import QApplication
        from ui.main_window import MainWindow
        app = QApplication(sys.argv)
        app.setApplicationName("AirControl")
        app.setStyle("Fusion")
        window = MainWindow()
        if check:
            from core.hand_detector import HandDetector
            from pycaw.pycaw import AudioUtilities
            from PyQt6.QtMultimedia import QMediaDevices
            import numpy as np
            detector = HandDetector()
            try:
                detector.detect(np.zeros((240, 320, 3), np.uint8), 1.0, True)
            finally:
                detector.close()
            window.show()
            app.processEvents()
            window.close()
            log.info("Offline self-check passed")
            return 0
    except Exception as error:
        log.error("Initialization failed: %s", type(error).__name__)
        if check:
            if sys.stderr:
                import traceback
                traceback.print_exc()
            return 1
        message = (f"AirControl could not start ({type(error).__name__}). "
                   "Run setup.bat or reinstall the complete application folder.")
        if getattr(sys, "frozen", False):
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, "AirControl", 0x10)
        else:
            print(message, error, file=sys.stderr)
        return 1

    def exception_handler(kind, value, trace):
        log.error("Unexpected failure: %s", kind.__name__)
        window.emergency_stop()
        window.warn("Control stopped after an unexpected error. Restart the application.")

    sys.excepthook = exception_handler
    app.aboutToQuit.connect(window.manager.stop)
    window.register_keys()
    window.show()
    log.info("Application started")
    try:
        return app.exec()
    finally:
        window.manager.stop()
        if window.worker:
            window.worker.stop()
            window.worker.wait()
        log.info("Application exited")


if __name__ == "__main__":
    sys.exit(main())
