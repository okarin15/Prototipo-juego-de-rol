import re
from django.core.exceptions import ValidationError

RUT_REGEX = re.compile(r"^\d{1,2}\.\d{3}\.\d{3}-[\dkK]$")
TELEFONO_REGEX = re.compile(r"^\+569\d{8}$")


def validar_rut_chileno(valor):
    if not isinstance(valor, str) or not RUT_REGEX.match(valor.strip()):
        raise ValidationError("Formato de RUT inválido. Use XX.XXX.XXX-X.")


def validar_telefono_cl(valor):
    if not isinstance(valor, str) or not TELEFONO_REGEX.match(valor.strip()):
        raise ValidationError("Formato de teléfono inválido. Use +569XXXXXXXX.")