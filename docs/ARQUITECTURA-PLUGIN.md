# Arquitectura plugin: Facturación Electrónica Perú en Odoo 19

Autora: Lourdes Xiomara López González · Parcial 4 – Arquitectura Plugin (grupo de 4)

## 1. Idea central

El Parcial 3 desplegó **Odoo 19** como un sistema monolítico. En el Parcial 4 le agregamos la
facturación electrónica SUNAT **sin modificar una sola línea del código de Odoo**: todo llega como
**addons** (plugins) que Odoo descubre, carga y conecta en tiempo de ejecución.

| Pieza | En este proyecto |
|---|---|
| **Núcleo (host)** | Odoo 19 Community, clonado de `github.com/odoo/odoo` rama `19.0` (carpeta `odoo/`, no se sube) |
| **Plugins** | `custom-addons/pe_edi_sunat`, `custom-addons/pe_pos_edi_sunat`, `custom-addons/l10n_pe_accounting_pro` |
| **Punto de conexión** | `addons_path` en `odoo.local.conf` / `odoo.docker.conf` y el volumen `./custom-addons:/mnt/extra-addons` |
| **Contrato del plugin** | `__manifest__.py`: nombre, versión, `depends`, `data`, `assets` |
| **Mecanismo de extensión** | herencia de modelos (`_inherit`), de vistas (`inherit_id` + `xpath`) y de plantillas OWL (`t-inherit`) |

## 2. Cómo Odoo carga un plugin

```mermaid
flowchart LR
    A["addons_path<br/>(odoo/addons + custom-addons)"] --> B["Descubre carpetas<br/>con __manifest__.py"]
    B --> C{"¿version empieza<br/>por 19.0?"}
    C -- no --> X["installable = False<br/>(no aparece en Aplicaciones)"]
    C -- sí --> D["Ordena por depends<br/>(grafo de módulos)"]
    D --> E["Carga Python:<br/>models con _name / _inherit"]
    E --> F["Carga data:<br/>seguridad, vistas, menús, reportes"]
    F --> G["Registra assets<br/>(JS / plantillas del POS)"]
    G --> H["Módulo instalado:<br/>Odoo extendido sin tocar su código"]
```

1. **Descubrimiento.** Odoo recorre cada carpeta del `addons_path` y toma como módulo toda carpeta con `__manifest__.py`.
2. **Compatibilidad.** La versión del manifiesto debe ser de la serie del servidor. Con `'18.0.1.0.0'`, Odoo 19 registra
   `The module pe_edi_sunat has an incompatible version, setting installable=False`. Por eso migramos a `'19.0.1.0.0'`.
3. **Dependencias.** `depends` arma el grafo: un módulo se carga después de todos aquellos de los que depende.
4. **Extensión.** Las clases con `_inherit` agregan campos y métodos a modelos existentes. Las vistas con `inherit_id`
   insertan campos y botones mediante `xpath`.
5. **Ciclo de vida.** Se instala con `-i modulo`, se actualiza con `-u modulo` y se desinstala desde *Aplicaciones*.
   Odoo nunca se recompila.

## 3. Dependencias de los tres plugins

```mermaid
flowchart TB
    subgraph odoo["Odoo 19 (núcleo y módulos oficiales)"]
        base["base"] --> account["account"]
        account --> l10n_latam["l10n_latam_invoice_document"]
        l10n_latam --> l10n_pe["l10n_pe"]
        account --> debit["account_debit_note"]
        base --> mail["mail"]
        base --> stock["stock"]
        account --> pos["point_of_sale"]
    end
    subgraph plugins["custom-addons (plugins)"]
        edi["pe_edi_sunat<br/>XML UBL 2.1, firma, SOAP, CDR, QR"]
        posedi["pe_pos_edi_sunat<br/>comprobante desde el POS"]
        acc["l10n_pe_accounting_pro<br/>PLE, detracciones, retenciones"]
    end
    l10n_pe --> edi
    debit --> edi
    mail --> edi
    stock --> edi
    edi --> posedi
    pos --> posedi
    edi --> acc
```

