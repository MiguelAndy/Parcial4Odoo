# Parcial 4 – Arquitectura Plugin: Facturación Electrónica Perú en Odoo 19

**Encargo:** agregar los addons de Facturación Electrónica de
https://github.com/luissalvador1987/l10n_pe_accounting_pro al despliegue del Parcial 3 (Odoo 19 desde el código fuente + Docker).
**Grupo de 4 personas.**

---

## 1. Qué vamos a hacer

En Odoo, un **addon** es un plugin: una carpeta con un `__manifest__.py` que declara de qué otros módulos depende (`depends`). Odoo lo descubre en el `addons_path`, lo registra y, al instalarlo, **extiende** modelos y vistas existentes (`_inherit`) sin tocar el núcleo. Eso es la arquitectura plugin que vamos a demostrar.

El repositorio trae 3 addons:

| Addon | Qué hace | Depende de |
|---|---|---|
| `pe_edi_sunat` | Facturación electrónica directa a SUNAT: XML UBL 2.1 firmado, envío SOAP, CDR, QR, guías de remisión | `l10n_pe`, `l10n_latam_invoice_document`, `account_debit_note`, `account`, `mail` |
| `l10n_pe_accounting_pro` | Contabilidad peruana avanzada: PLE, detracciones, retenciones/percepciones, activos | `l10n_pe`, **`pe_edi_sunat`**, `account`, `mail` |
| `pe_pos_edi_sunat` | Facturación electrónica desde el Punto de Venta | `point_of_sale`, **`pe_edi_sunat`** |

### ⚠️ El problema principal: los addons son para Odoo 18, nuestro despliegue es Odoo 19

Los manifiestos dicen `'version': '18.0.x'`. Odoo 19 revisa eso al cargar los módulos y, si no coincide, los marca como **no instalables** (`The module ... has an incompatible version, setting installable=False`). Por eso el trabajo real del parcial es **portar (migrar) los addons de Odoo 18 a Odoo 19** y luego instalarlos en nuestro despliegue.

> Plan B, si la migración se complica: cambiar el despliegue a Odoo 18 (rama `18.0` en vez de `19.0`). Funciona, pero ya no es "el despliegue del Parcial 3".

---

## 2. Estructura del repositorio

```
parcial4-odoo/
├── README.md              ← este plan
├── Dockerfile             ← Odoo 19 desde el código + copia custom-addons/
├── docker-compose.yml     ← monta custom-addons/ en vivo en el contenedor
├── odoo.docker.conf       ← addons_path = núcleo + /mnt/extra-addons
├── odoo.local.conf        ← addons_path = núcleo + ..\custom-addons
├── custom-addons/         ← LOS PLUGINS
│   ├── pe_edi_sunat/
│   ├── l10n_pe_accounting_pro/
│   └── pe_pos_edi_sunat/
├── docs/                  ← arquitectura, pruebas y capturas
└── odoo/                  ← código de Odoo 19 (NO se sube; cada uno lo clona)
```

---

## 3. Reparto del trabajo (en paralelo y en partes iguales)

Los **4 migran código** (≈1 400 líneas cada uno) y cada uno tiene además **una tarea extra**. Trabajamos en **dos parejas**, una por addon grande; cada persona es **dueña de sus carpetas** y solo ella las modifica, así no hay conflictos al juntar.

| # | Integrante | Rama | Migra (dueño de) | Líneas aprox. | Tarea extra |
|---|---|---|---|---|---|
| 1 | Andy | `port/pe_edi_sunat` | `pe_edi_sunat/`: `__manifest__.py`, `security/`, `models/`, `views/`, `report/` | ~1 050 | Integración: revisar y fusionar los Pull Requests, prueba final con los 3 addons |
| 2 | Lourdes | `port/pe_edi_sunat` y `port/pe_pos_edi_sunat` | `pe_edi_sunat/tools/` (XML UBL, firma, SOAP, QR) + todo `pe_pos_edi_sunat/` | ~1 270 | `docs/ARQUITECTURA-PLUGIN.md` |
| 3 | Cristhopher | `port/l10n_pe_accounting_pro` | `l10n_pe_accounting_pro/`: `__manifest__.py`, `security/`, `models/`, `data/` | ~1 690 | Base de datos de prueba con empresa peruana y `docs/CONFIGURACION.md` |
| 4 | Juan | `port/l10n_pe_accounting_pro` | `l10n_pe_accounting_pro/`: `views/`, `wizards/`, `report/` | ~1 560 | `docs/PRUEBAS.md`: plan de pruebas y capturas finales |

**Parejas:** Andy + Lourdes comparten la rama `port/pe_edi_sunat` (empiezan hoy); Cristhopher + Juan comparten `port/l10n_pe_accounting_pro`. Como cada uno toca carpetas distintas, basta con hacer `git pull` antes de cada `git push`. El dueño del `__manifest__.py` es el único que lo edita: si otro necesita agregar o quitar un archivo de la lista `data`, se lo pide.

