# Plan de pruebas – Facturación Electrónica Perú en Odoo 19

Responsable: **Juan** (integrante 4). Este documento verifica que los 3 addons (plugins) se
instalan sobre el despliegue del Parcial 3 y que cada pantalla, asistente y reporte funciona en
Odoo 19.

## 0. Entorno y preparación

| Elemento | Valor |
|---|---|
| Odoo | 19.0 desde el código fuente (`odoo/`), con Docker (`docker compose up -d --build`) |
| Base de datos | `parcial4`, país Perú, preparada con `scripts/configurar_base_prueba.py` (ver [CONFIGURACION.md](CONFIGURACION.md)) |
| Empresa | EMPRESA DE PRUEBA PARCIAL 4 SAC, RUC `20000000001` |
| SUNAT | Ambiente **Beta**, usuario SOL `MODDATOS`, certificado autofirmado de prueba |
| Usuario | `admin` con Contabilidad (Administrador), SUNAT (Administrador), Contabilidad Perú (Contador Jefe) |

Antes de probar, actualizar los 3 addons para cargar los últimos cambios:

```powershell
docker compose exec odoo python odoo-bin -c /etc/odoo/odoo.conf -d parcial4 -u pe_edi_sunat,l10n_pe_accounting_pro,pe_pos_edi_sunat --stop-after-init --no-http
docker compose restart odoo
```

**Estados:** ✅ pasó · ❌ falló (ver nota) · ⬜ pendiente de ejecutar.
Las capturas nuevas van en `docs/evidencias/pruebas-<ID>-<descripcion>.png`.

---

## 1. Instalación (arquitectura plugin)

| ID | Caso | Pasos | Resultado esperado | Estado | Evidencia |
|---|---|---|---|---|---|
| P-01 | Instalar `pe_edi_sunat` | Aplicaciones → *Perú - Facturación Electrónica SUNAT (Conexión Directa)* → Activar | Instala sin errores; aparece Contabilidad → Configuración → *Facturación Electrónica SUNAT* | ✅ | [05](evidencias/05-andy-ajustes-sunat.png) |
| P-02 | Instalar `l10n_pe_accounting_pro` | Aplicaciones → *Perú - Contabilidad Avanzada (SUNAT Pro)* → Activar | Instala sin errores y respeta `depends` (`pe_edi_sunat` ya instalado); aparece el menú *Contabilidad Perú* | ✅ | [config-01](evidencias/config-01-ajustes-contabilidad-peru.png) |
| P-03 | Instalar `pe_pos_edi_sunat` | Aplicaciones → *Perú - Facturación Electrónica SUNAT desde el Punto de Venta* → Activar | Instala sin errores; el POS muestra la sección SUNAT en su configuración | ✅ | [01](evidencias/01-pos-ticket-B001.png) |
| P-04 | Actualizar los 3 addons | Comando `-u` de la sección 0 y revisar `docker compose logs odoo` | Sin líneas `ERROR` ni `WARNING` de vistas, acciones o accesos | ⬜ | `pruebas-P04-log-actualizacion.png` |

## 2. `pe_edi_sunat` – Facturación electrónica

| ID | Caso | Pasos | Resultado esperado | Estado | Evidencia |
|---|---|---|---|---|---|
| P-10 | Certificado digital | Ajustes SUNAT → *Gestionar certificados* → cargar `.pfx` → *Validar certificado* | Estado **Vigente**, titular y fechas de validez | ✅ | [06](evidencias/06-andy-certificado-valido.png) |
| P-11 | Serie del diario | Diario *Facturas* → Serie SUNAT `F001` | La primera factura se numera `F001-00000001` | ✅ | [04](evidencias/04-andy-diario-serie-F001.png) |
| P-12 | Factura enviada a SUNAT | Factura a cliente RUC → Confirmar → *Generar y enviar a SUNAT* | Estado **Aceptado por SUNAT**, CDR con código 0 | ✅ | [02](evidencias/02-factura-F001-aceptada.png), [07](evidencias/07-andy-factura-aceptada.png) |
| P-13 | XML y CDR | Pestaña *SUNAT* → *Descargar XML* / *Descargar CDR* | Archivos `20000000001-01-F001-0000000N.xml` y `...-CDR.zip` | ✅ | [carpeta](evidencias/andy-F001-00000003/) |
| P-14 | PDF con QR | Factura aceptada → *Imprimir* | Representación impresa con QR y hash | ✅ | [03](evidencias/03-pdf-F001-qr.png) |
| P-15 | Boleta | Diario *Boletas*, cliente DNI → Confirmar → Enviar | Número `B001-...`, tipo (03), aceptada | ⬜ | `pruebas-P15-boleta.png` |
| P-16 | Nota de crédito | Factura aceptada → *Nota de crédito* → motivo `01` → Confirmar → Enviar | Tipo (07), referencia a la factura, aceptada | ⬜ | `pruebas-P16-nota-credito.png` |
| P-17 | Log técnico | *Facturación Electrónica SUNAT* → Configuración → *Registro técnico* | Una línea por cada generación y envío, con su resultado | ⬜ | `pruebas-P17-log.png` |