`pe_edi_sunat` es el plugin base; los otros dos son **plugins de un plugin**, porque dependen de él.
`stock` se agregó a `depends` durante la migración: el modelo `pe.edi.despatch` (guías de remisión) apunta a
`stock.picking` y, sin esa dependencia, Odoo 19 aborta con `Field pe.edi.despatch.picking_id with unknown comodel_name 'stock.picking'`.

## 4. Puntos de extensión que usa `pe_edi_sunat`

| Tipo | Elemento | Qué agrega |
|---|---|---|
| Modelo heredado (`_inherit`) | `account.move` | Estado SUNAT, XML firmado, CDR, hash, QR; acciones *Generar XML* y *Enviar a SUNAT* |
| Modelo heredado | `account.journal` | Serie SUNAT de 4 caracteres (`F001`, `B001`) |
| Modelo heredado | `res.company` / `res.config.settings` | Ambiente beta/producción, certificado activo, usuario y clave SOL |
| Modelo nuevo (`_name`) | `pe.edi.certificate` | Certificado digital `.pfx/.p12` y su validación |
| Modelo nuevo | `pe.edi.log` | Bitácora de cada generación y envío |
| Modelo nuevo | `pe.edi.despatch` | Guía de remisión electrónica |
| Vista heredada (`inherit_id`) | `account.view_move_form`, `account.view_account_journal_form`, `base.res_config_settings_view_form` | Pestañas y botones SUNAT dentro de pantallas de Odoo |
| Seguridad | `res.groups.privilege` + 2 grupos | Usuario y administrador de Facturación Electrónica |
| Reporte | `pe_edi_invoice_report.xml` | Representación impresa con QR |

Y `pe_pos_edi_sunat`:

| Tipo | Elemento | Qué agrega |
|---|---|---|
| Modelo heredado | `pos.order` | Fuerza boleta/factura en cada venta; reenvío a SUNAT |
| Modelo heredado | `pos.config` | Diarios de boleta y factura, cliente genérico, envío automático |
| Plantilla OWL heredada (`t-inherit`) | `point_of_sale.OrderReceipt` | Número del comprobante y QR en el ticket |

### La parte sin Odoo: `pe_edi_sunat/tools/`

`tools/` (≈ 980 líneas) **no importa nada de Odoo**: solo `lxml`, `cryptography`, `requests` y `qrcode`. Es el
"motor" de facturación electrónica, y el plugin lo conecta con Odoo desde `models/account_move.py`.

| Archivo | Responsabilidad |
|---|---|
| `ubl_invoice_builder.py` | Construye el XML UBL 2.1 (factura, boleta, notas) |
| `xml_signer.py` | Firma XMLDSig enveloped en `ext:UBLExtensions` |
| `zip_helper.py` | Nombre `RUC-TIPO-SERIE-NUMERO` y ZIP |
| `sunat_soap_client.py` | `sendBill` / `getStatus` con WS-Security |
| `cdr_parser.py` | Lee el CDR (código y descripción de respuesta) |
| `qr_helper.py`, `numbers_to_words.py` | QR de la representación impresa y monto en letras |

Por eso esta carpeta **no necesitó cambios** al migrar de Odoo 18 a 19: es Python puro, sin dependencias del ORM,
y el cambio de versión del núcleo no la afecta. Que la parte de código de `tools/` sea pequeña no es falta de trabajo:
se revisó archivo por archivo y el código ya era compatible, como lo prueban las facturas aceptadas por SUNAT (sección 7).
Es la misma separación que el Parcial 2 hizo con puertos y adaptadores: la lógica de dominio queda aislada del framework.

