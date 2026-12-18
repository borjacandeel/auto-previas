"""AutoPrevias — ejecuta la suite de tests en el CI resistiendo los cierres nativos de Qt del runner.

En el runner de Windows (sin pantalla ni tarjeta de sonido) Qt a veces se cierra de golpe («access violation») en un
test de interfaz cualquiera: pytest muere sin informe y el trabajo falla aunque ningún test haya fallado de verdad.

Este script lanza `pytest -v`; si el proceso muere SIN terminar (no escribe su informe JUnit), vuelve a lanzar SOLO los
tests que no llegaron a acabar, incluido el que estaba en marcha (que se repite, no se salta). Un fallo de verdad
(FAILED/ERROR) sigue haciendo fallar el trabajo. Como mucho se reintenta `MAX_CRASHES` veces.

Uso:  python scripts/ci/run_tests.py [argumentos de pytest...]   (por defecto: tests)
"""
from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

MAX_CRASHES = 3
STACK_DUMP_SEC = 240            # un test que tarda más: pytest vuelca dónde está cada hilo (para el diagnóstico)
HANG_SEC = int(os.environ.get("AUTOPREVIAS_CI_HANG_SEC", "600"))   # sin salida tanto tiempo: colgado → se corta
HANG_RC = 124
_RESULT = re.compile(r"^(?P<node>\S+::\S+) (?P<res>PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b")
_START = re.compile(r"^(?P<node>\S+::\S+)")
_BAD = {"FAILED", "ERROR"}


def _run(args: list[str], done_file: Path | None, junit: Path) -> tuple[int, list[str]]:
    cmd = [sys.executable, "-m", "pytest", *args, "-v", "-p", "no:cacheprovider", f"--junitxml={junit}",
           "-o", f"faulthandler_timeout={STACK_DUMP_SEC}"]
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"                   # mismos nombres de test al leerlos (Windows usa cp1252)
    env["PYTHONUNBUFFERED"] = "1"                       # cada línea sale al momento: se ve dónde se quedó
    if done_file is not None:
        here = str(Path(__file__).resolve().parent)
        env["PYTHONPATH"] = here + os.pathsep + env.get("PYTHONPATH", "")
        env["AUTOPREVIAS_CI_SKIP_DONE"] = str(done_file)
        cmd[3:3] = ["-p", "skip_done"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                            text=True, encoding="utf-8", errors="replace")
    lines: list[str] = []
    q: queue.Queue = queue.Queue()

    def _reader():
        assert proc.stdout is not None
        for ln in proc.stdout:
            q.put(ln)
        q.put(None)

    threading.Thread(target=_reader, daemon=True).start()
    last = time.monotonic()
    while True:
        try:
            line = q.get(timeout=5)
        except queue.Empty:
            if time.monotonic() - last > HANG_SEC:          # colgado: se corta y se trata como un cierre
                print(f"\n[run_tests] Sin salida en {HANG_SEC} s: pytest parece colgado; se corta.", flush=True)
                proc.kill()
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    pass
                return HANG_RC, lines
            continue
        if line is None:
            break
        last = time.monotonic()
        sys.stdout.write(line)
        sys.stdout.flush()
        lines.append(line.rstrip("\r\n"))
    return proc.wait(), lines


def parse(lines: list[str]) -> tuple[dict[str, str], str | None]:
    """(resultados por test, test que estaba en marcha cuando murió el proceso o None)."""
    results: dict[str, str] = {}
    current = None
    for line in lines:
        m = _RESULT.match(line)
        if m:
            node, res = m.group("node").strip(), m.group("res")
            if results.get(node) not in _BAD:          # si falló en una fase (p. ej. teardown) se queda como fallo
                results[node] = res
            current = None
            continue
        m = _START.match(line)
        if m:
            current = m.group("node")
    if current in results:
        current = None
    return results, current


def junit_failures(junit: Path) -> tuple[int, int] | None:
    """(tests, fallos + errores) según el informe JUnit, o None si no se puede leer."""
    try:
        import xml.etree.ElementTree as ET
        root = ET.parse(junit).getroot()
        suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
        tests = sum(int(x.get("tests", 0)) for x in suites)
        bad = sum(int(x.get("failures", 0)) + int(x.get("errors", 0)) for x in suites)
        return tests, bad
    except Exception:
        return None


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(errors="replace")          # la consola del runner de Windows no admite todo
    except Exception:
        pass
    args = argv or ["tests"]
    tmp = Path(tempfile.mkdtemp(prefix="ap_ci_"))
    done: dict[str, str] = {}
    crashes = 0
    attempt = 0
    while True:
        attempt += 1
        junit = tmp / f"junit_{attempt}.xml"
        done_file = None
        if done:
            done_file = tmp / f"done_{attempt}.txt"
            done_file.write_text("\n".join(done), encoding="utf-8")
        rc, lines = _run(args, done_file, junit)
        results, current = parse(lines)
        done.update({k: v for k, v in results.items() if done.get(k) not in _BAD})
        if junit.exists():                                   # pytest llegó al final de la sesión
            failed = sorted(k for k, v in done.items() if v in _BAD)
            jr = junit_failures(junit)
            if failed or (jr is not None and jr[1] > 0):
                print(f"\n[run_tests] Tests que fallaron ({len(failed)}):", flush=True)
                for k in failed:
                    print(f"  - {k}", flush=True)
                return rc or 1
            if jr is None or rc == 0:
                return rc
            if rc == 5 and attempt == 1:                     # no había ningún test
                return rc
            if rc != 5:                                      # todo pasó y Qt se cerró de golpe al salir
                print(f"\n[run_tests] Todos los tests terminaron bien; pytest se cerró al salir (código {rc}).",
                      flush=True)
            if crashes:
                print(f"\n[run_tests] OK tras {crashes} cierre(s) nativo(s) de Qt (tests repetidos, ninguno saltado).",
                      flush=True)
            return 0
        crashes += 1
        print(f"\n[run_tests] pytest se cerró de golpe o se colgó (código {rc}) durante: {current or 'desconocido'}", flush=True)
        if crashes > MAX_CRASHES:
            print(f"[run_tests] Demasiados cierres seguidos ({crashes}): se da por fallido.", flush=True)
            return rc or 1
        if current is None and not results:
            print("[run_tests] No terminó ningún test: no se reintenta.", flush=True)
            return rc or 1
        print(f"[run_tests] Se repiten los tests pendientes (intento {attempt + 1}).\n", flush=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
