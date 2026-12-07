# Plan y resultados de pruebas – Facturación Electrónica Perú en Odoo 19

Responsable: **Juan** (integrante 4). Este documento verifica que los 3 addons (plugins) se
instalan sobre el despliegue del Parcial 3 y que cada pantalla, asistente y reporte funciona en
Odoo 19. Pruebas ejecutadas el **7 de diciembre de 2026** sobre la base `parcial4`.

## 0. Entorno y preparación

| Elemento | Valor |
|---|---|
| Odoo | 19.0 desde el código fuente (`odoo/`), con Docker (`docker compose up -d --build`) |
| Base de datos | `parcial4`, país Perú, preparada con `scripts/configurar_base_prueba.py` (ver [CONFIGURACION.md](CONFIGURACION.md)) |
| Empresa | EMPRESA DE PRUEBA PARCIAL 4 SAC, RUC `20000000001` |
| SUNAT | Ambiente **Beta**, usuario SOL `MODDATOS`, certificado autofirmado de prueba |
| Usuario | `admin` con Contabilidad (Administrador), SUNAT (Administrador), Contabilidad Perú (Contador Jefe) |

Para cargar los últimos cambios de los addons antes de probar:

```powershell
docker compose exec odoo python odoo-bin -c /etc/odoo/odoo.conf -d parcial4 -u pe_edi_sunat,l10n_pe_accounting_pro,pe_pos_edi_sunat --stop-after-init --no-http
docker compose restart odoo
```

**Estados:** ✅ pasó · ❌ falló · ⬜ no ejecutado (opcional o fuera de la zona de Juan).

---

## 1. Instalación (arquitectura plugin)

| ID | Caso | Pasos | Resultado esperado | Estado | Evidencia |
|---|---|---|---|---|---|
| P-01 | Instalar `pe_edi_sunat` | `-i pe_edi_sunat` | Instala sin errores; aparece *Facturación Electrónica SUNAT* | ✅ | [05](evidencias/05-andy-ajustes-sunat.png) |
| P-02 | Instalar `l10n_pe_accounting_pro` | `-i l10n_pe_accounting_pro` | Respeta `depends` (`pe_edi_sunat` antes); aparece *Contabilidad Perú* | ✅ | [P30](evidencias/pruebas-P30-menu-contabilidad-peru.png) |
| P-03 | Instalar `pe_pos_edi_sunat` | `-i pe_pos_edi_sunat` | Instala sin errores | ✅ | [01](evidencias/01-pos-ticket-B001.png) |
| P-04 | Instalación por consola | Los 3 comandos `-i` de CONFIGURACION.md (sección 2.3) | Terminan sin líneas `ERROR` | ✅ | Consola sin errores |

## 2. `pe_edi_sunat` – Facturación electrónica (zona de Andy y Lourdes)

| ID | Caso | Resultado esperado | Estado | Evidencia |
|---|---|---|---|---|
| P-10 | Certificado digital | Estado **Vigente** | ✅ | [06](evidencias/06-andy-certificado-valido.png) |
| P-11 | Serie del diario `F001` | Numeración `F001-00000001` | ✅ | [04](evidencias/04-andy-diario-serie-F001.png) |
| P-12 | Factura enviada a SUNAT Beta | **Aceptado por SUNAT** (CDR código 0) | ✅ | [02](evidencias/02-factura-F001-aceptada.png), [07](evidencias/07-andy-factura-aceptada.png) |
| P-13 | XML firmado y CDR | Archivos con nombre oficial SUNAT | ✅ | [carpeta](evidencias/andy-F001-00000003/) |
| P-14 | PDF con QR | Representación impresa con QR y hash | ✅ | [03](evidencias/03-pdf-F001-qr.png) |
| P-15 | Boleta `B001` enviada | Tipo (03), aceptada | ⬜ | Opcional |
| P-16 | Nota de crédito | Tipo (07), aceptada | ⬜ | Opcional |
| P-17 | *Facturación Electrónica SUNAT* → Configuración → *Registro técnico* | Una línea por generación y envío | ⬜ | Opcional |
| P-18 | XML con tildes y ñ (*"Cámara de visión nocturna – diseño año 2026"*) | Primera línea `encoding="ISO-8859-1"` (Manual del Programador SUNAT, p. 11) y **Aceptado por SUNAT** | ✅ | [XML](evidencias/andy-F001-00000003/) |
| P-19 | Prueba final: factura a cliente con RUC en el diario *Facturas* | Tipo **(01) Factura** sin elegirlo a mano (H-3 corregido) | ✅ | [final-01](evidencias/final-01-factura-inafecta-aceptada.png) |
| P-1A | Prueba final: línea **sin IGV** (inafecta, código 9998) | **Aceptado por SUNAT** con el Catálogo 05 corregido | ✅ | [final-01](evidencias/final-01-factura-inafecta-aceptada.png) |
| P-1B | Prueba final: factura aceptada → *Restablecer a borrador* | El botón no aparece y Python lo bloquea | ✅ | [final-01](evidencias/final-01-factura-inafecta-aceptada.png) |

