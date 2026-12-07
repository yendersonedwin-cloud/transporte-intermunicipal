"""Fixtures y matriz de entrega para las pruebas R1 a R4."""

import pytest

from .r_scenario import build_r1_catalog


@pytest.fixture
def r1(db):
    """Prepara el viaje ficticio y las cuentas descritas en R1."""
    return build_r1_catalog()


def pytest_configure(config):
    """Registra los marcadores del plan de actividades."""
    config.addinivalue_line("markers", "r1: preparar casos y viaje ficticio")
    config.addinivalue_line("markers", "r2: capacidad, cantidad y concurrencia")
    config.addinivalue_line("markers", "r3: vencimiento automático")
    config.addinivalue_line("markers", "r4: interfaz de búsqueda y selección")


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """Imprime la matriz aprobada, fallida u omitida para compartir con D."""
    del exitstatus, config
    wanted = ("r1", "r2", "r3", "r4")
    rows = []
    for report in terminalreporter.stats.get("passed", []):
        if report.when == "call":
            rows.append((report.nodeid, "aprobado"))
    for report in terminalreporter.stats.get("failed", []):
        if report.when == "call":
            rows.append((report.nodeid, "fallido"))
    for report in terminalreporter.stats.get("skipped", []):
        rows.append((report.nodeid, "omitido"))
    relevant = [
        row
        for row in rows
        if any(
            f"::{marker}" in row[0] or f"/{marker}" in row[0] or f"test_{marker}" in row[0]
            for marker in wanted
        )
    ]
    if not relevant:
        relevant = rows
    terminalreporter.write_sep("=", "Matriz R1–R4 compra y reservas")
    for nodeid, status in sorted(relevant):
        terminalreporter.write_line(f"{status.upper():<10} {nodeid}")
