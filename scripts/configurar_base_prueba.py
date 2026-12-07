"""Deja la base de datos de prueba lista para los 3 addons (empresa peruana de prueba).

Se ejecuta con el shell de Odoo y se puede repetir sin duplicar nada: busca antes de crear.
Requisitos previos (ver docs/CONFIGURACION.md):
  1. Base creada con país Perú (plan contable PCGE de l10n_pe).
  2. Addons instalados: pe_edi_sunat, l10n_pe_accounting_pro y pe_pos_edi_sunat.
  3. Certificado de prueba generado con scripts/generar_certificado_prueba.py
     (queda en /var/lib/odoo/certificado_prueba.pfx dentro del contenedor).

Uso (PowerShell, desde la carpeta del repositorio, con Docker levantado):
    Get-Content -Encoding UTF8 scripts\\configurar_base_prueba.py | docker compose exec -T odoo python odoo-bin shell -c /etc/odoo/odoo.conf -d parcial4 --no-http

Todos los datos son FICTICIOS. El usuario/clave SOL son los públicos de prueba que SUNAT publica
para su ambiente Beta (MODDATOS / moddatos); nunca pongas aquí credenciales reales.
"""
import base64
import os

# ----------------------------------------------------------------------
# Datos de la empresa de prueba (coinciden con el certificado de prueba)
# ----------------------------------------------------------------------
RUC_EMPRESA = "20000000001"
RAZON_SOCIAL = "EMPRESA DE PRUEBA PARCIAL 4 SAC"
CERT_PATH = "/var/lib/odoo/certificado_prueba.pfx"
CERT_PASSWORD = "123456"
SOL_USER = "MODDATOS"        # usuario público del ambiente Beta de SUNAT
SOL_PASSWORD = "moddatos"    # clave pública del ambiente Beta de SUNAT

company = env.company
peru = env.ref("base.pe")
pen = env.ref("base.PEN")
it_ruc = env.ref("l10n_pe.it_RUC")
it_dni = env.ref("l10n_pe.it_DNI")


def paso(msg):
    print("  \u2714", msg)


def escribir(rec, vals):
    """Escribe solo los campos que cambian. Así el script se puede repetir aunque ya existan
    facturas: Odoo no deja "tocar" ciertos campos (p. ej. "Use Documents?" de un diario con
    facturas validadas) aunque el valor sea el mismo."""
    cambios = {}
    for campo, valor in vals.items():
        actual = rec[campo]
        if hasattr(actual, "_name"):  # campo relacional: comparar por id
            actual = actual.id
        if actual != valor:
            cambios[campo] = valor
    if cambios:
        rec.write(cambios)


def cuenta(code):
    acc = env["account.account"].search(
        [("code", "=", code), ("company_ids", "in", company.id)], limit=1)
    if not acc:
        raise SystemExit("No existe la cuenta %s: \u00bfla base tiene el plan contable de Per\u00fa?" % code)
    return acc


def partner(name, vat, id_type, **extra):
    p = env["res.partner"].search([("vat", "=", vat)], limit=1)
    vals = dict(name=name, vat=vat, country_id=peru.id,
                l10n_latam_identification_type_id=id_type.id, **extra)
    if p:
        escribir(p, vals)
    else:
        p = env["res.partner"].create(vals)
    return p


print("Configurando la base '%s'..." % env.cr.dbname)

# ----------------------------------------------------------------------
# Reparar tildes dañadas por versiones anteriores de este script (hallazgo H-1):
# PowerShell 5 leía el archivo como Windows-1252 y "Costeño" quedaba "CosteÃ±o".
# Este archivo ya no tiene tildes en sus cadenas (usa \u00f1, etc.), así que no vuelve a pasar.
# ----------------------------------------------------------------------
def _reparar(texto):
    try:
        return texto.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return texto


reparados = 0
for modelo, campos in [("product.template", ["name"]), ("res.partner", ["name", "street", "city"]),
                       ("res.bank", ["name"])]:
    # La dirección de la empresa vive en su contacto (res.partner), que ya se revisa arriba.
    for campo in campos:
        if not env[modelo]._fields[campo].store:
            continue
        for rec in env[modelo].with_context(active_test=False).search([(campo, "ilike", "\u00c3")]):
            # los campos traducibles (nombre del producto) guardan un valor por idioma
            idiomas = [code for code, _name in env["res.lang"].get_installed()] \
                if rec._fields[campo].translate else [env.lang]
            for idioma in idiomas:
                r = rec.with_context(lang=idioma)
                nuevo = _reparar(r[campo] or "")
                if nuevo != (r[campo] or ""):
                    r[campo] = nuevo
                    reparados += 1