### Qué hace cada uno

**Integrante 1 – Andy (`pe_edi_sunat`: núcleo)**
1. **Hito M1 (prioridad):** junto con Lourdes, dejar `pe_edi_sunat` **instalable** en Odoo 19 y fusionarlo a `main`. Los demás lo necesitan para instalar sus addons.
2. Corregir los errores de modelos y vistas hasta que todos sus menús abran (certificado, diarios, facturas, guías, log).
3. Extra: revisar y fusionar los Pull Requests; prueba final en una base de datos nueva con los 3 addons.

**Integrante 2 – Lourdes (`pe_edi_sunat/tools/` + `pe_pos_edi_sunat`)**
1. Revisar y migrar `tools/` (generación del XML UBL 2.1, firma digital, envío SOAP, QR). Es Python puro, así que se puede revisar desde el inicio.
2. Prueba con Andy: crear una factura serie `F001`, generar el XML firmado y el PDF con QR.
3. Después de M1: migrar `pe_pos_edi_sunat` en la rama `port/pe_pos_edi_sunat` e instalarlo.
4. Extra: `docs/ARQUITECTURA-PLUGIN.md` (qué es un addon, manifiesto, `depends`, `_inherit`, `addons_path`, diagrama de dependencias de los 3 addons). Puede empezarlo ya.

**Integrante 3 – Cristhopher (`l10n_pe_accounting_pro`: núcleo)**
1. Desde el inicio: manifiesto, grupos de seguridad, `_sql_constraints` y modelos (checklist de la sección 6).
2. Cuando M1 esté en `main`: `git merge main`, instalar y corregir errores de modelos y datos.
3. Extra: crear la base de datos de prueba con empresa peruana (país Perú, RUC, diarios con series `F001`/`B001`) y documentar los pasos en `docs/CONFIGURACION.md`.

**Integrante 4 – Juan (`l10n_pe_accounting_pro`: vistas, asistentes y reportes)**
1. Desde el inicio: revisar `views/`, `wizards/` y `report/` contra Odoo 19.
2. Cuando el módulo instale: abrir cada menú de *Contabilidad Perú* y cada asistente (PLE, PLAME, detracciones, retenciones, cierre, reporte financiero) y corregir lo que falle.
3. Extra: `docs/PRUEBAS.md` con el plan de pruebas y las capturas de los 3 addons funcionando.

### Orden de los hitos

```
Repo inicial (listo) ─► Todos empiezan en paralelo con lo que no depende de nadie
Andy + Lourdes: M1 (pe_edi_sunat instalable) ─► merge a main
                                     ─► Cristhopher y Juan hacen git merge main e instalan l10n_pe_accounting_pro
                                     ─► Lourdes instala pe_pos_edi_sunat
Todos: Pull Requests ─► Andy integra ─► prueba final
```

---

## 4. Levantar el proyecto (cada integrante)

Requisitos: lo mismo que el Parcial 3 (Git, Docker Desktop; Python 3.12 y PostgreSQL solo si van a usar la instalación nativa).

```powershell
cd "$HOME\Documents"
git clone https://github.com/MiguelAndy/Parcial4Odoo.git parcial4-odoo
cd parcial4-odoo
git clone --depth 1 --branch 19.0 https://github.com/odoo/odoo.git
docker compose up -d --build
```

Abrir http://localhost:8069 y crear la base de datos **`parcial4`**, con **país: Perú** (así se instala `l10n_pe`).

> Si tienes levantado el Parcial 3, detenlo antes (`docker compose down` en su carpeta): ambos usan el puerto 8069.

### Comandos del día a día

```powershell
# Ver el log en vivo (aquí aparecen los errores de los addons)
docker compose logs -f odoo

# Cambiaste archivos .py → reiniciar Odoo
docker compose restart odoo

# Instalar o actualizar un addon por consola (cambia el nombre del módulo)
docker compose exec odoo python odoo-bin -c /etc/odoo/odoo.conf -d parcial4 -i pe_edi_sunat --stop-after-init --no-http
docker compose exec odoo python odoo-bin -c /etc/odoo/odoo.conf -d parcial4 -u pe_edi_sunat --stop-after-init --no-http
```

Gracias al volumen `./custom-addons:/mnt/extra-addons`, lo que editas en tu carpeta se ve en el contenedor sin reconstruir la imagen.

---

## 5. Git: cómo trabajamos

### Crear el repositorio (solo Andy, una vez — ya hecho)

