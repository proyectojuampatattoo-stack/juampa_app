import pytest
from unittest.mock import MagicMock, patch

from backend.app.services.usuarios import (
    listar_usuarios,
    crear_usuario,
    editar_usuario,
    cambiar_clave,
    crear_solicitud_clave,
    listar_solicitudes,
    resolver_solicitud,
)


@pytest.fixture
def mock_db():
    conn = MagicMock()
    # Configurar cursor para que funcione con 'with db.cursor() as cur:'
    # El cursor es un MagicMock que también funciona como context manager
    cursor_mock = MagicMock()
    cursor_mock.__enter__.return_value = cursor_mock
    cursor_mock.__exit__.return_value = None
    cursor_mock.execute = MagicMock()
    cursor_mock.fetchone = MagicMock()
    cursor_mock.fetchall = MagicMock()
    conn.cursor.return_value = cursor_mock
    return conn


@pytest.fixture
def dueño():
    return {"rol": "dueno", "id_usuario": "u-dueno-001"}


@pytest.fixture
def tatuador():
    return {"rol": "tatuador", "id_usuario": "u-tat-001"}


@pytest.fixture
def cliente():
    return {"rol": "cliente", "id_usuario": "u-cliente-001"}


@pytest.fixture
def mock_requests_post():
    with patch("backend.app.services.usuarios.requests.post") as mock:
        yield mock


@pytest.fixture
def mock_requests_put():
    with patch("backend.app.services.usuarios.requests.put") as mock:
        yield mock


class TestListarUsuarios:
    def test_lista_por_dueño(self, mock_db, dueño):
        mock_db.cursor().fetchall.return_value = []
        result = listar_usuarios(mock_db, dueño)
        assert result == []

    def test_deniega_para_no_dueño(self, mock_db, cliente):
        with pytest.raises(ValueError, match="Solo el dueño"):
            listar_usuarios(mock_db, cliente)


class TestCrearUsuario:
    def test_crea_usuario_y_db(self, mock_db, dueño, mock_requests_post):
        mock_requests_post.return_value.status_code = 200
        mock_requests_post.return_value.json.return_value = {"id": "new-uuid-123"}

        result = crear_usuario(mock_db, dueño, "Test", "test@test.com", "tatuador", "clave123")

        assert result["id_usuario"] == "new-uuid-123"
        mock_db.cursor().execute.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_falla_auth_no_crea_en_db(self, mock_db, dueño, mock_requests_post):
        mock_requests_post.return_value.status_code = 400

        with pytest.raises(ValueError, match="No se pudo crear"):
            crear_usuario(mock_db, dueño, "Test", "test@test.com", "tatuador", "clave123")

        mock_db.cursor().execute.assert_not_called()


class TestEditarUsuario:
    def test_bloquea_cambio_rol_proprio(self, mock_db, dueño):
        with pytest.raises(ValueError, match="No se puede modificar"):
            editar_usuario(mock_db, dueño, "u-dueno-001", "Nuevo", "tatuador", True)

    def test_bloquea_desactivacion_proprio(self, mock_db, dueño):
        with pytest.raises(ValueError, match="No se puede desactivar"):
            editar_usuario(mock_db, dueño, "u-dueno-001", "Nuevo", "dueno", False)

    def test_permite_cambiar_nombre(self, mock_db, dueño):
        mock_db.cursor().fetchone.side_effect = [
            {"id_usuario": "u-dueno-001", "nombre": "Viejo", "correo": "test@test.com", "rol": "dueno", "activo": True},
            {"id_usuario": "u-dueno-001", "nombre": "Nuevo", "correo": "test@test.com", "rol": "dueno", "activo": True},
        ]
        result = editar_usuario(mock_db, dueño, "u-dueno-001", "Nuevo", "dueno", True)
        assert result["nombre"] == "Nuevo"

    def test_deniega_para_no_dueño(self, mock_db, cliente):
        with pytest.raises(ValueError, match="Solo el dueño"):
            editar_usuario(mock_db, cliente, "u-any", "Nuevo", "dueno", True)


class TestCambiarClave:
    def test_cambia_clave(self, mock_db, dueño, mock_requests_put):
        mock_requests_put.return_value.status_code = 200

        result = cambiar_clave(mock_db, dueño, "u-001", "nueva_clave_secreta")

        assert result["clave_cambiada"] is True
        mock_requests_put.assert_called_once()


class TestCrearSolicitudClave:
    def test_inserta_solo_si_usuario_activo(self, mock_db, dueño):
        mock_db.cursor().fetchone.return_value = {"activo": True}
        result = crear_solicitud_clave(mock_db, "test@test.com")
        assert result["estado"] == "Pendiente"

    def test_no_duplica_pendiente(self, mock_db, dueño):
        mock_db.cursor().fetchone.side_effect = [
            {"activo": True},
            None,
        ]
        result1 = crear_solicitud_clave(mock_db, "test@test.com")
        result2 = crear_solicitud_clave(mock_db, "test@test.com")
        assert result1 == result2
        assert result2["estado"] == "Pendiente"

    def test_correo_invalido(self, mock_db, dueño):
        with pytest.raises(ValueError, match="Correo inválido"):
            crear_solicitud_clave(mock_db, "sin-arroba")


class TestListarSolicitudes:
    def test_lista_por_dueño(self, mock_db, dueño):
        mock_db.cursor().fetchall.return_value = []
        result = listar_solicitudes(mock_db, dueño)
        assert result == []

    def test_deniega_para_no_dueño(self, mock_db, cliente):
        with pytest.raises(ValueError, match="Solo el dueño"):
            listar_solicitudes(mock_db, cliente)


class TestResolverSolicitud:
    def test_resuelve_solicitud(self, mock_db, dueño):
        mock_db.cursor().fetchone.return_value = {
            "id_solicitud": "s-001",
            "correo": "test@test.com",
            "estado": "Resuelta",
            "fecha_resuelta": "2024-01-01T00:00:00Z",
        }
        result = resolver_solicitud(mock_db, dueño, "s-001")
        assert result["estado"] == "Resuelta"
        mock_db.commit.assert_called_once()

    def test_deniega_solicitud_inexistente(self, mock_db, dueño):
        mock_db.cursor().fetchone.return_value = None
        with pytest.raises(ValueError, match="Solicitud no encontrada"):
            resolver_solicitud(mock_db, dueño, "s-inexistente")

    def test_deniega_para_no_dueño(self, mock_db, cliente):
        with pytest.raises(ValueError, match="Solo el dueño"):
            resolver_solicitud(mock_db, cliente, "s-001")