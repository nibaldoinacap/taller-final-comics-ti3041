import re

from django.core.exceptions import ValidationError


def normalizar_rut(value):
    rut = re.sub(r"[.\s]", "", value).upper()
    if "-" in rut:
        cuerpo, digito = rut.rsplit("-", 1)
    else:
        cuerpo, digito = rut[:-1], rut[-1:]
    return f"{cuerpo}-{digito}"


def validar_rut(value):
    rut = normalizar_rut(value)
    cuerpo, digito = rut.split("-", 1)
    if not re.fullmatch(r"\d{7,8}", cuerpo) or not re.fullmatch(r"\d|K", digito):
        raise ValidationError("Ingresa un RUT chileno válido.", code="invalid_rut")

    suma = 0
    factor = 2
    for numero in reversed(cuerpo):
        suma += int(numero) * factor
        factor = 2 if factor == 7 else factor + 1

    resto = 11 - (suma % 11)
    esperado = "0" if resto == 11 else "K" if resto == 10 else str(resto)
    if digito != esperado:
        raise ValidationError("Ingresa un RUT chileno válido.", code="invalid_rut")
