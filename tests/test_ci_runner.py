"""El lanzador de tests del CI (scripts/ci/run_tests.py) repite lo pendiente tras un cierre nativo de Qt, pero nunca
salta un test ni oculta un fallo de verdad."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNNER = ROOT / "scripts" / "ci" / "run_tests.py"

sys.path.insert(0, str(RUNNER.parent))
import run_tests  # noqa: E402


def test_parse_reconoce_resultados_y_el_test_que_estaba_en_marcha():
    lines = [
        "collecting ... collected 4 items",
        "tests/test_a.py::test_uno PASSED                         [ 25%]",
        "tests/test_a.py::test_dos[x] SKIPPED (motivo)            [ 50%]",
        "tests/test_a.py::test_enseña PASSED                      [ 60%]",
        "tests/test_b.py::test_tres ",
    ]
    res, current = run_tests.parse(lines)
    assert res == {"tests/test_a.py::test_uno": "PASSED", "tests/test_a.py::test_dos[x]": "SKIPPED",
                   "tests/test_a.py::test_enseña": "PASSED"}
    assert current == "tests/test_b.py::test_tres"


def test_parse_un_fallo_en_el_teardown_cuenta_como_fallo():
    res, current = run_tests.parse(["tests/t.py::test_x PASSED  [ 50%]", "tests/t.py::test_x ERROR  [ 50%]",
                                    "FAILED tests/t.py::test_y - AssertionError"])
    assert res == {"tests/t.py::test_x": "ERROR"} and current is None


def _suite(tmp_path, body):
    (tmp_path / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    d = tmp_path / "tests"
    d.mkdir()
    (d / "test_demo.py").write_text(body, encoding="utf-8")
    return subprocess.run([sys.executable, str(RUNNER), "tests"], cwd=tmp_path, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=180)


def test_tras_un_cierre_repite_el_test_cortado_y_los_pendientes(tmp_path):
    r = _suite(tmp_path, (
        "import os\nfrom pathlib import Path\n"
        "M = Path(__file__).parent.parent / 'ya_cerrado'\n"
        "def test_a():\n    pass\n"
        "def test_cierre_una_vez():\n"
        "    if not M.exists():\n        M.write_text('1')\n        os._exit(3)\n"
        "def test_despues():\n    pass\n"))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "cierre_una_vez PASSED" in r.stdout and "test_despues PASSED" in r.stdout
    assert r.stdout.count("test_a PASSED") == 1                       # lo ya terminado no se repite


def test_un_fallo_de_verdad_sigue_fallando(tmp_path):
    r = _suite(tmp_path, "def test_bien():\n    pass\n\ndef test_mal():\n    assert 1 == 2\n")
    assert r.returncode != 0
    assert "test_mal" in r.stdout


def test_si_se_cierra_siempre_acaba_fallando(tmp_path):
    r = _suite(tmp_path, "import os\n\ndef test_siempre():\n    os._exit(3)\n")
    assert r.returncode != 0
    assert "Demasiados cierres" in r.stdout


def test_si_se_cuelga_lo_corta_y_repite_lo_pendiente(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTOPREVIAS_CI_HANG_SEC", "6")
    r = _suite(tmp_path, (
        "import time\nfrom pathlib import Path\n"
        "M = Path(__file__).parent.parent / 'ya_colgado'\n"
        "def test_a():\n    pass\n"
        "def test_cuelgue_una_vez():\n"
        "    if not M.exists():\n        M.write_text('1')\n        time.sleep(120)\n"
        "def test_despues():\n    pass\n"))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "parece colgado" in r.stdout
    assert "cuelgue_una_vez PASSED" in r.stdout and "test_despues PASSED" in r.stdout