## 3. `pe_pos_edi_sunat` – Punto de Venta

| ID | Caso | Pasos | Resultado esperado | Estado | Evidencia |
|---|---|---|---|---|---|
| P-20 | Venta sin cliente | *Tienda Lima* → *Arroz Costeño 5kg* → Efectivo → Validar | Se asigna *CLIENTES VARIOS* y se emite boleta `B001-...` | ✅ | [01](evidencias/01-pos-ticket-B001.png) |
| P-21 | Venta a cliente con RUC | Seleccionar *CLIENTE DE PRUEBA SAC* → cobrar | Se emite factura `F001-...` | ⬜ | `pruebas-P21-pos-factura.png` |
| P-22 | Estado SUNAT de la orden | Punto de Venta → Pedidos → abrir la orden | Muestra número de comprobante y estado SUNAT; botón *Reintentar envío SUNAT* si quedó *Por enviar* | ⬜ | `pruebas-P22-pos-orden.png` |

> Nota P-20: en la captura el ticket dice *"Aún no confirmado por SUNAT"* y no imprime el QR. La
> boleta se generó, pero al momento de imprimir todavía no estaba aceptada.

## 4. `l10n_pe_accounting_pro` – Menús

Cada menú debe abrir su lista o formulario sin error.

| ID | Menú | Estado | Evidencia |
|---|---|---|---|
| P-30 | Contabilidad Perú → Detracciones → Detracciones | ⬜ | `pruebas-P30-menus.png` |
| P-31 | Detracciones → Categorías SPOT (precargadas, Anexos 1/2/3) | ⬜ | |
| P-32 | Retenciones / Percepciones → Retenciones de IGV | ⬜ | |
| P-33 | Retenciones / Percepciones → Percepciones de IGV | ⬜ | |
| P-34 | PLE → Registro de Compras / Registro de Ventas (sin botón *Nuevo*) | ✅ ventas | [config-05](evidencias/config-05-registro-ventas.png) |
| P-35 | Activos Fijos → Activos / Categorías Tributarias (SUNAT) | ⬜ | |
| P-36 | Estados Financieros → Plantillas (precargadas) | ⬜ | |
| P-37 | PLAME / T-Registro → Trabajadores / Periodos | ⬜ | |
| P-38 | Configuración → Ajustes (abre la sección *Contabilidad Perú*) | ✅ | [config-01](evidencias/config-01-ajustes-contabilidad-peru.png) |
| P-39 | Contabilidad → Configuración → Grupos de cuentas, Etiquetas de cuenta, Extractos bancarios, Cajas registradoras | ⬜ | |

## 5. `l10n_pe_accounting_pro` – Asistentes y reportes