**La firma también resistió el cambio de codificación.** `xml_signer.py` calcula el *digest* y la firma sobre la
forma **canónica** del XML (C14N, `etree.tostring(..., method='c14n')`). C14N siempre produce los mismos bytes UTF-8,
sin importar con qué codificación se guarde después el archivo. Por eso, cuando cambiamos el XML final de UTF-8 a
**ISO-8859-1** (lo exige el Manual del Programador de SUNAT, p. 11, si hay tildes o ñ), la firma siguió siendo válida
sin tocar `tools/`: el cambio se hizo solo en la línea que escribe el archivo, en `models/account_move.py` y
`models/pe_edi_despatch.py`. Se verificó serializando un XML con "Cámara de visión nocturna – diseño año 2026" en
ISO-8859-1, releyéndolo y comparando su forma canónica: idéntica.

Como `tools/` no depende de Odoo, se puede probar **aislado**, igual que el dominio del Parcial 2: tiene 13
pruebas unitarias (Catálogo 05, firma válida después de guardar en ISO-8859-1, QR, nombre del archivo) que se
ejecutan sin base de datos. Ver [PRUEBAS.md §9](PRUEBAS.md).

## 5. Migración de Odoo 18 a Odoo 19

Los addons se escribieron para Odoo 18. Estos son los cambios necesarios, encontrados al instalar en Odoo 19 y leer el log:

| # | Dónde | Odoo 18 | Odoo 19 | Error que aparece sin el cambio |
|---|---|---|---|---|
| 1 | `__manifest__.py` | `'version': '18.0.1.0.0'` | `'19.0.1.0.0'` | `incompatible version, setting installable=False` |
| 2 | `pe_edi_sunat/__manifest__.py` | `depends` sin `stock` | `+ 'stock'` | `unknown comodel_name 'stock.picking'` |
| 3 | `security/pe_edi_groups.xml` | `res.groups` con `category_id` | `res.groups.privilege` + `privilege_id` | `Invalid field 'category_id' in 'res.groups'` |
| 4 | `views/pe_edi_menus.xml` | `<field name="target">inline</field>` | se elimina | `Wrong value for ir.actions.act_window.target: 'inline'` |
| 5 | `pe_pos_edi_sunat` ticket | plantilla lee `props.data.*`, armado por `PosOrder.export_for_printing()` (parche JS) | lee `order.*`; se elimina el parche JS | `export_for_printing` ya no existe en Odoo 19 y `props.data` llega vacío: el ticket no se dibuja |
| 6 | `views/res_config_settings_views.xml` | usuario y clave SOL en el mismo `<setting>` | un `<setting>` por campo | La **clave SOL** y el *Client Secret* GRE no aparecen en Ajustes: *"Configura el usuario y clave SOL…"* al enviar |

Además del cambio de versión, aparecieron **errores del addon original** (fallarían también en Odoo 18 en una base limpia):

