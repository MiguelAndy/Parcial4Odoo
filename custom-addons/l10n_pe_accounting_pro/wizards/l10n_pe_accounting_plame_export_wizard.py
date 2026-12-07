# -*- coding: utf-8 -*-
import base64

from odoo import _, fields, models
from odoo.exceptions import UserError


# H-7: códigos de las tablas paramétricas de la Planilla Electrónica (SUNAT) en vez de los
# valores internos de Odoo. Tabla 8 (tipo de trabajador): 20 Obrero, 21 Empleado.
# Tabla 11 (régimen pensionario): 02 ONP (DL 19990), 21 SPP Integra, 23 SPP Profuturo,
# 24 SPP Prima, 25 SPP Habitat. Los trabajadores independientes (4ta categoría) no van en la
# Tabla 8 y "sin régimen" no tiene código: se dejan vacíos.
TIPO_TRABAJADOR_SUNAT = {'employee': '21', 'worker': '20'}
REGIMEN_PENSIONARIO_SUNAT = {
    'onp': '02', 'afp_integra': '21', 'afp_profuturo': '23', 'afp_prima': '24', 'afp_habitat': '25',
}


class L10nPeAccountingPlameExportWizard(models.TransientModel):
    _name = 'l10n_pe_accounting.plame.export.wizard'
    _description = 'Exportar información para PLAME/T-Registro'

    period_id = fields.Many2one('l10n_pe_accounting.plame.period', string="Periodo", required=True)

    def action_export(self):
        self.ensure_one()
        period = self.period_id
        if not period.line_ids:
            raise UserError(_("El periodo no tiene trabajadores cargados."))

        rows = []
        for line in period.line_ids:
            w = line.worker_id
            rows.append('|'.join([
                period.period, w.dni or '', w.name or '', TIPO_TRABAJADOR_SUNAT.get(w.worker_type, ''),
                REGIMEN_PENSIONARIO_SUNAT.get(w.pension_regime, ''), w.afp_cuspp or '', '%.2f' % line.basic_remuneration,
                '%.2f' % line.bonuses, '%.2f' % line.overtime, '%.2f' % line.gross_income,
                '%.2f' % line.essalud_contribution, '%.2f' % line.pension_contribution,
                '%.2f' % line.income_tax_retention, '%.2f' % line.net_pay,
            ]))
        content = '\r\n'.join(rows) + '\r\n'
        filename = "PLAME_%s_%s.txt" % (period.company_id.vat or 'RUC', period.period)
        attachment = self.env['ir.attachment'].create({
            'name': filename, 'type': 'binary',
            'datas': base64.b64encode(content.encode('iso-8859-1', errors='replace')),
            'res_model': self._name, 'res_id': self.id,
        })
        period.state = 'exported'
        return {
            'type': 'ir.actions.act_url', 'url': '/web/content/%d?download=true' % attachment.id,
            'target': 'self',
        }
