# -*- coding: utf-8 -*-
"""Pruebas unitarias de pe_edi_sunat/tools/ (Python puro, sin Odoo).

tools/ es el "motor" de facturación electrónica: arma el XML UBL 2.1, lo firma, lo
serializa en ISO-8859-1, arma el QR y el nombre del archivo. No depende del ORM de Odoo,
así que se prueba sin levantar ninguna base de datos.

Ejecutar (con Docker levantado, desde la carpeta del repositorio):
    docker compose exec odoo python -m unittest discover -v -s /mnt/extra-addons/pe_edi_sunat/tests_unitarios
"""
import base64
import datetime
import hashlib
import os
import sys
import unittest
from types import SimpleNamespace

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
from lxml import etree

# La carpeta del módulo (padre de tools/) se agrega al path para importar tools como paquete.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import numbers_to_words, qr_helper, ubl_invoice_builder as ubl, xml_signer, zip_helper  # noqa: E402

DS = xml_signer.DS_NS
CBC = ubl.CBC


def _impuesto(codigo, unece=False):
    """Imita un account.tax con los campos que usa el builder."""
    return SimpleNamespace(l10n_pe_edi_tax_code=codigo, l10n_pe_edi_unece_category=unece)


def _certificado_de_prueba():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "PRUEBA UNITARIA SAC")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=1))
            .sign(key, hashes.SHA256()))
    return key, cert


def _factura_minima(descripcion):
    """Un Invoice UBL mínimo con el hueco de la firma y una descripción con tildes."""
    root = ubl._root('Invoice', ubl.NS)
    ubl._add_ubl_extensions(root)
    ubl._cbc(root, 'UBLVersionID', '2.1')
    ubl._cbc(root, 'ID', 'F001-00000001')
    line = ubl._cac(root, 'InvoiceLine')
    item = ubl._cac(line, 'Item')
    ubl._cbc(item, 'Description', descripcion)
    return root


class TestCatalogo05(unittest.TestCase):
    """SUNAT Catálogo 05: código de tributo -> (nombre, UN/ECE 5153). Antes de la corrección,
    todo lo que no era IGV/IVAP/GRA salía con 'OTH' y SUNAT rechazaba el comprobante."""

    def test_tabla_completa(self):
        esperado = {
            '1000': ('IGV', 'VAT'), '1016': ('IVAP', 'VAT'), '2000': ('ISC', 'EXC'),
            '7152': ('ICBPER', 'OTH'), '9995': ('EXP', 'FRE'), '9996': ('GRA', 'FRE'),
            '9997': ('EXO', 'VAT'), '9998': ('INA', 'FRE'), '9999': ('OTROS', 'OTH'),
        }
        for codigo, (nombre, tipo) in esperado.items():
            with self.subTest(tributo=codigo):
                _unece, tributo, scheme_name, tax_type_code, _afect = ubl._tax_category_and_scheme(_impuesto(codigo))
                self.assertEqual((tributo, scheme_name, tax_type_code), (codigo, nombre, tipo))

    def test_linea_sin_impuesto_es_inafecta(self):
        # El caso real que SUNAT rechazaba en la prueba final ("Valor no se encuentra en el catalogo: 05")
        unece, tributo, scheme_name, tax_type_code, afectacion = ubl._tax_category_and_scheme(None)
        self.assertEqual((unece, tributo, scheme_name, tax_type_code, afectacion), ('O', '9998', 'INA', 'FRE', '30'))

    def test_igv_gravado(self):
        unece, tributo, _n, tax_type_code, afectacion = ubl._tax_category_and_scheme(_impuesto('1000', 'S'))
        self.assertEqual((unece, tributo, tax_type_code, afectacion), ('S', '1000', 'VAT', '10'))

    def test_categoria_unece_por_tributo(self):
        for codigo, unece in {'9995': 'G', '9996': 'Z', '9997': 'E', '9998': 'O'}.items():
            with self.subTest(tributo=codigo):
                self.assertEqual(ubl._tax_category_and_scheme(_impuesto(codigo))[0], unece)


