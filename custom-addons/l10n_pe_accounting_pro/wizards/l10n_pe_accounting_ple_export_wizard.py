# -*- coding: utf-8 -*-
import base64

from odoo import _, fields, models
from odoo.exceptions import UserError


def _txt(value):
    if value is None or value is False:
        return ''
    return str(value)


def _amount(value):
    return '%.2f' % (value or 0.0)


def _ple_period(period):
    """Campo 1 del PLE (Periodo): AAAAMM00 para libros mensuales."""
    return '%s00' % period if period and len(period) == 6 else _txt(period)


class L10nPeAccountingPleExportWizard(models.TransientModel):
    _name = 'l10n_pe_accounting.ple.export.wizard'
    _description = 'Exportar Registro de Compras / Ventas (PLE)'

    company_id = fields.Many2one('res.company', string="Empresa", default=lambda self: self.env.company,
                                  required=True)
    period = fields.Char(string="Periodo (AAAAMM)", required=True)
    book_type = fields.Selection([
        ('purchase', 'Registro de Compras (Formato 8.1)'),
        ('sale', 'Registro de Ventas e Ingresos (Formato 14.1)'),
    ], string="Libro", required=True, default='purchase')

    def action_export(self):
        self.ensure_one()
        period = (self.period or '').strip()
        if len(period) != 6 or not period.isdigit() or not 1 <= int(period[4:]) <= 12:
            raise UserError(_("El periodo debe tener el formato AAAAMM (por ejemplo 202612)."))
        ruc = self.company_id.l10n_pe_edi_get_ruc() if hasattr(
            self.company_id, 'l10n_pe_edi_get_ruc') else (self.company_id.vat or '').replace('PE', '')

        if self.book_type == 'purchase':
            lines = self.env['l10n_pe_accounting.ple.purchase.line'].search([
                ('company_id', '=', self.company_id.id), ('period', '=', self.period)])
            book_code = '080100'
            row_builder = self._build_purchase_row
        else:
            lines = self.env['l10n_pe_accounting.ple.sale.line'].search([
                ('company_id', '=', self.company_id.id), ('period', '=', self.period)])
            book_code = '140100'
            row_builder = self._build_sale_row

        if not lines:
            raise UserError(_(
                "No hay líneas generadas para el periodo %s. Estas se generan automáticamente al "
                "contabilizar cada comprobante de compra/venta de ese periodo.") % self.period)

        rows = [row_builder(line) for line in lines]
        content = '\r\n'.join(rows) + '\r\n'
        # Nomenclatura SUNAT (33 caracteres): LE + RUC + AAAAMM00 + código de libro
        # + oportunidad (00) + indicador de operaciones (1: empresa operativa)
        # + contenido (1: con información) + moneda (1: soles) + generado por PLE (1).
        filename = "LE%s%s00%s001111.txt" % (ruc, period, book_code)
        attachment = self.env['ir.attachment'].create({
            'name': filename, 'type': 'binary',
            'datas': base64.b64encode(content.encode('iso-8859-1', errors='replace')),
            'res_model': self._name, 'res_id': self.id,
        })
        lines.write({'state': 'exported'})
        return {
            'type': 'ir.actions.act_url', 'url': '/web/content/%d?download=true' % attachment.id,
            'target': 'self',
        }

    @staticmethod
    def _build_purchase_row(line):
        fields_ = [
            _ple_period(line.period), line.cuo, line.cuo, _txt(line.emission_date), '', line.doc_type_code,
            line.series, line.number, '', line.partner_vat_type_code, line.partner_vat,
            line.partner_name, _amount(line.base_taxed), '0.00', '0.00', _amount(line.base_exempt),
            _amount(line.isc_amount), _amount(line.igv_amount), '0.00', '0.00',
            _amount(line.other_taxes_amount), _amount(line.total_amount), line.currency_code or 'PEN',
            '%.3f' % (line.exchange_rate or 1.0), '', '', '', '', '',
            line.detraction_constancia or '', '', '',
        ]
        return '|'.join(_txt(f) for f in fields_) + '|@'

    @staticmethod
    def _build_sale_row(line):
        fields_ = [
            _ple_period(line.period), line.cuo, line.cuo, _txt(line.emission_date), line.doc_type_code, line.series,
            line.number, line.partner_vat_type_code, line.partner_vat, line.partner_name,
            _amount(line.base_taxed), _amount(line.base_exempt), _amount(line.isc_amount),
            _amount(line.igv_amount), _amount(line.other_taxes_amount), _amount(line.total_amount),
            line.currency_code or 'PEN', '%.3f' % (line.exchange_rate or 1.0), '', '',
        ]
        return '|'.join(_txt(f) for f in fields_) + '|@'