if reparados:
    paso("Tildes reparadas en %d campos (hallazgo H-1)" % reparados)

# ----------------------------------------------------------------------
# 1. Empresa
# ----------------------------------------------------------------------
company.write({
    "name": RAZON_SOCIAL,
    "country_id": peru.id,
    "street": "Av. Universitaria Km 1.5",
    "city": "Tingo Mar\u00eda",
    "zip": "10131",
})
company.partner_id.write({
    "vat": RUC_EMPRESA,
    "l10n_latam_identification_type_id": it_ruc.id,
    "company_type": "company",
})
assert company.currency_id == pen, "La moneda de la empresa deber\u00eda ser PEN"
paso("Empresa: %s, RUC %s, moneda %s" % (company.name, RUC_EMPRESA, company.currency_id.name))

# ----------------------------------------------------------------------
# 2. Diarios con serie SUNAT: F001 (facturas) y B001 (boletas)
# ----------------------------------------------------------------------
Journal = env["account.journal"]
facturas = Journal.search([("type", "=", "sale"), ("code", "=", "INV"),
                           ("company_id", "=", company.id)], limit=1)
escribir(facturas, {"name": "Facturas", "l10n_latam_use_documents": True, "l10n_pe_edi_series": "F001"})
boletas = Journal.search([("type", "=", "sale"), ("l10n_pe_edi_series", "=", "B001"),
                          ("company_id", "=", company.id)], limit=1)
if not boletas:
    boletas = Journal.create({
        "name": "Boletas", "code": "BOL", "type": "sale", "company_id": company.id,
        "l10n_latam_use_documents": True, "l10n_pe_edi_series": "B001",
        "default_account_id": facturas.default_account_id.id,
    })
paso("Diarios de venta: %s (F001) y %s (B001)" % (facturas.name, boletas.name))

# ----------------------------------------------------------------------
# 3. Facturación electrónica SUNAT (pe_edi_sunat): ambiente Beta, SOL y certificado
# ----------------------------------------------------------------------
company.write({
    "l10n_pe_edi_environment": "beta",
    "l10n_pe_edi_trade_name": "PARCIAL 4",
    "l10n_pe_edi_sol_user": SOL_USER,
    "l10n_pe_edi_sol_password": SOL_PASSWORD,
})
if os.path.exists(CERT_PATH):
    Cert = env["pe.edi.certificate"]
    cert = Cert.search([("company_id", "=", company.id), ("name", "=", "Certificado de prueba")], limit=1)
    with open(CERT_PATH, "rb") as f:
        pfx = base64.b64encode(f.read())
    vals = {"name": "Certificado de prueba", "company_id": company.id, "pfx_file": pfx,
            "pfx_filename": "certificado_prueba.pfx", "password": CERT_PASSWORD}
    if "is_test" in Cert._fields:
        vals["is_test"] = True
    if cert:
        cert.write(vals)
    else:
        cert = Cert.create(vals)
    cert.action_validate()
    company.l10n_pe_edi_certificate_id = cert
    paso("Certificado: %s (estado: %s, vence %s)" % (cert.subject_cn, cert.state, cert.date_end))
else:
    print("  \u2718 No se encontr\u00f3 %s: ejecuta antes scripts/generar_certificado_prueba.py" % CERT_PATH)
paso("SUNAT: ambiente Beta, usuario SOL %s" % SOL_USER)

# ----------------------------------------------------------------------
# 4. Contabilidad Perú (l10n_pe_accounting_pro)
# ----------------------------------------------------------------------
banco_nacion = env["res.bank"].search([("name", "ilike", "naci\u00f3n")], limit=1) \
    or env["res.bank"].create({"name": "Banco de la Naci\u00f3n"})
cta_detraccion = env["res.partner.bank"].search(
    [("partner_id", "=", company.partner_id.id), ("bank_id", "=", banco_nacion.id)], limit=1) \
    or env["res.partner.bank"].create({
        "partner_id": company.partner_id.id, "bank_id": banco_nacion.id,
        "acc_number": "00-000-000001", "currency_id": pen.id})
