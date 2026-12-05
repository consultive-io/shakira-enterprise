from odoo import http
from odoo.http import content_disposition, request

from ..report.bom_inv_report_xlsx import build_bom_inv_workbook


class BomInvReportController(http.Controller):
    @http.route(
        '/bom_inv_report_consultive/download/<int:wid>',
        type='http',
        auth='user',
    )
    def download_bom_inv_report(self, wid, **kwargs):
        wizard = request.env['bom.inv.report.wizard'].browse(wid).exists()
        if not wizard or wizard.create_uid.id != request.env.uid:
            return request.not_found()
        if wizard.company_ids and not (wizard.company_ids & request.env.companies):
            return request.not_found()

        xlsx_bytes = build_bom_inv_workbook(wizard)
        filename = (
            f"BoM_Inventory_Report_{wizard.date_from.strftime('%d-%m-%Y')}"
            f"_{wizard.date_to.strftime('%d-%m-%Y')}.xlsx"
        )
        return request.make_response(
            xlsx_bytes,
            headers=[
                (
                    'Content-Type',
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                ),
                ('Content-Disposition', content_disposition(filename)),
            ],
        )