## 3. `pe_pos_edi_sunat` – Punto de Venta (zona de Lourdes)

| ID | Caso | Resultado esperado | Estado | Evidencia |
|---|---|---|---|---|
| P-20 | Venta sin cliente | Boleta `B001-...` a *CLIENTES VARIOS* | ✅ | [01](evidencias/01-pos-ticket-B001.png) |
| P-21 | Venta a cliente con RUC | Factura `F001-...` | ⬜ | Opcional |
| P-22 | Orden → *Reintentar envío SUNAT* | Estado SUNAT de la orden | ⬜ | Opcional |

## 4. `l10n_pe_accounting_pro` – Menús

| ID | Menú | Resultado | Estado | Evidencia |
|---|---|---|---|---|
| P-30 | Contabilidad Perú → Detracciones | Abre la lista y muestra los 8 menús del addon | ✅ | [P30](evidencias/pruebas-P30-menu-contabilidad-peru.png) |
| P-31 | Detracciones → Categorías SPOT | 20 categorías precargadas (Anexos 2 y 3) con %, mínimo S/ 700 | ✅ | [P31](evidencias/pruebas-P31-categorias-spot.png) |
| P-32 | Retenciones de IGV | Abre sin error | ✅ | [P32](evidencias/pruebas-P32-retenciones.png) |
| P-33 | Percepciones de IGV | Abre sin error | ✅ | [P33](evidencias/pruebas-P33-percepciones.png) |
| P-34 | PLE → Registro de Compras / Ventas | Abren **sin botón Nuevo** (corrección de Juan) | ✅ | [compras](evidencias/pruebas-P34-registro-compras-sin-nuevo.png), [ventas](evidencias/pruebas-P34-registro-ventas-sin-nuevo.png) |
| P-35 | Activos Fijos → Activos / Categorías Tributarias | 7 categorías tributarias precargadas | ✅ | [activos](evidencias/pruebas-P35-activos.png), [categorías](evidencias/pruebas-P35-categorias-tributarias.png) |
| P-36 | Estados Financieros → Plantillas | 48 líneas precargadas | ✅ | [P36](evidencias/pruebas-P36-plantillas-eeff.png) |
| P-37 | PLAME → Trabajadores / Periodos | Abren sin error | ✅ | [trabajadores](evidencias/pruebas-P37-trabajadores.png), [periodos](evidencias/pruebas-P37-periodos.png) |
| P-38 | Configuración → Ajustes | Sección *Contabilidad Perú* con régimen, IR, SPOT, retenciones, percepciones | ✅ | [P38](evidencias/pruebas-P38-ajustes.png) |
| P-39 | Contabilidad → Configuración | Grupos de cuentas, Etiquetas, Extractos bancarios, Cajas registradoras | ✅ | [P39](evidencias/pruebas-P39-menus-configuracion.png) |

## 5. `l10n_pe_accounting_pro` – Asistentes y reportes

