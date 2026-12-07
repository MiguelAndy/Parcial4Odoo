# Resultados finales – Parcial 4

Esta carpeta reúne **todas las pruebas finales** del proyecto en un solo lugar.
El detalle de cada caso está en [PRUEBAS.md](../PRUEBAS.md); aquí están los resultados y sus evidencias.

## Resumen

| Tipo de prueba | Resultado |
|---|---|
| Pruebas unitarias automáticas de `pe_edi_sunat/tools/` | **13 de 13 ✅** |
| Prueba final integrada (base nueva, 3 addons desde cero) | **7 de 7 ✅** |
| Pruebas con SUNAT Beta: factura, boleta, nota de crédito, factura desde el POS | **Todas aceptadas (CDR 0) ✅** |
| **Reproducibilidad:** clonar el repositorio desde GitHub en otra carpeta, descargar Odoo 19 oficial, `docker compose up --build`, instalar los 3 addons y ejecutar las pruebas unitarias | **✅ Sin errores** ([captura](prueba-clon-desde-cero.png)) |
| Plan de pruebas completo ([PRUEBAS.md](../PRUEBAS.md)) | **49 casos: 45 ✅, 0 fallidos**, 4 no ejecutables en el ambiente Beta |

## 0. Reproducibilidad: el repositorio funciona solo

Se clonó el repositorio **desde GitHub** en una carpeta nueva (`prueba-inge`), sin nada del equipo de desarrollo,
siguiendo la sección 7 del [README](../../README.md): Odoo 19 desde su repositorio oficial, `docker compose up -d --build`,
base nueva con país Perú, instalación de los 3 addons (69 módulos cargados, sin errores) y las 13 pruebas unitarias en OK.

![Clon desde cero: instalación sin errores y 13 pruebas OK](prueba-clon-desde-cero.png)

## 1. Pruebas unitarias automáticas

Comprueban, sin base de datos, el "motor" de facturación electrónica (`tools/`): el Catálogo 05 de SUNAT, que la
firma digital siga siendo válida después de guardar el XML en **ISO-8859-1**, que se detecte una alteración del
XML, el nombre oficial del archivo, el ZIP, el QR y el monto en letras.

Código: [`custom-addons/pe_edi_sunat/tests_unitarios/test_tools.py`](../../custom-addons/pe_edi_sunat/tests_unitarios/test_tools.py)

```powershell
docker compose exec odoo python -m unittest discover -v -s /mnt/extra-addons/pe_edi_sunat/tests_unitarios
```

![13 pruebas unitarias OK](prueba-unitarias-13-ok.png)

## 2. Prueba final integrada (base de datos nueva `parcial4final`)

Los 3 addons instalados desde cero en orden de `depends` y la empresa configurada con `scripts/configurar_base_prueba.py`.

| # | Prueba | Resultado | Evidencia |
|---|---|---|---|
| 1 | Instalar `pe_edi_sunat`, `l10n_pe_accounting_pro` y `pe_pos_edi_sunat` | ✅ Sin errores | Consola |
| 2 | Factura a cliente con RUC en el diario *Facturas* | ✅ Sale sola como **(01) Factura** | [final-01](final-01-factura-inafecta-aceptada.png) |
| 3 | Factura con una línea **sin IGV** (inafecta) | ✅ **Aceptada por SUNAT** (Catálogo 05 corregido) | [final-01](final-01-factura-inafecta-aceptada.png) |
| 4 | Factura aceptada → *Restablecer a borrador* | ✅ Bloqueado (el botón desaparece) | [final-01](final-01-factura-inafecta-aceptada.png) |
| 5 | Factura con **IGV 18 %** | ✅ **Aceptada por SUNAT** | [final-02](final-02-factura-igv-aceptada.png) |
| 6 | Venta en el **POS** | ✅ Boleta B001 con QR | [final-03](final-03-pos-boleta.png) |
| 7 | *Contabilidad Perú → Registro de Ventas* | ✅ Las facturas aparecen solas (los plugins trabajan juntos) | [final-04](final-04-registro-ventas.png) |

![Factura aceptada sin el botón Restablecer a borrador](final-01-factura-inafecta-aceptada.png)
![Factura con IGV aceptada](final-02-factura-igv-aceptada.png)
![Boleta desde el POS](final-03-pos-boleta.png)
![Registro de Ventas](final-04-registro-ventas.png)

## 3. Pruebas con SUNAT Beta: todos los tipos de comprobante

| Prueba | Comprobante | Resultado | Evidencia |
|---|---|---|---|
| Boleta desde Facturación (cliente con DNI) | **B001-00000003** (03) | ✅ Aceptada | [P15](prueba-P15-boleta-aceptada.png) |
| Nota de crédito de una factura | **F001-00000008** (07) | ✅ Aceptada, CDR 0 | [P16](prueba-P16-nota-credito.png) |
| Factura desde el POS a cliente con RUC | **F001-00000009** (01) | ✅ Aceptada | [ticket](prueba-P21-pos-factura-ruc.png), [PDF](prueba-P21-pdf-factura-pos.pdf) |
| Registro técnico de envíos | — | ✅ Una línea por generación y envío | [P17](prueba-P17-registro-tecnico.png) |
| Factura sin líneas (hallazgo H-2) | — | ✅ Odoo no deja confirmarla | [H-2](prueba-H2-sin-lineas.png) |

![Boleta B001 aceptada](prueba-P15-boleta-aceptada.png)
![Nota de crédito aceptada](prueba-P16-nota-credito.png)
![Factura desde el POS](prueba-P21-pos-factura-ruc.png)
![Registro técnico](prueba-P17-registro-tecnico.png)
![Factura sin líneas bloqueada](prueba-H2-sin-lineas.png)

## 4. XML firmado en ISO-8859-1 (Manual del Programador de SUNAT, p. 11)

Carpeta [xml-firmado-F001-00000003/](xml-firmado-F001-00000003/): factura con tildes y ñ
(*"Cámara de visión nocturna – diseño año 2026"*) **aceptada por SUNAT**.

| Archivo | Qué es |
|---|---|
| `20000000001-01-F001-00000003.xml` | XML UBL 2.1 firmado; primera línea `<?xml version="1.0" encoding="ISO-8859-1" standalone="no"?>` |
| `20000000001-01-F001-00000003-CDR.zip` | Constancia de recepción (CDR) devuelta por SUNAT |
| `F001-00000003.pdf` | Representación impresa con código QR |