| # | Dónde | Problema | Corrección |
|---|---|---|---|
| 7 | `security/pe_edi_groups.xml` | Ningún usuario recibía el grupo SUNAT: el administrador no veía el menú ni el botón *Generar y enviar a SUNAT* | El grupo administrador incluye `base.user_root` y `base.user_admin` (`user_ids`) |
| 8 | `models/account_move.py`, `models/pe_edi_despatch.py` | El XML se generaba en **UTF-8**; el Manual del Programador de SUNAT (p. 11) pide **ISO-8859-1** si hay tildes o ñ | Se escribe con `<?xml version="1.0" encoding="ISO-8859-1" standalone="no"?>`. La firma sigue válida (C14N, ver sección 4) |
| 9 | `models/account_move.py`, `models/pe_edi_despatch.py` | *Descargar XML/CDR* bajaba `l10n_pe_edi_xml_file.xml`: la función recibía el nombre oficial pero no lo usaba | Descarga con el nombre oficial `RUC-TIPO-SERIE-NUMERO.xml` y `...-CDR.zip` |
| 10 | `tools/ubl_invoice_builder.py` | Las líneas sin IGV (inafectas, exoneradas, ISC) salían con un código que no está en el **Catálogo 05** de SUNAT: *"Valor no se encuentra en el catalogo: 05"* | Tabla completa del Catálogo 05 (nombre y UN/ECE 5153 de cada tributo) y categoría UN/ECE 5305 correcta |
| 11 | `models/account_move.py` | Un cliente con RUC en el diario de facturas salía como **(03) Boleta** (H-3) | La serie del diario decide: `F###` → (01) Factura, `B###` → (03) Boleta |
| 12 | `models/account_move.py`, `views/account_move_views.xml` | Una factura **aceptada por SUNAT** podía volver a borrador o cancelarse y modificarse | `button_draft` lo bloquea (Cancelar también pasa por ahí) y el botón se oculta; se corrige con nota de crédito |
| 13 | `models/res_company.py`, `res_config_settings.py`, `pe_edi_certificate.py` | La clave SOL, el *Client Secret* GRE y la contraseña del certificado se podían leer por RPC con cualquier usuario | `groups=` del administrador de Facturación Electrónica; la emisión los lee con `sudo()` |
| 14 | `models/account_move.py` | Si SUNAT rechazaba, el estado *Error/Rechazado* y el log se perdían (el `UserError` deshacía la transacción) | El botón captura el rechazo, guarda todo y lo muestra como notificación |

## 6. Evidencia: el XML que genera el plugin cumple UBL 2.1

Prueba en Odoo 19 con `pe_edi_sunat` migrado: empresa peruana con plan contable `l10n_pe`, diario de ventas con serie
`F001`, cliente con RUC, una línea con IGV 18 % y un certificado de **prueba**.

| Paso | Resultado |
|---|---|
| Factura validada | `F001-00000001`, total S/ 259.60 |
| *Generar XML* (`action_l10n_pe_edi_generate_xml`) | estado `to_send`, archivo `20600123450-01-F001-00000001.xml` |
| Validación contra el XSD oficial `UBL-Invoice-2.1.xsd` (envoltorio `tools/xsd/validar-Invoice.xsd` del Parcial 2) | ✅ válido |
| Verificación de la firma XMLDSig con una implementación independiente (Python `signxml`) | ✅ firma válida |

Es decir, el plugin produce lo mismo que la implementación propia del Parcial 2 (generación desde el XSD, firma y
envío), pero integrado al flujo de facturación de Odoo.

## 7. Prueba en el despliegue del grupo (Docker, Odoo 19)

Prueba hecha en el despliegue real del grupo (`docker compose`, imagen `odoo-desde-fuente:19.0-pe`,
base `parcial4`) con los addons migrados, un certificado **de prueba autofirmado** y el ambiente
**Beta / Homologación** de SUNAT. El certificado y la clave SOL **no** se suben al repositorio.

| Flujo | Qué se hizo | Resultado |
|---|---|---|
| Venta en el POS (`pe_pos_edi_sunat`) | Tienda Lima → Arroz Costeño 5kg → Efectivo → Validar | Boleta **B001-00000001** generada; el ticket la muestra (plantilla migrada que lee `order.*`) |
| Factura desde Facturación (`pe_edi_sunat`) | Cliente con RUC 20131312955, diario *Facturas*, tipo (01) Factura, IGV 18 % | **F001-00000001**, total S/ 29.50 |
| *Generar y enviar a SUNAT* | XML UBL 2.1 → firma XMLDSig → ZIP → `sendBill` (SOAP) al ambiente beta | **Aceptado por SUNAT** (CDR recibido) |
| Representación impresa (PDF) | *Imprimir* | PDF con **código QR**, hash de la firma y "Estado SUNAT: Aceptado por SUNAT" |

Ticket del POS con la boleta electrónica:

![Ticket POS B001-00000001](evidencias/01-pos-ticket-B001.png)