| ID | Caso | Resultado obtenido | Estado | Evidencia |
|---|---|---|---|---|
| P-40 | Factura F001-00000002 con *Servicio de mantenimiento* (SPOT 037) | Detracción automática: 12 % de S/ 1 770 = **S/ 212.40**, *Pendiente de depósito* | ✅ | [P40](evidencias/pruebas-P40-detraccion.png) |
| P-41 | *Registrar depósito* (constancia 123456) | Estado **Depositado**, neto a pagar S/ 1 557.60; queda en el chatter | ✅ | [P41](evidencias/pruebas-P41-deposito-detraccion.png) |
| P-42 | Registro de Ventas | Línea 202612, 01, F001-00000002: 1 500 + 270 = 1 770 | ✅ | [P42](evidencias/pruebas-P42-registro-ventas.png) |
| P-43 | Factura de proveedor F001-00000123 (100 × Arroz a S/ 20) | Registrada (S/ 2 360) y en el Registro de Compras: 2 000 + 360 | ✅ | [factura](evidencias/pruebas-P43-factura-proveedor.png), [registro](evidencias/pruebas-P43-registro-compras.png) |
| P-44 | Exportar PLE de ventas, periodo 202612 | Archivo `LE2000000000120261200140100001111.txt` (33 caracteres), filas con `20261200\|`, líneas pasan a **Exportado** | ✅ | [nombre](evidencias/pruebas-P44-ple-ventas-nombre.png), [contenido](evidencias/pruebas-P44-ple-ventas-contenido.png), [estado](evidencias/pruebas-P44-ple-ventas-exportado.png) |
| P-45 | Exportar PLE de compras | Archivo `LE2000000000120261200080100001111.txt`, fila con `20261200\|` | ✅ | [P45](evidencias/pruebas-P45-ple-compras.png) |
| P-46 | PLE con periodo inválido (`2026-12`) | Mensaje *"El periodo debe tener el formato AAAAMM"* | ⬜ | No ejecutado |
| P-47 | Agente de retención activado → *Aplicar retención IGV y pagar* sobre F001-00000123 | Retención de **S/ 70.80** (3 % de 2 360); se abre *Registrar pago* con **S/ 2 289.20**; la factura queda *Pago parcial* | ✅ | [ajustes](evidencias/pruebas-P47-ajustes-retencion.png), [pago](evidencias/pruebas-P47-retencion-pago.png) |
| P-48 | Retención R001-00000001 → Imprimir | *Contabilizada*, asiento MISC/2026/12/0004; PDF *Comprobante de Retención* descargado | ✅ | [P48](evidencias/pruebas-P48-retencion.png) |
| P-49 | *Registrar percepción sufrida* (2 %, cuenta Mercaderías) | Percepción P001-00000001 *Sufrida*, **S/ 47.20** | ✅ | [asistente](evidencias/pruebas-P49-percepcion-asistente.png) |
| P-50 | Percepción → Imprimir | *Contabilizada*; PDF *Comprobante de Percepción* descargado | ✅ | [P50](evidencias/pruebas-P50-percepcion.png) |
| P-51 | Trabajador + periodo PLAME 202612 con remuneración S/ 3 000 | EsSalud 9 % = 270, ONP 13 % = 390, neto 2 610; barra de estado *Borrador* | ✅ | [trabajador](evidencias/pruebas-P51-trabajador.png), [periodo](evidencias/pruebas-P51-plame-periodo.png) |
| P-52 | *Exportar TXT* del periodo | `PLAME_20000000001_202612.txt` descargado; estado **Exportado** | ✅ | [txt](evidencias/pruebas-P52-plame-txt.png), [estado](evidencias/pruebas-P52-plame-exportado.png) |
| P-53 | Cierre → *Provisionar CTS* (1/12) | Asiento MISC/2026/12/0001 registrado (se usó base 300 → S/ 25.00) | ✅ | [P55](evidencias/pruebas-P55-provisiones.png) |
| P-54 | Repetir la provisión CTS del mismo periodo | Bloqueado: *"Ya existe el asiento de Provisión CTS para el periodo 202612…"* | ✅ | [P54](evidencias/pruebas-P54-cierre-duplicado.png) |
| P-55 | Provisiones de gratificación (1/6) y vacaciones (1/12), base 3 000 | Asientos de **S/ 500.00** y **S/ 250.00** | ✅ | [P55](evidencias/pruebas-P55-provisiones.png) |
| P-56 | Diferencia de cambio | Requiere facturas en USD pendientes | ⬜ | Opcional |
| P-57 | Estados financieros | Situación Financiera: CxC 1 770. Resultados: ventas 1 500 − gastos 775 = **utilidad 725** | ✅ | [situación](evidencias/pruebas-P57-situacion-financiera.png), [resultados](evidencias/pruebas-P57-estado-resultados.png) |

## 6. Correcciones hechas por Juan (`views/`, `wizards/`, `report/`)

| Archivo | Cambio | Probado en |
|---|---|---|
| `report/l10n_pe_accounting_perception_report.xml` | `invisible` no funciona en QWeb; se usa `t-if` para la línea *Comprobante* | P-50 |
| `views/l10n_pe_accounting_ple_views.xml` | Sin botón *Nuevo* en el PLE: las líneas solo se generan al contabilizar | P-34 |
| `views/l10n_pe_accounting_plame_views.xml` | Barra de estado Borrador / Exportado en el periodo PLAME | P-51, P-52 |
| `views/account_move_views.xml` | La detracción ya no se puede borrar desde la factura | P-41 |
| `views/res_config_settings_views.xml` | Etiquetas en las cuentas de retención y percepción | P-47 |
| `wizards/l10n_pe_accounting_closing_wizard.py` | No duplica provisiones del mismo periodo; valida AAAAMM; error claro sin diario general; referencia sin "Provisión" repetido | P-53 a P-55 |
| `wizards/l10n_pe_accounting_ple_export_wizard.py` | Nombre del TXT de 33 caracteres según la nomenclatura SUNAT; Periodo `AAAAMM00`; etiqueta *Libro* | P-44, P-45 |
| `wizards/l10n_pe_accounting_financial_report_wizard.py` | Título del reporte en la ventana (antes "Odoo") y columnas en español | P-57 |
| `wizards/..._retention_pay_wizard.py`, `..._perception_received_wizard.py` | Etiqueta *Proveedor* (antes "Partner") | P-47, P-49 |

