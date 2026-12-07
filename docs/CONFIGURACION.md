# Configuración de la base de datos de prueba

Autor: Cristhopher · Parcial 4 – Arquitectura Plugin (grupo de 4)

Esta guía deja una base de Odoo 19 con una **empresa peruana de prueba** lista para probar los tres
plugins (`pe_edi_sunat`, `l10n_pe_accounting_pro` y `pe_pos_edi_sunat`). Todo se puede hacer con
comandos (sección 2) y la sección 3 explica dónde queda cada dato en las pantallas de Odoo.

> **Todos los datos son ficticios.** El RUC de la empresa coincide con el del certificado de prueba
> autofirmado. El usuario y la clave SOL (`MODDATOS` / `moddatos`) son los que SUNAT publica para su
> ambiente **Beta**. Nunca subas al repositorio un certificado (`.pfx`/`.p12`) ni una clave SOL real.

## 1. Datos de la empresa de prueba

| Dato | Valor |
|---|---|
| Base de datos | `parcial4` (usuario `admin`, contraseña `admin`, clave maestra `admin123`) |
| Empresa | EMPRESA DE PRUEBA PARCIAL 4 SAC |
| RUC | `20000000001` |
| País / moneda / plan contable | Perú / PEN / PCGE (`l10n_pe`) |
| Idioma | Español (PE) |
| Ambiente SUNAT | Beta (homologación) |
| Usuario / clave SOL | `MODDATOS` / `moddatos` (públicos de SUNAT Beta) |
| Certificado | Autofirmado de prueba, contraseña `123456`, válido 1 año |
| Diario de facturas | *Facturas*, serie **F001** |
| Diario de boletas | *Boletas*, serie **B001** |
| Punto de Venta | *Tienda Lima*: factura con F001, boleta con B001, cliente genérico *CLIENTES VARIOS* |

Contactos y productos que se crean:

| Tipo | Nombre | Documento | Para probar |
|---|---|---|---|
| Cliente | CLIENTE DE PRUEBA SAC | RUC `20100000009` | Factura (01) |
| Cliente | CLIENTE BOLETA DE PRUEBA | DNI `12345678` | Boleta (03) |
| Cliente | CLIENTES VARIOS | DNI `00000000` | Cliente genérico del POS |
| Proveedor | PROVEEDOR DE PRUEBA SAC | RUC `20000000028` | Facturas de compra, Registro de Compras, retenciones |
| Producto | Arroz Costeño 5kg | — | Venta normal con IGV 18 %, disponible en el POS |
| Servicio | Servicio de mantenimiento | — | Detracción SPOT código 037 (12 %) |

Los RUC tienen dígito verificador válido (módulo 11), así que Odoo y SUNAT los aceptan como formato.

## 2. Pasos con comandos (≈10 minutos)

Desde la carpeta del repositorio, en PowerShell.

**2.1. Levantar el despliegue** (si aún no lo hiciste):

```powershell
git clone --depth 1 --branch 19.0 https://github.com/odoo/odoo.git
docker compose up -d --build
```

**2.2. Crear la base con país Perú.** Abre http://localhost:8069 y completa el formulario:
nombre `parcial4`, usuario `admin`, contraseña `admin`, idioma *Spanish (PE)*, **país Perú**, sin datos
de demostración. Con país Perú, Odoo carga el plan contable PCGE al instalar Contabilidad.

**2.3. Instalar los tres plugins, en orden de dependencias:**

```powershell
docker compose exec odoo python odoo-bin -c /etc/odoo/odoo.conf -d parcial4 -i pe_edi_sunat --stop-after-init --no-http
docker compose exec odoo python odoo-bin -c /etc/odoo/odoo.conf -d parcial4 -i l10n_pe_accounting_pro --stop-after-init --no-http
docker compose exec odoo python odoo-bin -c /etc/odoo/odoo.conf -d parcial4 -i pe_pos_edi_sunat --stop-after-init --no-http
```

