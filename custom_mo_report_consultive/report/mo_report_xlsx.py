from datetime import datetime
import io
import xlsxwriter


def build_production_workbook(wizard):
    """Build the Manufacturing Production Report (.xlsx) with collapsible dates."""
    env = wizard.env
    _t = env._
    line_model = env['mo.report.line']
    line_model._generate_for_wizard(wizard)

    lines = line_model.search([
        ('user_id', '=', env.uid),
        ('company_id', 'in', env.companies.ids),
    ])
    hierarchy = lines._build_hierarchy()

    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    sheet = workbook.add_worksheet('Production Report')

    # Show outline symbols with summary row ABOVE the collapsed detail date rows
    sheet.outline_settings(True, False, True, False)
    sheet.hide_gridlines(2)

    title_fmt = workbook.add_format({
        'bold': True,
        'font_size': 14,
        'font_color': '#1F4E78',
        'align': 'left',
        'valign': 'vcenter',
    })
    criteria_lbl_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#F2F4F8',
        'border': 1,
        'border_color': '#D0D7DE',
        'align': 'left',
        'valign': 'vcenter',
    })
    criteria_val_fmt = workbook.add_format({
        'border': 1,
        'border_color': '#D0D7DE',
        'align': 'left',
        'valign': 'vcenter',
    })
    header_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#D9E1F2',
        'font_color': '#1F2937',
        'border': 1,
        'border_color': '#9CA3AF',
        'align': 'center',
        'valign': 'vcenter',
        'text_wrap': True,
    })
    wh_fmt = workbook.add_format({
        'bold': True,
        'font_size': 11,
        'bg_color': '#1F4E78',
        'font_color': '#FFFFFF',
        'border': 1,
        'align': 'left',
        'valign': 'vcenter',
    })
    wh_num_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#1F4E78',
        'font_color': '#FFFFFF',
        'border': 1,
        'num_format': '#,##0.00',
        'align': 'right',
        'valign': 'vcenter',
    })
    cat_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#DDEBF7',
        'font_color': '#1E3A5F',
        'border': 1,
        'border_color': '#B4C6E7',
        'align': 'left',
        'valign': 'vcenter',
    })
    cat_num_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#DDEBF7',
        'font_color': '#1E3A5F',
        'border': 1,
        'border_color': '#B4C6E7',
        'num_format': '#,##0.00',
        'align': 'right',
        'valign': 'vcenter',
    })
    prod_sl_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#FFFFFF',
        'border': 1,
        'border_color': '#CBD5E1',
        'align': 'center',
        'valign': 'vcenter',
    })
    prod_name_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#FFFFFF',
        'border': 1,
        'border_color': '#CBD5E1',
        'align': 'left',
        'valign': 'vcenter',
    })
    prod_uom_fmt = workbook.add_format({
        'bg_color': '#FFFFFF',
        'border': 1,
        'border_color': '#CBD5E1',
        'align': 'center',
        'valign': 'vcenter',
    })
    prod_num_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#FFFFFF',
        'border': 1,
        'border_color': '#CBD5E1',
        'num_format': '#,##0.00',
        'align': 'right',
        'valign': 'vcenter',
    })
    prod_closing_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#E2EFDA',
        'border': 1,
        'border_color': '#CBD5E1',
        'num_format': '#,##0.00',
        'align': 'right',
        'valign': 'vcenter',
    })
    day_blank_fmt = workbook.add_format({
        'bg_color': '#F8FAFC',
        'border': 1,
        'border_color': '#E2E8F0',
    })
    day_date_fmt = workbook.add_format({
        'bg_color': '#F8FAFC',
        'font_color': '#475569',
        'border': 1,
        'border_color': '#E2E8F0',
        'indent': 2,
        'align': 'left',
        'valign': 'vcenter',
    })
    day_num_fmt = workbook.add_format({
        'bg_color': '#F8FAFC',
        'font_color': '#334155',
        'border': 1,
        'border_color': '#E2E8F0',
        'num_format': '#,##0.00',
        'align': 'right',
        'valign': 'vcenter',
    })
    grand_lbl_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#EDEDED',
        'border': 1,
        'align': 'left',
        'valign': 'vcenter',
    })
    grand_num_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#EDEDED',
        'border': 1,
        'num_format': '#,##0.00',
        'align': 'right',
        'valign': 'vcenter',
    })

    sheet.set_column('A:A', 8)
    sheet.set_column('B:B', 38)
    sheet.set_column('C:C', 10)
    sheet.set_column('D:G', 18)

    sheet.set_row(0, 26)
    sheet.merge_range('A1:G1', _t('Manufacturing Production & Delivery Report'), title_fmt)

    wh_label = (
        ', '.join(wizard.warehouse_ids.mapped('name'))
        if wizard.warehouse_ids
        else _t('All Warehouses (Consolidated)')
    )
    prod_or_cat_lbl = _t('Products') if wizard.product_ids else _t('Categories')
    prod_or_cat_val = (
        ', '.join(wizard.product_ids.mapped('display_name'))
        if wizard.product_ids
        else ', '.join(wizard.categ_ids.mapped('complete_name'))
    )
    company_label = ', '.join((wizard.company_ids & env.companies).mapped('name') or env.companies.mapped('name'))

    meta_rows = [
        (
            _t('Date Range'),
            f"{wizard.date_from.strftime('%d-%m-%Y')} to {wizard.date_to.strftime('%d-%m-%Y')}",
            _t('Company'),
            company_label,
        ),
        (_t('Warehouses'), wh_label, prod_or_cat_lbl, prod_or_cat_val),
    ]
    row = 2
    for l1, v1, l2, v2 in meta_rows:
        sheet.write(row, 0, l1, criteria_lbl_fmt)
        sheet.merge_range(row, 1, row, 2, v1, criteria_val_fmt)
        sheet.write(row, 3, l2, criteria_lbl_fmt)
        sheet.merge_range(row, 4, row, 6, v2, criteria_val_fmt)
        row += 1

    row += 1
    headers = [
        _t('SL No'),
        _t('Model Name / Date'),
        _t('UoM'),
        _t('Opening Balance'),
        _t('Total Production'),
        _t('Total Delivery'),
        _t('Closing Stock'),
    ]
    sheet.set_row(row, 24)
    for col, h in enumerate(headers):
        sheet.write(row, col, h, header_fmt)
    sheet.freeze_panes(row + 1, 2)
    row += 1

    grand = {
        'opening_balance': 0.0,
        'net_production': 0.0,
        'net_delivery': 0.0,
        'closing_balance': 0.0,
    }

    for wh in hierarchy:
        wh_title = (
            f"Warehouse: {wh['warehouse_name']} ({wh['company_name']})"
            if wh.get('warehouse_id')
            else f"{wh['warehouse_name']} ({wh['company_name']})"
        )
        sheet.set_row(row, 22)
        sheet.merge_range(row, 0, row, 2, wh_title, wh_fmt)
        sheet.write_number(row, 3, wh['totals']['opening_balance'], wh_num_fmt)
        sheet.write_number(row, 4, wh['totals']['net_production'], wh_num_fmt)
        sheet.write_number(row, 5, wh['totals']['net_delivery'], wh_num_fmt)
        sheet.write_number(row, 6, wh['totals']['closing_balance'], wh_num_fmt)
        row += 1

        for k in grand:
            grand[k] += wh['totals'][k]

        for cat in wh['categories']:
            sheet.set_row(row, 20)
            sheet.merge_range(row, 0, row, 2, f"Category: {cat['categ_name']}", cat_fmt)
            sheet.write_number(row, 3, cat['totals']['opening_balance'], cat_num_fmt)
            sheet.write_number(row, 4, cat['totals']['net_production'], cat_num_fmt)
            sheet.write_number(row, 5, cat['totals']['net_delivery'], cat_num_fmt)
            sheet.write_number(row, 6, cat['totals']['closing_balance'], cat_num_fmt)
            row += 1

            for prod in cat['products']:
                tot = prod['total']
                sheet.set_row(row, 19)
                sheet.write_number(row, 0, prod['sl_no'], prod_sl_fmt)
                sheet.write(row, 1, prod['product_name'], prod_name_fmt)
                sheet.write(row, 2, prod['uom_name'], prod_uom_fmt)
                sheet.write_number(row, 3, tot['opening_balance'], prod_num_fmt)
                sheet.write_number(row, 4, tot['net_production'], prod_num_fmt)
                sheet.write_number(row, 5, tot['net_delivery'], prod_num_fmt)
                sheet.write_number(row, 6, tot['closing_balance'], prod_closing_fmt)
                row += 1

                for day in prod['days']:
                    day_str = (
                        datetime.strptime(day['report_date'], '%Y-%m-%d').strftime('%d-%m-%Y')
                        if day['report_date']
                        else ''
                    )
                    sheet.set_row(row, 17, None, {'level': 1, 'hidden': True})
                    sheet.write(row, 0, '', day_blank_fmt)
                    sheet.write(row, 1, day_str, day_date_fmt)
                    sheet.write(row, 2, prod['uom_name'], day_blank_fmt)
                    sheet.write_number(row, 3, day['opening_balance'], day_num_fmt)
                    sheet.write_number(row, 4, day['net_production'], day_num_fmt)
                    sheet.write_number(row, 5, day['net_delivery'], day_num_fmt)
                    sheet.write_number(row, 6, day['closing_balance'], day_num_fmt)
                    row += 1

    if hierarchy:
        sheet.set_row(row, 22)
        sheet.merge_range(row, 0, row, 2, _t('Grand Total'), grand_lbl_fmt)
        sheet.write_number(row, 3, grand['opening_balance'], grand_num_fmt)
        sheet.write_number(row, 4, grand['net_production'], grand_num_fmt)
        sheet.write_number(row, 5, grand['net_delivery'], grand_num_fmt)
        sheet.write_number(row, 6, grand['closing_balance'], grand_num_fmt)

    workbook.close()
    output.seek(0)
    return output.getvalue()
