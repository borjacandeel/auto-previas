"""AutoPrevias — ejecutar algo lento (p. ej. una consulta al servidor) sin que la ventana se quede «No responde».

v6.7.3: la consulta va en un hilo aparte y mientras tanto se enseña un aviso «Un momento…» que sigue respondiendo.
Antes estas consultas se hacían en el hilo de la interfaz: con una conexión lenta la app parecía colgada.
"""
from __future__ import annotations

import threading


def run_busy(fn, text: str = "Un momento…", parent=None, delay_ms: int = 350):
    """Ejecuta `fn()` en un hilo y devuelve su resultado (o vuelve a lanzar su excepción).
    El aviso solo aparece si tarda más de `delay_ms` (en lo rápido no parpadea nada)."""
    from PySide6.QtCore import QEventLoop, QTimer, Qt
    from PySide6.QtWidgets import QApplication, QProgressDialog

    if QApplication.instance() is None:
        return fn()
    box: dict = {}
    done = threading.Event()

    def _work():
        try:
            box["res"] = fn()
        except BaseException as exc:          # se relanza en el hilo de la interfaz
            box["exc"] = exc
        finally:
            done.set()

    threading.Thread(target=_work, name="busy-task", daemon=True).start()
    loop = QEventLoop()
    poll = QTimer()
    poll.setInterval(40)
    poll.timeout.connect(lambda: loop.quit() if done.is_set() else None)
    dlg = None

    def _show():
        nonlocal dlg
        if done.is_set():
            return
        try:
            from src import i18n
            label = i18n.tr(text)
        except Exception:
            label = text
        dlg = QProgressDialog(label, "", 0, 0, parent)
        dlg.setWindowTitle("AutoPrevias")
        dlg.setCancelButton(None)
        dlg.setWindowModality(Qt.ApplicationModal)
        dlg.setMinimumDuration(0)
        dlg.setAutoClose(False)
        dlg.show()

    QTimer.singleShot(max(0, delay_ms), _show)
    poll.start()
    if not done.is_set():
        loop.exec()
    poll.stop()
    if dlg is not None:
        dlg.close()
        dlg.deleteLater()
    if "exc" in box:
        raise box["exc"]
    return box.get("res")