# Odoo 19 no deja confirmar facturas con una cuenta bancaria propia que no sea "de confianza"
# ("La cuenta bancaria de la empresa ... no es de confianza"). El shell corre como OdooBot, al que
# Odoo 19 no deja marcar cuentas de confianza: se hace como el usuario administrador.
cta_detraccion.with_user(env.ref("base.user_admin")).allow_out_payment = True
company.write({
    "l10n_pe_tax_regime": "general",
    "l10n_pe_income_tax_rate": 29.5,
    "l10n_pe_detraction_bank_account_id": cta_detraccion.id,
    # Las cuentas quedan listas; ser agente de retención/percepción se activa a mano en Ajustes
    # porque cambia el total de TODAS las facturas (ver docs/CONFIGURACION.md).
    "l10n_pe_is_retention_agent": False,
    "l10n_pe_retention_rate": 3.0,
    "l10n_pe_retention_min_amount": 700.0,
    "l10n_pe_retention_payable_account_id": cuenta("4011400").id,
    "l10n_pe_retention_receivable_account_id": cuenta("4011400").id,
    "l10n_pe_is_perception_agent": False,
    "l10n_pe_perception_rate": 2.0,
    "l10n_pe_perception_payable_account_id": cuenta("4011300").id,
    "l10n_pe_perception_receivable_account_id": cuenta("4011300").id,
})
paso("Contabilidad Per\u00fa: r\u00e9gimen general, IR 29.5 %, cuentas 40114 (retenciones) y 40113 (percepciones)")
paso("Cuenta de detracciones: %s %s" % (banco_nacion.name, cta_detraccion.acc_number))

# Grupos: el administrador usa los 3 addons y la contabilidad completa
admin = env.ref("base.user_admin")
admin.write({"group_ids": [(4, env.ref(x).id) for x in (
    "account.group_account_manager",
    "pe_edi_sunat.group_pe_edi_manager",
    "l10n_pe_accounting_pro.group_l10n_pe_accounting_manager",
)]})
paso("Usuario admin: Contabilidad (administrador), SUNAT (administrador), Contador Jefe")

# ----------------------------------------------------------------------
# 5. Contactos de prueba (RUC con dígito verificador válido)
# ----------------------------------------------------------------------
cliente_ruc = partner("CLIENTE DE PRUEBA SAC", "20100000009", it_ruc, company_type="company",
                      street="Jr. Lima 123", city="Lima")
cliente_dni = partner("CLIENTE BOLETA DE PRUEBA", "12345678", it_dni, company_type="person")
publico = partner("CLIENTES VARIOS", "00000000", it_dni, company_type="person")
proveedor = partner("PROVEEDOR DE PRUEBA SAC", "20000000028", it_ruc, company_type="company",
                    supplier_rank=1)
paso("Contactos: cliente RUC, cliente DNI, Clientes Varios y proveedor")

# ----------------------------------------------------------------------
# 6. Productos: uno con IGV y un servicio sujeto a detracción
# ----------------------------------------------------------------------
igv_venta = env["account.tax"].search([("type_tax_use", "=", "sale"), ("amount", "=", 18),
                                       ("company_id", "=", company.id)], limit=1)
igv_compra = env["account.tax"].search([("type_tax_use", "=", "purchase"), ("amount", "=", 18),
                                        ("company_id", "=", company.id)], limit=1)
Product = env["product.template"]


def producto(name, **vals):
    p = Product.search([("name", "=", name)], limit=1)
    vals.update(name=name, taxes_id=[(6, 0, igv_venta.ids)], supplier_taxes_id=[(6, 0, igv_compra.ids)])
    if p:
        p.write(vals)
    else:
        p = Product.create(vals)
    return p


producto("Arroz Coste\u00f1o 5kg", type="consu", list_price=29.50, standard_price=20.0,
         available_in_pos=True)
cat_037 = env.ref("l10n_pe_accounting_pro.detraction_cat_037", raise_if_not_found=False) \
    or env["l10n_pe_accounting.detraction.category"].search([("code", "=", "037")], limit=1)
producto("Servicio de mantenimiento", type="service", list_price=1500.0, standard_price=1000.0,
         l10n_pe_detraction_category_id=cat_037.id)
paso("Productos: 'Arroz Coste\u00f1o 5kg' (IGV 18 %%) y 'Servicio de mantenimiento' (SPOT %s - %s %%)"
     % (cat_037.code, cat_037.percentage))

# ----------------------------------------------------------------------
# 7. Punto de Venta (pe_pos_edi_sunat)
# ----------------------------------------------------------------------
if "pos.config" in env:
    pos = env["pos.config"].search([("company_id", "=", company.id)], limit=1)
    if not pos:
        pos = env["pos.config"].create({"name": "Tienda Lima", "company_id": company.id})
    escribir(pos, {
        "l10n_pe_edi_factura_journal_id": facturas.id,
        "l10n_pe_edi_boleta_journal_id": boletas.id,
        "l10n_pe_edi_default_partner_id": publico.id,
    })
    paso("Punto de Venta '%s': factura F001, boleta B001, cliente gen\u00e9rico %s" % (pos.name, publico.name))

env.cr.commit()
print("Listo. Entra a http://localhost:8069 con admin / admin.")