`pe_edi_sunat` instala automáticamente `account`, `l10n_pe`, `stock` y lo demás que declara en
`depends`. Comprobación: `docker compose exec db psql -U odoo -d parcial4 -c "select chart_template from res_company"`
debe devolver `pe`.

**2.4. Generar el certificado de prueba** (queda dentro del contenedor, no en el repositorio):

```powershell
Get-Content -Encoding UTF8 scripts\generar_certificado_prueba.py | docker compose exec -T odoo python -
```

**2.5. Configurar la empresa, los diarios, SUNAT, Contabilidad Perú y el POS:**

```powershell
$OutputEncoding = [Console]::InputEncoding = [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding
Get-Content -Encoding UTF8 scripts\configurar_base_prueba.py | docker compose exec -T odoo python odoo-bin shell -c /etc/odoo/odoo.conf -d parcial4 --no-http
```

Salida esperada:

```
Configurando la base 'parcial4'...
  ✔ Empresa: EMPRESA DE PRUEBA PARCIAL 4 SAC, RUC 20000000001, moneda PEN
  ✔ Diarios de venta: Facturas (F001) y Boletas (B001)
  ✔ Certificado: EMPRESA DE PRUEBA PARCIAL 4 SAC (estado: valid, vence ...)
  ✔ SUNAT: ambiente Beta, usuario SOL MODDATOS
  ✔ Contabilidad Perú: régimen general, IR 29.5 %, cuentas 40114 (retenciones) y 40113 (percepciones)
  ✔ Cuenta de detracciones: Banco de la nación 00-000-000001
  ✔ Usuario admin: Contabilidad (administrador), SUNAT (administrador), Contador Jefe
  ✔ Contactos: cliente RUC, cliente DNI, Clientes Varios y proveedor
  ✔ Productos: 'Arroz Costeño 5kg' (IGV 18 %) y 'Servicio de mantenimiento' (SPOT 037 - 12.0 %)
  ✔ Punto de Venta 'Tienda Lima': factura F001, boleta B001, cliente genérico CLIENTES VARIOS
Listo. Entra a http://localhost:8069 con admin / admin.
```

> **Tildes y eñes en PowerShell 5 (hallazgo H-1, corregido).** Sin `-Encoding UTF8`, PowerShell 5 lee el script
> con la codificación de Windows y nombres como *Arroz Costeño* llegan a Odoo como *"Arroz CosteÃ±o"*. Por eso los
> comandos usan `Get-Content -Encoding UTF8` y la línea `$OutputEncoding`. Además, el script ya no tiene tildes en
> sus cadenas (usa `\u00f1`, etc.), así que funciona aunque se olvide esa línea, y **repara** los nombres
> dañados por versiones anteriores al volver a ejecutarlo.

El script **se puede ejecutar varias veces**: busca cada registro antes de crearlo, así que no duplica
nada. Sirve también para "reparar" la configuración si alguien la cambió a mano.

> Si usas **Git Bash** en lugar de PowerShell, antepón `MSYS_NO_PATHCONV=1` a los comandos
> `docker compose exec ...`; si no, Git Bash convierte `/etc/odoo/odoo.conf` en una ruta de Windows
> y Odoo responde *"the config file ... doesn't exist"*.

## 3. Dónde queda cada dato en Odoo (configuración manual)

Si prefieres configurar a mano, o quieres revisar lo que hizo el script:

| Qué | Dónde | Valor |
|---|---|---|
| Nombre, dirección y RUC de la empresa | Ajustes → Empresas → *EMPRESA DE PRUEBA PARCIAL 4 SAC* | Tipo de identificación **RUC**, número `20000000001` |
| Serie de facturas | Contabilidad → Configuración → Diarios → *Facturas* | Activar *Usar documentos*; justo debajo aparece **Serie SUNAT**: `F001` |
| Serie de boletas | Igual, diario *Boletas* (crearlo: tipo Ventas, código `BOL`) | Serie SUNAT `B001` |
| Ambiente, usuario y clave SOL | Ajustes → *Facturación Electrónica SUNAT* | Beta, `MODDATOS`, `moddatos` |
| Certificado digital | Facturación Electrónica SUNAT → Configuración → Certificados digitales → Nuevo → subir el `.pfx`, contraseña `123456` → *Validar* | Estado **Válido**; luego elegirlo en Ajustes como certificado activo |
| Régimen tributario y tasa de IR | Ajustes → *Contabilidad Perú* → Régimen tributario | General, 29.5 % |
| Cuenta de detracciones | Ajustes → *Contabilidad Perú* → Detracciones (SPOT) | Banco de la Nación `00-000-000001`, marcada como **de confianza** (en la cuenta bancaria: *Enviar dinero*) |
| Cuentas de retenciones | Ajustes → *Contabilidad Perú* → Retenciones de IGV | `4011400` IGV – Régimen de retenciones (por pagar y retenido por terceros) |
| Cuentas de percepciones | Ajustes → *Contabilidad Perú* → Percepciones de IGV | `4011300` IGV – Régimen de percepciones (por pagar y por aplicar) |
| Detracción de un servicio | Inventario/Ventas → Productos → *Servicio de mantenimiento* | Categoría SPOT `037 Demás servicios gravados con el IGV` |
| Diarios del POS | Punto de Venta → Configuración → Ajustes → *Tienda Lima* → *Facturación Electrónica SUNAT* | Factura: *Facturas* (F001); Boleta: *Boletas* (B001); cliente genérico *CLIENTES VARIOS* |
| Permisos del administrador | Ajustes → Usuarios → *Administrator* | Contabilidad: Administrador · Facturación Electrónica SUNAT: Administrador · Contabilidad Perú: Contador Jefe |

*Ajustes → Contabilidad Perú* después de ejecutar el script (las cuentas de retención y percepción
aparecen al marcar *Es Agente de…*):

![Ajustes de Contabilidad Perú](evidencias/config-01-ajustes-contabilidad-peru.png)

Diario *Facturas* con *Usa Documentos* activado y **Serie SUNAT F001**:

![Diario Facturas con serie F001](evidencias/config-02-diario-serie-F001.png)

Los ajustes de *Facturación Electrónica SUNAT* y el certificado validado se ven en las capturas de Andy:
[ajustes SUNAT](evidencias/05-andy-ajustes-sunat.png) y [certificado válido](evidencias/06-andy-certificado-valido.png).

### Agente de retención y de percepción (desactivados a propósito)

El script deja las cuentas listas pero **no** marca a la empresa como agente de retención ni de
percepción. Si se activa *Es Agente de Percepción*, `l10n_pe_accounting_pro` agrega un 2 % a **todas**
las facturas de venta al validarlas, lo que cambiaría los totales de las pruebas de facturación
electrónica de los demás. Para probar estas funciones:

1. Ajustes → *Contabilidad Perú* → marcar *Es Agente de Percepción* (o *de Retención*) → Guardar.
2. Hacer la prueba (sección 4).
3. Volver a desmarcarlo, o ejecutar otra vez `configurar_base_prueba.py`, que lo deja desactivado.

## 4. Verificación rápida

Con la base configurada, estas operaciones deben funcionar (se probaron en el despliegue Docker):