```powershell
cd "$HOME\Documents\parcial4-odoo"

# 1. Traer los addons originales (rama 18.0) a custom-addons/
git clone --depth 1 --branch 18.0 https://github.com/luissalvador1987/l10n_pe_accounting_pro.git tmp-addons
mkdir custom-addons, docs
Move-Item tmp-addons\pe_edi_sunat, tmp-addons\l10n_pe_accounting_pro, tmp-addons\pe_pos_edi_sunat custom-addons\
Copy-Item tmp-addons\LICENSE custom-addons\LICENSE
New-Item docs\.gitkeep -ItemType File

# 2. Código de Odoo 19 (copiado del Parcial 3, no se sube)
Copy-Item -Recurse ..\parcial3-odoo\odoo .\odoo

# 3. Primer commit
git init
git add .
git status          # NO debe aparecer odoo/ ni tmp-addons/
git commit -m "Estructura inicial: despliegue Odoo 19 + addons originales (18.0)"
git branch -M main
git remote add origin https://github.com/MiguelAndy/Parcial4Odoo.git
git push -u origin main
```

Luego, en GitHub: **Settings → Collaborators → Add people** para los 3 integrantes. Al final, la carpeta `tmp-addons` se puede borrar (está en `.gitignore`).

> Crear el repositorio como **privado**: los manifiestos de los addons declaran licencia OPL-1.

### Flujo de cada integrante

```powershell
# Una vez: crear tu rama
git checkout main
git pull
git checkout -b port/pe_edi_sunat        # tu rama (tabla de la sección 3)
# Si tu pareja ya creó la rama, en lugar de la línea anterior:
#   git fetch
#   git checkout port/pe_edi_sunat

# Muchas veces: guardar y subir avances
git add custom-addons/pe_edi_sunat/models # solo TUS carpetas
git commit -m "pe_edi_sunat: grupos de seguridad migrados a privilegios (Odoo 19)"
git pull                                 # trae lo que subió tu pareja
git push -u origin port/pe_edi_sunat     # la primera vez con -u, luego solo git push

# Traer lo que otros ya fusionaron en main
git checkout main
git pull
git checkout port/pe_edi_sunat
git merge main
```

Cuando una parte funcione: en GitHub, **Compare & pull request** (base: `main`). Andy revisa y fusiona.

**Reglas para no chocar:**
- Toca solo las carpetas de las que eres dueño. Si necesitas un cambio en otra, pídeselo al dueño.
- Commits pequeños y frecuentes, con mensajes que digan qué cambió.
- Nunca subas certificados (`.pfx`, `.p12`) ni claves SOL. El `.gitignore` ya los bloquea.
- Antes de abrir un Pull Request: `git merge main` y prueba que siga instalando.

---

## 6. Checklist de migración Odoo 18 → 19

Revisado contra el código de Odoo 19. Empezar por esto y después corregir lo que diga el log al instalar.

1. **Versión del manifiesto** (`__manifest__.py`): `'18.0.1.0.0'` → `'19.0.1.0.0'`. Sin esto, Odoo 19 no deja instalar el módulo.
2. **Grupos de seguridad** (`security/*_groups.xml`): en Odoo 19, `res.groups` ya no usa `category_id`, usa `privilege_id`; y `users` pasó a llamarse `user_ids`.

   Antes (Odoo 18):
   ```xml
   <record id="group_pe_edi_user" model="res.groups">
       <field name="name">Usuario de Facturación Electrónica</field>
       <field name="category_id" ref="module_category_pe_edi"/>
   </record>
   ```
   Después (Odoo 19):
   ```xml
   <record id="privilege_pe_edi" model="res.groups.privilege">
       <field name="name">Facturación Electrónica SUNAT</field>
       <field name="category_id" ref="module_category_pe_edi"/>
   </record>
   <record id="group_pe_edi_user" model="res.groups">
       <field name="name">Usuario de Facturación Electrónica</field>
       <field name="privilege_id" ref="privilege_pe_edi"/>
   </record>
   ```
3. **Restricciones SQL**: Odoo 19 usa `models.Constraint(...)` en lugar de la lista `_sql_constraints` (aparece en `l10n_pe_accounting_pro`). Ver ejemplos en `odoo/addons/base/models/res_groups.py`.
4. **Acciones con `target = inline`**: ese valor ya no existe en Odoo 19 (válidos: `current`, `new`, `fullscreen`, `main`). En las acciones de *Ajustes* basta con **borrar** la línea `<field name="target">inline</field>`, como hace el propio Odoo 19. Ya corregido en `pe_edi_sunat`; **pendiente en `l10n_pe_accounting_pro/views/l10n_pe_accounting_menus.xml` (Juan)**.
5. **Dependencias que faltan en el manifiesto**: si sale `unknown comodel_name 'x.y'`, el módulo usa un modelo de otro addon que no declaró en `depends`. Ejemplo real: `pe_edi_sunat` usaba `stock.picking` sin depender de `stock` (corregido).
6. **Instalar y leer el log** (`docker compose logs -f odoo`): corregir error por error, actualizar el módulo y repetir hasta que instale y cada menú abra sin errores.

> **Consejo:** este paso es ideal para Claude Code. Abre la terminal en la carpeta `parcial4-odoo` y pídele, por ejemplo: *"Porta custom-addons/pe_edi_sunat de Odoo 18 a Odoo 19. El código de Odoo 19 está en ./odoo; úsalo como referencia. Empieza por el checklist del README."* Luego pégale los errores del log.
