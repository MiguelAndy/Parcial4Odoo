# =============================================================
#  Parcial 4 - Odoo 19 (código fuente) + addons de Facturación Electrónica
#  (repositorio https://github.com/odoo/odoo, rama 19.0)
#  No usa la imagen oficial "odoo": instala dependencias y
#  ejecuta odoo-bin igual que en la instalación nativa.
# =============================================================
FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1

# 1) Librerías del sistema que necesitan los paquetes de requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        libldap2-dev libsasl2-dev \
        libxml2-dev libxslt1-dev \
        libjpeg-dev zlib1g-dev libffi-dev libssl-dev \
        fonts-noto-cjk curl \
    && rm -rf /var/lib/apt/lists/*

# 1b) wkhtmltopdf: Odoo lo usa para generar TODOS los PDF (facturas, boletas,
#     representación impresa con QR de pe_edi_sunat, tickets en PDF del POS).
#     Sin él aparece: "No se ha podido encontrar Wkhtmltopdf en el sistema".
#     Se instala la versión 0.12.6.1 con Qt parchado que recomienda Odoo,
#     para la arquitectura de la máquina (amd64 en Windows/Intel, arm64 en Mac M1/M2).
RUN ARCH="$(dpkg --print-architecture)" \
    && curl -fsSL -o /tmp/wkhtmltox.deb \
       "https://github.com/wkhtmltopdf/packaging/releases/download/0.12.6.1-3/wkhtmltox_0.12.6.1-3.bookworm_${ARCH}.deb" \
    && apt-get update \
    && apt-get install -y --no-install-recommends /tmp/wkhtmltox.deb \
    && rm -rf /tmp/wkhtmltox.deb /var/lib/apt/lists/*

# 2) Usuario sin privilegios para correr Odoo (buena práctica)
RUN useradd -m -d /opt/odoo -s /bin/bash odoo \
    && mkdir -p /var/lib/odoo /etc/odoo \
    && chown -R odoo:odoo /var/lib/odoo

# 3) Dependencias Python (se copia solo requirements.txt primero
#    para aprovechar la caché de capas de Docker)
COPY odoo/requirements.txt /tmp/requirements.txt
RUN pip install --upgrade pip setuptools wheel \
    && pip install -r /tmp/requirements.txt

# 4) Código fuente clonado del repositorio + configuración
COPY --chown=odoo:odoo odoo/ /opt/odoo/src/
COPY --chown=odoo:odoo odoo.docker.conf /etc/odoo/odoo.conf

# 5) Plugins (addons) de Facturación Electrónica Perú
COPY --chown=odoo:odoo custom-addons/ /mnt/extra-addons/

USER odoo
WORKDIR /opt/odoo/src
EXPOSE 8069

CMD ["python", "odoo-bin", "-c", "/etc/odoo/odoo.conf"]