Factura F001-00000001 aceptada por SUNAT (badge verde arriba a la derecha):

![Factura F001 aceptada](evidencias/02-factura-F001-aceptada.png)

Representación impresa con QR:

![PDF F001 con QR](evidencias/03-pdf-F001-qr.png)

### Problemas encontrados durante la prueba

| # | Problema | Causa | Solución |
|---|---|---|---|
| 1 | El POS no dejaba validar ventas: *"No se ha podido encontrar Wkhtmltopdf en el sistema"* | La imagen Docker no instalaba wkhtmltopdf, que Odoo usa para todos los PDF | Se agregó al `Dockerfile` wkhtmltopdf 0.12.6.1 (Qt parchado) — PR #5 |
| 2 | En la factura no aparecía el botón *Generar y enviar a SUNAT* | El botón exige el grupo `pe_edi_sunat.group_pe_edi_user` y el administrador no lo tiene por defecto | Para la prueba se asignó a mano (Ajustes → Usuarios → *Facturación Electrónica SUNAT → Administrador*). **Corregido** en `pe_edi_sunat` por el PR #4 (el administrador recibe el grupo al instalar) |
| 3 | En *Ajustes → Facturación Electrónica SUNAT* no se ven los campos **Clave SOL** ni **Client Secret (GRE)** | En Odoo 19 un `<setting>` solo dibuja con etiqueta su primer campo; el segundo (la clave) quedaba oculto | **Corregido** en `pe_edi_sunat`: cada campo va en su propio `<setting>` (tabla de la sección 5, fila 6) |

### Verificación cruzada en otra máquina (Andy): XML en ISO-8859-1

La prueba se repitió en otra PC con el código ya corregido (empresa *EMPRESA DE PRUEBA PARCIAL 4 SAC*, RUC 20000000001,
cliente con RUC 20100000009, certificado de prueba generado con `scripts/generar_certificado_prueba.py`, usuario SOL
`MODDATOS` de SUNAT Beta). La línea de la factura lleva tildes y ñ a propósito: *"Cámara de visión nocturna – diseño año 2026"*.

| Paso | Resultado |
|---|---|
| Factura **F001-00000003** validada | Serie tomada del diario, tipo (01) Factura, IGV 18 % |
| *Generar y enviar a SUNAT* | **Aceptado por SUNAT**, CDR código `0` |
| XML descargado | Primera línea `<?xml version="1.0" encoding="ISO-8859-1" standalone="no"?>`, nombre `20000000001-01-F001-00000003.xml` |

Archivos en `resultados-finales/xml-firmado-F001-00000003/`: XML firmado, CDR y PDF con QR.

![Serie F001 en el diario de ventas](evidencias/04-andy-diario-serie-F001.png)

![Ajustes SUNAT: ambiente Beta, certificado y credenciales](evidencias/05-andy-ajustes-sunat.png)

![Certificado de prueba validado](evidencias/06-andy-certificado-valido.png)

![Factura aceptada por SUNAT](evidencias/07-andy-factura-aceptada.png)

![Pestaña SUNAT: hash, CDR y QR](evidencias/08-andy-pestana-sunat.png)

## 8. Monolito con plugins frente a la implementación del Parcial 2

| | Parcial 2 (individual) | Parcial 4 (plugin en Odoo) |
|---|---|---|
| Estilo | Aplicación propia, hexagonal (puertos y adaptadores) | Monolito extensible por plugins |
| Cómo se extiende | Nuevo adaptador que implementa un puerto | Nuevo addon que hereda modelos y vistas |
| Acoplamiento | El dominio no conoce JAXB ni SOAP | El plugin conoce el ORM de Odoo; `tools/` no |
| Despliegue | JAR con Gradle | Carpeta en `addons_path` + `-i modulo` |
| Riesgo al actualizar el núcleo | Bajo: interfaces propias | Medio: cambios de API entre versiones (sección 5) |
