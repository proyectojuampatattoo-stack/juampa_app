from app.services import dashboard as dash_svc
from app.services import reactivaciones as reactivaciones_svc


def test_obtener_proximas_sesiones_incluye_reagendada(mock_db):
    conn, cur = mock_db
    user = {"rol": "dueno", "id_usuario": "11111111-1111-1111-1111-111111111111"}
    dash_svc.obtener_proximas_sesiones(conn, user)
    sql = cur.execute.call_args[0][0]
    assert "'Reagendada'" in sql


def test_generar_pendientes_incluye_reagendada(mock_db):
    conn, cur = mock_db
    user = {"id_usuario": "11111111-1111-1111-1111-111111111111", "rol": "dueno"}
    reactivaciones_svc.generar_pendientes(conn, user)
    sql_completo = " ".join(str(call[0][0]) for call in cur.execute.call_args_list)
    assert "IN ('Agendada', 'Reagendada')" in sql_completo
