from odoo import http
from odoo.http import content_disposition, request

from ..report.mo_report_xlsx import build_production_workbook


class MoReportController(http.Controller):
    @http.route(
        '/custom_mo_report_consultive/download/<int:wid>',
        type='http',
        auth='user',
    )
    def download_production_report(self, wid, **kwargs):
        wizard = request.env['mo.report.wizard'].browse(wid).exists()
        if not wizard or wizard.create_uid.id != request.env.uid:
            return request.not_found()
        if wizard.company_ids and not (wizard.company_ids & request.env.companies):
            return request.not_found()

        xlsx_bytes = build_production_workbook(wizard)
        filename = (
            f"Production_Report_{wizard.date_from.strftime('%d-%m-%Y')}"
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