class TestFirmaEIsoLatin1(unittest.TestCase):
    """La firma XMLDSig debe seguir siendo válida después de guardar el XML en ISO-8859-1."""

    TEXTO = "Cámara de visión nocturna – diseño año 2026"

    def setUp(self):
        self.key, self.cert = _certificado_de_prueba()
        root = _factura_minima(self.TEXTO)
        xml_signer.sign_ubl_document(root, self.key, self.cert)
        self.xml_bytes = xml_signer.to_sunat_bytes(root)

    def test_primera_linea_iso_8859_1(self):
        primera = self.xml_bytes.split(b'\n', 1)[0]
        self.assertEqual(primera, b'<?xml version="1.0" encoding="ISO-8859-1" standalone="no"?>')

    def test_tildes_en_latin1_y_sin_utf8(self):
        self.assertIn('Cámara de visión'.encode('iso-8859-1'), self.xml_bytes)
        self.assertNotIn('Cámara'.encode('utf-8'), self.xml_bytes)
        # El guion largo no existe en ISO-8859-1: va como referencia de carácter
        self.assertIn(b'&#8211;', self.xml_bytes)
        # Releído, el texto es idéntico al original
        releido = etree.fromstring(self.xml_bytes)
        self.assertEqual(releido.find('.//{%s}Description' % CBC).text, self.TEXTO)

    def test_digest_del_documento_coincide(self):
        doc = etree.fromstring(self.xml_bytes)
        firma = doc.find('.//{%s}Signature' % DS)
        digest_guardado = firma.find('.//{%s}DigestValue' % DS).text
        # Transformación "enveloped": se quita la firma y se recalcula el digest
        firma.getparent().remove(firma)
        digest = base64.b64encode(hashlib.sha256(xml_signer._c14n(doc)).digest()).decode()
        self.assertEqual(digest, digest_guardado)

    def test_firma_rsa_valida(self):
        doc = etree.fromstring(self.xml_bytes)
        signed_info = doc.find('.//{%s}SignedInfo' % DS)
        firma = base64.b64decode(doc.find('.//{%s}SignatureValue' % DS).text)
        # Lanza InvalidSignature si la firma no corresponde
        self.cert.public_key().verify(firma, xml_signer._c14n(signed_info), padding.PKCS1v15(), hashes.SHA256())

    def test_firma_detecta_alteracion(self):
        doc = etree.fromstring(self.xml_bytes)
        doc.find('.//{%s}Description' % CBC).text = "Texto alterado"
        firma = doc.find('.//{%s}Signature' % DS)
        digest_guardado = firma.find('.//{%s}DigestValue' % DS).text
        firma.getparent().remove(firma)
        digest = base64.b64encode(hashlib.sha256(xml_signer._c14n(doc)).digest()).decode()
        self.assertNotEqual(digest, digest_guardado)


class TestNombreQrYMontoEnLetras(unittest.TestCase):

    def test_nombre_de_archivo_sunat(self):
        self.assertEqual(zip_helper.sunat_file_name('20000000001', '01', 'F001', '00000003'),
                         '20000000001-01-F001-00000003.xml')

    def test_zip_contiene_el_xml(self):
        import io
        import zipfile
        data = zip_helper.zip_single_file('20000000001-01-F001-00000003.xml', b'<x/>')
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            self.assertEqual(zf.namelist(), ['20000000001-01-F001-00000003.xml'])
            self.assertEqual(zf.read('20000000001-01-F001-00000003.xml'), b'<x/>')

    def test_qr_con_los_10_campos_de_sunat(self):
        qr = qr_helper.build_qr_data('20000000001', '01', 'F001', '00000002', 2.7, 17.7,
                                     datetime.date(2026, 12, 7), '6', '20100000009', 'HASH=')
        self.assertEqual(qr, '20000000001|01|F001|00000002|2.70|17.70|2026-12-07|6|20100000009|HASH=')

    def test_monto_en_letras(self):
        self.assertEqual(numbers_to_words.amount_to_words(17.70), 'SON DIECISIETE CON 70/100 SOLES')
        self.assertEqual(numbers_to_words.amount_to_words(153.40), 'SON CIENTO CINCUENTA Y TRES CON 40/100 SOLES')


if __name__ == '__main__':
    unittest.main(verbosity=2)
