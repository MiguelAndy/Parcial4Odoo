# Parcial 4 – Arquitectura Plugin: Facturación Electrónica Perú en Odoo 19

**Encargo:** agregar los addons de Facturación Electrónica de
https://github.com/luissalvador1987/l10n_pe_accounting_pro al despliegue del Parcial 3
(Odoo 19 levantado desde su código fuente, con Docker).

**Integrantes:**

| Integrante | Rol en el proyecto |
|---|---|
| Quispe Chavez, Miguel Andy | Integrador; migró el núcleo de `pe_edi_sunat` |
| López González, Lourdes Xiomara | Migró `pe_edi_sunat/tools/` y `pe_pos_edi_sunat`; documento de arquitectura |
| Dávila Isidro, Cristopher Leandro | Migró el núcleo de `l10n_pe_accounting_pro`; base de prueba y configuración |
| Guevara Cuchilla, Juan Alfredo | Migró vistas, asistentes y reportes de `l10n_pe_accounting_pro`; plan de pruebas |

> **Para revisar el proyecto:** el código de Odoo 19 (carpeta `odoo/`, ~1 GB) **no se sube** al repositorio a
> propósito, igual que en el Parcial 3. **No hace falta pedírnoslo:** se descarga del repositorio oficial
> (https://github.com/odoo/odoo, rama 19.0) con uno de los comandos de la [sección 7](#7-cómo-levantarlo), y el
> `Dockerfile` construye la imagen a partir de esa carpeta. Todo lo nuestro sí está aquí: `Dockerfile` y
> `docker-compose.yml` (despliegue), `custom-addons/` (los 3 plugins migrados), `scripts/` y `docs/`.

> Proyecto académico del curso de Arquitectura de Software. Los addons de `custom-addons/` pertenecen a su
> autor (luissalvador1987, licencia OPL-1) y se incluyen solo con fines educativos, migrados a Odoo 19.

---

## 1. Estado final

| Resultado | Detalle | Evidencia |
|---|---|---|
| ✅ Los 3 addons **migrados de Odoo 18 a 19** e instalados en el despliegue del Parcial 3 | Sin modificar el código de Odoo: solo se agregó la carpeta `custom-addons/` al `addons_path` | [PRUEBAS.md §1](docs/PRUEBAS.md) |
| ✅ **Factura electrónica aceptada por SUNAT** (ambiente Beta) | `F001-00000003` (base `parcial4`): XML UBL 2.1 en **ISO-8859-1**, firmado, enviado por SOAP, CDR código `0` | [XML, CDR y PDF](docs/resultados-finales/xml-firmado-F001-00000003/) |
| ✅ **Boleta desde el Punto de Venta** | `B001-00000001` con QR en el ticket | [ticket](docs/evidencias/01-pos-ticket-B001.png) |
| ✅ **Contabilidad peruana** (`l10n_pe_accounting_pro`) | Registros de Ventas y Compras, PLE, detracciones, retenciones, percepciones, PLAME, cierre y estados financieros | [PRUEBAS.md §4–5](docs/PRUEBAS.md) |
| ✅ **Plan de pruebas** | 49 casos: **45 pasaron, 0 fallaron**, 4 no ejecutables en el ambiente de prueba; boleta, nota de crédito y factura desde el POS aceptadas por SUNAT | [PRUEBAS.md §9](docs/PRUEBAS.md) |
| ✅ **Reproducible desde GitHub** | Clonado en otra carpeta: se construye, instala los 3 addons sin errores y pasa las 13 pruebas | [captura](docs/resultados-finales/prueba-clon-desde-cero.png) |
| ✅ **13 pruebas unitarias automáticas** de `tools/` (Catálogo 05, firma válida en ISO-8859-1, QR, nombre del archivo) | Se ejecutan en segundos, sin base de datos | [PRUEBAS.md §9](docs/PRUEBAS.md) |
| ✅ **Hallazgos de las pruebas** (H-1 a H-7) | Todos corregidos | [PRUEBAS.md §7](docs/PRUEBAS.md) |
| ✅ **Prueba final integrada** | Base nueva `parcial4final`, los 3 addons instalados de cero, facturas aceptadas, POS y Registro de Ventas | [Sección 5](#5-prueba-final-integrada) |

## 2. Documentación

> **Resultados finales en un solo lugar:** [docs/resultados-finales/](docs/resultados-finales/) reúne las pruebas
> unitarias, la prueba final integrada, las pruebas de SUNAT (factura, boleta, nota de crédito, POS) y el XML firmado.

| Documento | Contenido | Autor |
|---|---|---|
| [docs/ARQUITECTURA-PLUGIN.md](docs/ARQUITECTURA-PLUGIN.md) | Cómo Odoo carga un plugin, dependencias de los 3 addons, puntos de extensión, **todos los cambios de la migración 18 → 19**, comparación con el Parcial 2 | Lourdes |
| [docs/CONFIGURACION.md](docs/CONFIGURACION.md) | Cómo dejar una base con empresa peruana de prueba, con comandos (≈10 min) | Cristopher |
| [docs/PRUEBAS.md](docs/PRUEBAS.md) | Plan y resultados de las pruebas, hallazgos y limitaciones | Juan |
| [docs/evidencias/](docs/evidencias/) | Capturas, XML firmado, CDR y PDF de las pruebas | Todos |

## 3. Arquitectura en resumen

```mermaid
flowchart LR
    subgraph host["Odoo 19 – monolito (Parcial 3)"]
        core["Núcleo + módulos oficiales<br/>account, l10n_pe, stock, point_of_sale"]
    end
    subgraph plugins["custom-addons/ – plugins (Parcial 4)"]
        edi["pe_edi_sunat<br/>XML UBL 2.1, firma, SOAP, CDR, QR"]
        posedi["pe_pos_edi_sunat<br/>boleta/factura desde el POS"]
        acc["l10n_pe_accounting_pro<br/>PLE, detracciones, retenciones…"]
    end
    core --> edi --> posedi
    edi --> acc
    core --> posedi
    sunat["SUNAT<br/>(ambiente Beta)"]
    edi -- "sendBill (SOAP)" --> sunat
```

Odoo descubre cada addon por su `__manifest__.py` en el `addons_path`, lo ordena según `depends` y lo
conecta heredando modelos (`_inherit`), vistas (`inherit_id` + `xpath`) y plantillas del POS (`t-inherit`).
El detalle está en [ARQUITECTURA-PLUGIN.md](docs/ARQUITECTURA-PLUGIN.md).

## 4. Qué hizo cada integrante

| Integrante | Migró | Tarea extra |
|---|---|---|
| **Andy** | `pe_edi_sunat`: manifiesto, seguridad, modelos, vistas y reporte | Integración (revisión y merge de los Pull Requests), Docker, prueba final |
| **Lourdes** | `pe_edi_sunat/tools/` y `pe_pos_edi_sunat`; wkhtmltopdf en el `Dockerfile` | [ARQUITECTURA-PLUGIN.md](docs/ARQUITECTURA-PLUGIN.md) |
| **Cristopher** | `l10n_pe_accounting_pro`: manifiesto, seguridad, modelos y datos | Base de prueba (`scripts/configurar_base_prueba.py`) y [CONFIGURACION.md](docs/CONFIGURACION.md) |
| **Juan** | `l10n_pe_accounting_pro`: vistas, asistentes y reportes | [PRUEBAS.md](docs/PRUEBAS.md) |

### Principales cambios de la migración (detalle en [ARQUITECTURA-PLUGIN.md §5](docs/ARQUITECTURA-PLUGIN.md))

| Tipo | Cambio |
|---|---|
| Odoo 19 | Versión `19.0.x` en los manifiestos (si no, Odoo los marca como no instalables) |
| Odoo 19 | Grupos de seguridad con `res.groups.privilege` / `privilege_id` en vez de `category_id` |
| Odoo 19 | `target="inline"` ya no existe en las acciones |
| Odoo 19 | Ticket del POS: lee `order.*`; `export_for_printing` ya no existe |
| Odoo 19 | Un `<setting>` por campo en Ajustes (la clave SOL no se veía) |
| Bug original | Faltaba `stock` en `depends` de `pe_edi_sunat` (guías de remisión) |
| Bug original | El administrador no recibía el grupo SUNAT: menú y botones invisibles |
| Norma SUNAT | XML en **ISO-8859-1** (Manual del Programador, p. 11), no UTF-8 |
| Bug original | Descarga del XML/CDR con el nombre oficial `RUC-TIPO-SERIE-NUMERO` |

### Seguridad y correcciones finales

| Riesgo | Corrección |
|---|---|
| Una factura **aceptada por SUNAT** se podía volver a borrador (o cancelar) y modificar | Bloqueado en Python (`button_draft`, que también usa *Cancelar*) y el botón se oculta; se corrige con nota de crédito |
| La **clave SOL**, el *Client Secret* GRE y la **contraseña del certificado** se podían leer por RPC con cualquier usuario interno | Los campos solo los lee el grupo *Administrador de Facturación Electrónica*; la emisión los usa con `sudo()` |
| En el diario de facturas, un cliente con RUC salía con tipo **(03) Boleta** (hallazgo H-3) | La serie del diario manda: `F###` → (01) Factura, `B###` → (03) Boleta |
| Si SUNAT rechazaba un envío, el estado *Error/Rechazado*, el mensaje y el log se perdían (el error deshacía la transacción) | El botón captura el rechazo, guarda todo y muestra el error de SUNAT como notificación |
| `l10n_pe_accounting_pro`: se podía confirmar una factura sin líneas; retenciones con nombre técnico y tasa editable tras contabilizar; columnas en inglés; TXT de PLAME con valores internos (H-2, H-4 a H-7) | Bloqueo de comprobantes sin líneas y de retenciones/percepciones contabilizadas, número visible, etiquetas en español y códigos de las Tablas 8 y 11 de SUNAT |
| Una línea sin IGV (inafecta, exonerada, ISC) se enviaba con un código que no está en el **Catálogo 05** y SUNAT la rechazaba | `tools/ubl_invoice_builder.py` usa la tabla completa del Catálogo 05 (nombre y código UN/ECE 5153 de cada tributo) |

## 5. Prueba final integrada

Hecha por Andy el 7 de diciembre de 2026, **desde cero**: base de datos nueva `parcial4final` (país Perú),
los 3 addons instalados por consola en orden de `depends`, configurada con `scripts/configurar_base_prueba.py`
(ver [CONFIGURACION.md](docs/CONFIGURACION.md)). Incluye todas las correcciones de `pe_edi_sunat`.

| # | Prueba | Resultado | Evidencia |
|---|---|---|---|
| 1 | Instalar `pe_edi_sunat`, `l10n_pe_accounting_pro` y `pe_pos_edi_sunat` en una base nueva | ✅ Sin errores | Consola |
| 2 | Factura en el diario *Facturas* a cliente con RUC | ✅ Sale sola como **(01) Factura**, serie F001 (H-3 corregido) | [final-01](docs/resultados-finales/final-01-factura-inafecta-aceptada.png) |
| 3 | `F001-00000001` con una línea **sin IGV** (inafecta, código 9998) | ✅ **Aceptado por SUNAT** (antes SUNAT la rechazaba: *"Valor no se encuentra en el catalogo: 05"*) | [final-01](docs/resultados-finales/final-01-factura-inafecta-aceptada.png) |
| 4 | Factura aceptada: ¿se puede volver a borrador? | ✅ No: el botón *Restablecer a borrador* desaparece y Python lo bloquea | [final-01](docs/resultados-finales/final-01-factura-inafecta-aceptada.png) |
| 5 | `F001-00000002` con **IGV 18 %** (base 15,00 + IGV 2,70 = 17,70) | ✅ **Aceptado por SUNAT** | [final-02](docs/resultados-finales/final-02-factura-igv-aceptada.png) |
| 6 | Venta en el POS *Tienda Lima* | ✅ Boleta **B001-00000002** con QR; el producto sale como *Arroz Costeño 5kg* (tildes reparadas) | [final-03](docs/resultados-finales/final-03-pos-boleta.png) |
| 7 | *Contabilidad Perú → Registro de Ventas* | ✅ Las dos facturas aparecen solas (tipo 01, periodo 202612, IGV correcto): los plugins trabajan juntos | [final-04](docs/resultados-finales/final-04-registro-ventas.png) |

**Hallazgo corregido:** en la primera venta (B001-00000001) el producto apareció como *"Arroz CosteÃ±o 5kg"* (hallazgo H-1 de
[PRUEBAS.md](docs/PRUEBAS.md)). No era un error de los addons: PowerShell 5 **lee** el script con la codificación de
Windows. Se corrigió en tres frentes: los comandos usan `Get-Content -Encoding UTF8`, el script ya no tiene tildes en
sus cadenas (`\u00f1`) y, al volver a ejecutarlo, **repara** los nombres dañados.

## 6. Estructura del repositorio

```
parcial4-odoo/
├── README.md                ← este resumen
├── Dockerfile               ← Odoo 19 desde el código + wkhtmltopdf + custom-addons
├── docker-compose.yml       ← Odoo + PostgreSQL 16; monta custom-addons/ en vivo
├── odoo.docker.conf         ← addons_path = núcleo + /mnt/extra-addons
├── odoo.local.conf          ← addons_path = núcleo + ..\custom-addons (instalación nativa)
├── custom-addons/           ← LOS PLUGINS (migrados a Odoo 19)
│   ├── pe_edi_sunat/        ← incluye tests_unitarios/ (13 pruebas de tools/)
│   ├── l10n_pe_accounting_pro/
│   └── pe_pos_edi_sunat/
├── scripts/
│   ├── configurar_base_prueba.py      ← empresa peruana de prueba
│   └── generar_certificado_prueba.py  ← certificado .pfx autofirmado (solo pruebas)
├── docs/                    ← arquitectura, configuración, pruebas y evidencias
└── odoo/                    ← código de Odoo 19 (NO se sube; cada uno lo clona)
```

## 7. Cómo levantarlo

Requisitos: Git y Docker Desktop (con el motor corriendo). En PowerShell:

```powershell
# 1. Este repositorio (nuestros archivos)
git clone https://github.com/MiguelAndy/Parcial4Odoo.git parcial4-odoo
cd parcial4-odoo

# 2. El código de Odoo 19 desde su repositorio OFICIAL (crea la carpeta odoo/; tarda unos minutos)
git clone --depth 1 --branch 19.0 https://github.com/odoo/odoo.git

# 3. Construir la imagen y levantar Odoo + PostgreSQL (la primera vez, unos 10 minutos)
docker compose up -d --build
```

Cuando `docker compose ps` muestre `odoo4-app` y `odoo4-db` en ejecución, abrir http://localhost:8069 y seguir
[CONFIGURACION.md](docs/CONFIGURACION.md): crear la base `parcial4` con país Perú (contraseña maestra `admin123`),
instalar los 3 addons y cargar la empresa de prueba con el script (≈10 minutos). Para repetir las pruebas, usar
[PRUEBAS.md](docs/PRUEBAS.md) y la [sección 5](#5-prueba-final-integrada). Comandos útiles:

```powershell
docker compose logs -f odoo          # ver el log
docker compose restart odoo          # tras cambiar archivos .py
# pruebas unitarias de tools/ (13, sin base de datos)
docker compose exec odoo python -m unittest discover -v -s /mnt/extra-addons/pe_edi_sunat/tests_unitarios
# instalar (-i) o actualizar (-u) un addon
docker compose exec odoo python odoo-bin -c /etc/odoo/odoo.conf -d parcial4 -u pe_edi_sunat --stop-after-init --no-http
```

> Si tienes levantado el Parcial 3, detenlo antes (`docker compose down` en su carpeta): ambos usan el puerto 8069.
> Nunca subas certificados (`.pfx`, `.p12`) ni claves SOL reales: el `.gitignore` los bloquea.

## 8. Cómo trabajamos con Git

- Una rama por integrante o pareja (`port/pe_edi_sunat`, `port/l10n_pe_accounting_pro`, `port/pe_pos_edi_sunat`, `docs/...`).
- Cada uno modificó **solo sus carpetas**; los cambios llegaron a `main` por **Pull Request** y los revisó y fusionó el integrador.
- Historial completo en la pestaña *Pull requests* del repositorio.
