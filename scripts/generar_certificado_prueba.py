"""Genera un certificado digital AUTOFIRMADO (.pfx) solo para PRUEBAS.

Sirve para probar la firma del XML en pe_edi_sunat sin un certificado real.
NO sirve para producción: SUNAT exige un certificado emitido por una entidad autorizada.

Uso (desde la carpeta parcial4-odoo, con Docker levantado):
    Get-Content -Encoding UTF8 scripts\\generar_certificado_prueba.py | docker compose exec -T odoo python -
    docker compose cp odoo:/var/lib/odoo/certificado_prueba.pfx .\\certificado_prueba.pfx

Contraseña del .pfx: 123456
"""
import datetime

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

RUC = "20000000001"          # RUC de prueba
RAZON_SOCIAL = "EMPRESA DE PRUEBA PARCIAL 4 SAC"
PASSWORD = b"123456"
SALIDA = "/var/lib/odoo/certificado_prueba.pfx"

key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
subject = x509.Name([
    x509.NameAttribute(NameOID.COUNTRY_NAME, "PE"),
    x509.NameAttribute(NameOID.ORGANIZATION_NAME, RAZON_SOCIAL),
    x509.NameAttribute(NameOID.COMMON_NAME, RAZON_SOCIAL),
    x509.NameAttribute(NameOID.SERIAL_NUMBER, RUC),
])
now = datetime.datetime.now(datetime.timezone.utc)
cert = (
    x509.CertificateBuilder()
    .subject_name(subject)
    .issuer_name(subject)
    .public_key(key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - datetime.timedelta(days=1))
    .not_valid_after(now + datetime.timedelta(days=365))
    .sign(key, hashes.SHA256())
)
pfx = pkcs12.serialize_key_and_certificates(
    b"certificado_prueba", key, cert, None,
    serialization.BestAvailableEncryption(PASSWORD),
)
with open(SALIDA, "wb") as f:
    f.write(pfx)
print("Certificado de prueba creado en", SALIDA, "- contrase\u00f1a:", PASSWORD.decode())
