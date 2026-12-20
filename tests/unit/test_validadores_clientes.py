from app.validators.clientes import normalizar_telefono, validar_cliente


def test_validar_cliente_datos_validos():
    assert validar_cliente(
        "Ana", "Pérez", "+56912345678", "ana@example.com", "@ana", 25
    ) == []


def test_validar_cliente_nombre_obligatorio_y_longitud():
    mensaje = "Nombre obligatorio. Ingresa entre 1 y 50 caracteres."
    assert validar_cliente(" ", "Pérez", "+56912345678", "ana@example.com") == [mensaje]
    assert validar_cliente("A" * 51, "Pérez", "+56912345678", "ana@example.com") == [mensaje]


def test_validar_cliente_apellido_obligatorio_y_longitud():
    mensaje = "Apellido obligatorio. Ingresa entre 1 y 50 caracteres."
    assert validar_cliente("Ana", "", "+56912345678", "ana@example.com") == [mensaje]
    assert validar_cliente("Ana", "P" * 51, "+56912345678", "ana@example.com") == [mensaje]


def test_normalizar_telefono_y_validar_telefono_con_espacios():
    telefono = "+569 1234 5678"
    assert normalizar_telefono(telefono) == "+56912345678"
    assert validar_cliente("Ana", "Pérez", telefono, "ana@example.com") == []


def test_normalizar_telefono_nueve_digitos_empieza_con_9():
    assert normalizar_telefono("912345678") == "+56912345678"


def test_normalizar_telefono_once_digitos_empieza_con_569():
    assert normalizar_telefono("56912345678") == "+56912345678"


def test_normalizar_telefono_otro_caso_solo_digitos():
    assert normalizar_telefono("123") == "123"


def test_normalizar_telefono_otro_caso_con_mas_preserva_mas():
    assert normalizar_telefono("+14155550123") == "+14155550123"


def test_validar_cliente_telefono_invalido():
    assert validar_cliente("Ana", "Pérez", "123", "ana@example.com") == [
        "Teléfono inválido. Ingresa solo números, ej: +56912345678"
    ]


def test_validar_cliente_correo_invalido():
    assert validar_cliente("Ana", "Pérez", "+56912345678", "ana.example.com") == [
        "Correo inválido. Ejemplo: usuario@dominio.cl"
    ]


def test_validar_cliente_instagram_con_espacio():
    assert validar_cliente(
        "Ana", "Pérez", "+56912345678", "ana@example.com", "ana maria"
    ) == ["El usuario de Instagram no puede contener espacios."]


def test_validar_cliente_edad_limites_y_tipo():
    mensaje = "La edad debe ser un número entero entre 14 y 100."
    for edad in (13, 101, True):
        assert validar_cliente("Ana", "Pérez", "+56912345678", "ana@example.com", edad=edad) == [mensaje]
    for edad in (14, 100):
        assert validar_cliente("Ana", "Pérez", "+56912345678", "ana@example.com", edad=edad) == []