## 7. Hallazgos durante las pruebas (no corregidos; fuera de la zona de Juan)

| # | Hallazgo | Zona | Evidencia |
|---|---|---|---|
| H-1 | En PowerShell 5, `Get-Content script.py \| docker compose exec -T ...` daña tildes y eñes: se guardó *"Arroz Coste??o 5kg"*, *"Banco de la Naci??n"* y *"Tingo Mar??a"* (se corrigieron a mano). Solución: ejecutar antes `$OutputEncoding = [Console]::InputEncoding = [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding`. **✅ Corregido:** en la prueba final se vio que eso no basta (salió *"Arroz CosteÃ±o"*): PowerShell 5 también **lee** el archivo como Windows-1252. Ahora los comandos usan `Get-Content -Encoding UTF8`, el script no tiene tildes en sus cadenas (`\u00f1`) y repara los nombres dañados | `CONFIGURACION.md` / script (Cristhopher) | [H-1](evidencias/hallazgo-tildes-script.png) |
| H-2 | Se pudo confirmar una factura **sin líneas** (F001-00000001, S/ 0.00). Su línea del PLE queda en 0 y el módulo no la actualiza si la factura se vuelve a confirmar | `models/account_move.py` (Cristhopher) | [H-2](evidencias/hallazgo-factura-sin-lineas.png) |
| H-3 | En el diario *Facturas*, el cliente con RUC salió con tipo **(03) Boleta** y hubo que elegir (01) Factura a mano. **✅ Corregido** en `pe_edi_sunat`: la serie del diario decide el tipo (F### → 01, B### → 03); ver P-19 | `pe_edi_sunat` (Andy) | [final-01](evidencias/final-01-factura-inafecta-aceptada.png) |
| H-4 | Retenciones y percepciones muestran el nombre técnico *l10n_pe_accounting.retention,1* en vez del número (falta `_rec_name`) | `models/` (Cristhopher) | [P48](evidencias/pruebas-P48-retencion.png) |
| H-5 | La tasa de una retención ya contabilizada sigue editable | `models/` | [P48](evidencias/pruebas-P48-retencion.png) |
| H-6 | Columnas en inglés: *Report Type, Name, Sign, State* (plantillas EEFF y periodos PLAME) | `models/` | [P36](evidencias/pruebas-P36-plantillas-eeff.png) |
| H-7 | El TXT de PLAME trae valores internos (`employee`, `onp`) en vez de los códigos de las tablas de SUNAT | `wizards/` / modelos | [P52](evidencias/pruebas-P52-plame-txt.png) |

El ejemplo de fila del TXT en [CONFIGURACION.md](CONFIGURACION.md) (sección 4) ya está actualizado: la fila
empieza con `20261200|` y el archivo tiene el nombre de 33 caracteres.

## 8. Limitaciones conocidas del addon (no forman parte de la migración)

- Las facturas siempre se envían como pago **al contado**; no se generan cuotas para ventas a crédito.
- La **percepción emitida** se agrega como una línea más de la factura y viaja en el XML como un
  ítem; según SUNAT debería ir como cargo aparte (código 51).
- Las **Guías de Remisión (GRE)** no se pudieron probar en vivo: requieren Client ID/Secret reales.
- El TXT del PLE no se validó con el aplicativo PLE de SUNAT. El número de columnas de los formatos
  8.1 y 14.1 puede no coincidir con la versión vigente.
- ~~Si SUNAT rechaza un envío, el estado *Error*/*Rechazado* y el log no se guardan, porque el error
  deshace la transacción (`pe_edi_sunat`).~~ **Corregido:** el botón ahora guarda el estado, el mensaje
  y el log, y muestra el error de SUNAT como notificación.

## 9. Resumen

| Grupo | Casos | ✅ | ❌ | ⬜ |
|---|---|---|---|---|
| Instalación | 4 | 4 | 0 | 0 |
| `pe_edi_sunat` | 12 | 9 | 0 | 3 |
| `pe_pos_edi_sunat` | 3 | 1 | 0 | 2 |
| `l10n_pe_accounting_pro` – menús | 10 | 10 | 0 | 0 |
| `l10n_pe_accounting_pro` – asistentes y reportes | 18 | 16 | 0 | 2 |
| **Total** | **47** | **40** | **0** | **7** |

Ningún caso falló. Los 7 no ejecutados son opcionales: envíos SUNAT adicionales y POS (zonas de
Andy y Lourdes), periodo inválido del PLE y diferencia de cambio (requiere moneda extranjera).