| Prueba | Cómo | Resultado esperado |
|---|---|---|
| Factura | Contabilidad → Clientes → Facturas → Nuevo: diario *Facturas*, cliente RUC, *Servicio de mantenimiento* → Confirmar | Número **F001-00000001**, tipo (01) Factura, total S/ 1 770.00 |
| XML firmado | En la factura: *Generar XML* | Estado SUNAT *Por enviar*, archivo `20000000001-01-F001-00000001.xml` |
| Envío a SUNAT Beta | *Generar y enviar a SUNAT* | *Aceptado por SUNAT* con CDR (requiere internet) |
| Detracción | La misma factura | Contabilidad Perú → Detracciones: registro del 12 % sobre el total |
| Registro de Ventas (PLE) | La misma factura | Contabilidad Perú → PLE → Registro de Ventas: línea serie `F001`, número `00000001` |
| Boleta | Nueva factura con diario *Boletas* y cliente DNI, *Arroz Costeño 5kg* | Número **B001-00000001**, tipo (03) Boleta, total S/ 34.81 |
| Registro de Compras | Contabilidad → Proveedores → Facturas: proveedor RUC, número `F001-00000123` → Confirmar | Línea en PLE → Registro de Compras, serie `F001` |
| POS | Punto de Venta → *Tienda Lima* → vender *Arroz Costeño 5kg* → Efectivo → Validar | Ticket con boleta **B001-…** y QR |

Factura **F001-00000001** confirmada: serie del diario, tipo (01) Factura, total S/ 1 770.00 y el
botón *Generar y enviar a SUNAT*. Las pestañas *SUNAT* y *Perú - Contabilidad Pro* las agregan los plugins:

![Factura F001-00000001](evidencias/config-03-factura-F001.png)

Al confirmarla, `l10n_pe_accounting_pro` crea solo la **detracción** (12 % de S/ 1 770.00 = S/ 212.40)…

![Detracción de la factura F001-00000001](evidencias/config-04-detraccion.png)

…y la línea del **Registro de Ventas e Ingresos**. Aquí ya figura *Exportado* porque se generó el TXT
(*PLE → Exportar TXT*, libro *Registro de Ventas e Ingresos*, periodo `202612`):

![Registro de Ventas con la factura F001-00000001](evidencias/config-05-registro-ventas.png)

Contenido del TXT exportado (`LE2000000000120261200140100001111.txt`, 33 caracteres según la nomenclatura SUNAT):

```
20261200|1|1|2026-12-07|01|F001|00000001|6|20100000009|CLIENTE DE PRUEBA SAC|1500.00|0.00|0.00|270.00|0.00|1770.00|PEN|1.000|||@
```

## 5. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| La factura sale como `F 00000001` y no `F001-00000001` | El diario no tiene *Serie SUNAT* | Poner `F001` en el diario (sección 3) **antes** de confirmar la primera factura |
| Al confirmar una factura: *"La cuenta bancaria de la empresa (00-000-000001 - Banco de la nación) ... no es de confianza"* | Novedad de Odoo 19: una cuenta bancaria propia debe ser "de confianza" para aparecer en facturas | Clic en *Ajustes bancarios* → abrir la cuenta → *Enviar dinero* (o ejecutar el script, que ya la marca) |
| En una factura con diario *Facturas* sale tipo **(03) Boleta** | El cliente tiene DNI, no RUC | Para facturas, usar un cliente con RUC; para boletas, usar el diario *Boletas* (serie B001) |
| No aparece el menú *Contabilidad Perú* o *Facturación Electrónica SUNAT* | El usuario no tiene los grupos | Asignarlos en Ajustes → Usuarios (sección 3) o ejecutar el script |
| Certificado en estado *Error* | Contraseña distinta de `123456` o archivo equivocado | Volver a generarlo (2.4) y ejecutar el script (2.5) |
| *"No se encontró /var/lib/odoo/certificado_prueba.pfx"* al ejecutar el script | No se generó el certificado o se recreó el volumen `odoo-data` | Repetir 2.4 y luego 2.5 |
| Tildes dañadas: *"Arroz CosteÃ±o 5kg"* o *"Banco de la NaciÃ³n"* | PowerShell 5 leyó el script sin `-Encoding UTF8` (H-1) | Volver a ejecutar 2.5 con los comandos de arriba: el script repara los nombres |
| `Port 8069 is already allocated` al levantar Docker | El Parcial 3 sigue corriendo | `docker compose down` en la carpeta del Parcial 3 |
| Al validar en el POS: *"No se ha podido encontrar Wkhtmltopdf"* | Imagen construida antes del PR #5 | `docker compose up -d --build` |