| ID | Caso | Pasos | Resultado esperado | Estado | Evidencia |
|---|---|---|---|---|---|
| P-40 | Detracción automática | Factura con *Servicio de mantenimiento* (SPOT 037, 12 %) → Confirmar | Pestaña *Perú - Contabilidad Pro* con detracción del 12 % | ✅ | [config-04](evidencias/config-04-detraccion.png) |
| P-41 | Registrar depósito de detracción | En esa línea → *Registrar depósito* → N° de constancia y fecha | Estado *Depositado*, con constancia y fecha | ⬜ | `pruebas-P41-deposito-detraccion.png` |
| P-42 | Registro de Ventas | Confirmar una factura de venta | Línea en PLE → Registro de Ventas | ✅ | [config-05](evidencias/config-05-registro-ventas.png) |
| P-43 | Registro de Compras | Factura de proveedor `F001-00000123` → Confirmar | Línea en PLE → Registro de Compras | ⬜ | `pruebas-P43-registro-compras.png` |
| P-44 | Exportar PLE de ventas | PLE → *Exportar TXT* → Ventas, periodo `202612` | Descarga `LE2000000000120261200140100001111.txt` (33 caracteres); cada fila empieza con `20261200|` | ⬜ | `pruebas-P44-ple-ventas.png` |
| P-45 | Exportar PLE de compras | Igual, *Registro de Compras* | Descarga `LE2000000000120261200080100001111.txt` | ⬜ | `pruebas-P45-ple-compras.png` |
| P-46 | Periodo inválido en el PLE | Exportar con periodo `2026-12` | Mensaje *"El periodo debe tener el formato AAAAMM"* | ⬜ | |
| P-47 | Retención de IGV | Ajustes → marcar *Agente de Retención* → factura de proveedor → *Aplicar retención IGV y pagar* | Comprobante `R001-...`, la deuda baja en el monto retenido y se abre *Registrar pago* con el neto | ⬜ | `pruebas-P47-retencion.png` |
| P-48 | PDF de retención | Abrir la retención → Imprimir → *Comprobante de Retención* | PDF con proveedor, base, tasa, monto y comprobantes afectados | ⬜ | `pruebas-P48-pdf-retencion.png` |
| P-49 | Percepción sufrida | Factura de proveedor → *Registrar percepción sufrida* → cuenta a reclasificar | Comprobante de percepción contabilizado (dirección: recibida) | ⬜ | `pruebas-P49-percepcion.png` |
| P-50 | PDF de percepción | Abrir la percepción → Imprimir | PDF con importe, tasa y monto; la línea *Comprobante* solo aparece si hay factura | ⬜ | `pruebas-P50-pdf-percepcion.png` |
| P-51 | PLAME: periodo | Crear trabajador → Periodos → Nuevo `202612` → *Cargar trabajadores activos* | Se cargan las líneas con totales de ESSALUD y neto | ⬜ | `pruebas-P51-plame.png` |
| P-52 | PLAME: exportar | En el periodo → *Exportar TXT* | Descarga `PLAME_..._202612.txt`; el estado cambia a **Exportado** | ⬜ | `pruebas-P52-plame-export.png` |
| P-53 | Cierre: provisión CTS | Cierre Contable → *Asistente de Cierre* → periodo `202612`, base, cuentas → *Provisionar CTS* | Asiento contabilizado por 1/12 de la base | ⬜ | `pruebas-P53-cierre-cts.png` |
| P-54 | Cierre: evitar duplicado | Repetir P-53 con el mismo periodo | Mensaje *"Ya existe el asiento de Provisión CTS para el periodo 202612"* | ⬜ | `pruebas-P54-cierre-duplicado.png` |
| P-55 | Cierre: gratificación y vacaciones | Pestañas *Gratificación* (1/6) y *Vacaciones* (1/12) | Un asiento por cada una | ⬜ | |
| P-56 | Cierre: diferencia de cambio | Requiere una factura en USD pendiente; pestaña *Diferencia de Cambio* | Asiento de ajuste contra la cuenta de ganancia o pérdida (sin facturas en USD: mensaje claro) | ⬜ | |
| P-57 | Estados financieros | *Generar Estado Financiero* → Situación Financiera, Resultados, Flujo, Patrimonio | Cada tipo muestra sus líneas con montos; *Recalcular* funciona | ⬜ | `pruebas-P57-eeff.png` |

## 6. Correcciones hechas durante la revisión (Juan)

| Commit | Archivo | Cambio |
|---|---|---|
| `fix: ocultar comprobante vacío en reporte de percepción` | `report/l10n_pe_accounting_perception_report.xml` | `invisible` no funciona en QWeb; se usa `t-if` |
| `fix: quitar botón Nuevo en listas del PLE` | `views/l10n_pe_accounting_ple_views.xml` | Las líneas del PLE solo se generan al contabilizar |
| `feat: mostrar estado del periodo PLAME` | `views/l10n_pe_accounting_plame_views.xml` | Barra de estado Borrador / Exportado |
| `fix: evitar asientos de cierre duplicados` | `wizards/l10n_pe_accounting_closing_wizard.py` | No repite provisiones del mismo periodo; valida AAAAMM; error claro sin diario general |
| `fix: nombre y periodo del TXT del PLE según SUNAT` | `wizards/l10n_pe_accounting_ple_export_wizard.py` | Nombre de 33 caracteres según la nomenclatura SUNAT y campo Periodo `AAAAMM00` |

El ejemplo de fila del TXT en [CONFIGURACION.md](CONFIGURACION.md) (sección 4) se generó antes de esta
corrección: hoy la fila empieza con `20261200|` y no con `202612|`.

## 7. Limitaciones conocidas (no forman parte de la migración)

- Las facturas siempre se envían como pago **al contado**; no se generan cuotas para ventas a crédito.
- La **percepción emitida** se agrega como una línea más de la factura y viaja en el XML como un
  ítem; según SUNAT debería ir como cargo aparte (código 51).
- Las **Guías de Remisión (GRE)** no se pudieron probar en vivo: requieren Client ID/Secret reales.
- El TXT del PLE no se validó con el aplicativo PLE de SUNAT. El número de columnas de los formatos
  8.1 y 14.1 puede no coincidir con la versión vigente.
- Si SUNAT rechaza un envío, el estado *Error*/*Rechazado* y el log no se guardan, porque el error
  deshace la transacción. Está pendiente para `pe_edi_sunat`.

## 8. Resumen

| Addon | Casos | ✅ | ❌ | ⬜ |
|---|---|---|---|---|
| Instalación | 4 | 3 | 0 | 1 |
| `pe_edi_sunat` | 8 | 5 | 0 | 3 |
| `pe_pos_edi_sunat` | 3 | 1 | 0 | 2 |
| `l10n_pe_accounting_pro` (menús) | 10 | 2 | 0 | 8 |
| `l10n_pe_accounting_pro` (asistentes y reportes) | 18 | 2 | 0 | 16 |
| **Total** | **43** | **13** | **0** | **30** |
