import io
import xlsxwriter


def build_bom_inv_workbook(wizard):
    """Build BoM Component Inventory & Ready to Make Report (.xlsx) with collapsible BoMs/Components."""
    env = wizard.env
    _t = env._
    line_model = env['bom.inv.report.line']
    line_model._generate_for_wizard(wizard)

    lines = line_model.search([
        ('user_id', '=', env.uid),
        ('company_id', 'in', env.companies.ids),
    ])
    hierarchy = lines._build_hierarchy()

    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    sheet = workbook.add_worksheet('BoM Inventory Report')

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
    cat_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#DDEBF7',
        'font_color': '#1E3A5F',
        'border': 1,
        'border_color': '#B4C6E7',
        'align': 'left',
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
    prod_blank_fmt = workbook.add_format({
        'bg_color': '#FFFFFF',
        'border': 1,
        'border_color': '#CBD5E1',
    })
    prod_ready_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#E2EFDA',
        'font_color': '#14532D',
        'border': 1,
        'border_color': '#CBD5E1',
        'num_format': '#,##0',
        'align': 'right',
        'valign': 'vcenter',
    })
    bom_name_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#F1F5F9',
        'font_color': '#0F172A',
        'border': 1,
        'border_color': '#CBD5E1',
        'indent': 1,
        'align': 'left',
        'valign': 'vcenter',
    })
    bom_blank_fmt = workbook.add_format({
        'bg_color': '#F1F5F9',
        'border': 1,
        'border_color': '#CBD5E1',
    })
    bom_ready_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#D1FAE5',
        'font_color': '#065F46',
        'border': 1,
        'border_color': '#CBD5E1',
        'num_format': '#,##0',
        'align': 'right',
        'valign': 'vcenter',
    })
    comp_blank_fmt = workbook.add_format({
        'bg_color': '#FAFAFA',
        'border': 1,
        'border_color': '#E2E8F0',
    })
    comp_name_fmt = workbook.add_format({
        'bg_color': '#FAFAFA',
        'font_color': '#334155',
        'border': 1,
        'border_color': '#E2E8F0',
        'indent': 2,
        'align': 'left',
        'valign': 'vcenter',
    })
    comp_uom_fmt = workbook.add_format({
        'bg_color': '#FAFAFA',
        'font_color': '#475569',
        'border': 1,
        'border_color': '#E2E8F0',
        'align': 'center',
        'valign': 'vcenter',
    })
    comp_num_fmt = workbook.add_format({
        'bg_color': '#FAFAFA',
        'font_color': '#1E293B',
        'border': 1,
        'border_color': '#E2E8F0',
        'num_format': '#,##0.00',
        'align': 'right',
        'valign': 'vcenter',
    })
    comp_closing_fmt = workbook.add_format({
        'bold': True,
        'bg_color': '#EFF6FF',
        'font_color': '#1E3A8A',
        'border': 1,
        'border_color': '#E2E8F0',
        'num_format': '#,##0.00',
        'align': 'right',
        'valign': 'vcenter',
    })

    sheet.set_column('A:A', 7)
    sheet.set_column('B:B', 40)
    sheet.set_column('C:C', 9)
    sheet.set_column('D:D', 12)
    sheet.set_column('E:I', 16)
    sheet.set_column('J:J', 15)

    sheet.set_row(0, 26)
    sheet.merge_range('A1:J1', _t('BoM Component Inventory & Ready to Make Report'), title_fmt)

    wh_label = (
        ', '.join(wizard.warehouse_ids.mapped('name'))
        if wizard.warehouse_ids
        else _t('All Warehouses (Consolidated)')
    )
    if wizard.bom_ids:
        scope_lbl = _t('BoMs')
        scope_val = ', '.join(wizard.bom_ids.mapped('display_name'))
    elif wizard.product_ids:
        scope_lbl = _t('Products')
        scope_val = ', '.join(wizard.product_ids.mapped('display_name'))
    elif wizard.categ_ids:
        scope_lbl = _t('Categories')
        scope_val = ', '.join(wizard.categ_ids.mapped('complete_name'))
    else:
        scope_lbl = _t('Scope')
        scope_val = _t('All Products with Active BoMs')
    company_label = ', '.join((wizard.company_ids & env.companies).mapped('name') or env.companies.mapped('name'))

    meta_rows = [
        (
            _t('Date Range'),
            f"{wizard.date_from.strftime('%d-%m-%Y')} to {wizard.date_to.strftime('%d-%m-%Y')}",
            _t('Company'),
            company_label,
        ),
        (_t('Warehouses'), wh_label, scope_lbl, scope_val),
    ]
    row = 2
    for l1, v1, l2, v2 in meta_rows:
        sheet.write(row, 0, l1, criteria_lbl_fmt)
        sheet.merge_range(row, 1, row, 3, v1, criteria_val_fmt)
        sheet.write(row, 4, l2, criteria_lbl_fmt)
        sheet.merge_range(row, 5, row, 9, v2, criteria_val_fmt)
        row += 1

    row += 1
    headers = [
        _t('SL No'),
        _t('Model Name / BoM / Component'),
        _t('UoM'),
        _t('Req / Unit'),
        _t('Opening Qty'),
        _t('Received Qty'),
        _t('Production Qty'),
        _t('Damage Qty + Repair Use'),
        _t('Closing Qty'),
        _t('Ready to Make'),
    ]
    sheet.set_row(row, 26)
    for col, h in enumerate(headers):
        sheet.write(row, col, h, header_fmt)
    sheet.freeze_panes(row + 1, 2)
    row += 1

    for wh in hierarchy:
        wh_title = (
            f"Warehouse: {wh['warehouse_name']} ({wh['company_name']})"
            if wh.get('warehouse_id')
            else f"{wh['warehouse_name']} ({wh['company_name']})"
        )
        sheet.set_row(row, 22)
        sheet.merge_range(row, 0, row, 9, wh_title, wh_fmt)
        row += 1

        for cat in wh['categories']:
            sheet.set_row(row, 20)
            sheet.merge_range(row, 0, row, 9, f"Category: {cat['categ_name']}", cat_fmt)
            row += 1

            for prod in cat['products']:
                sheet.set_row(row, 20)
                sheet.write_number(row, 0, prod['sl_no'], prod_sl_fmt)
                sheet.write(row, 1, prod['fg_product_name'], prod_name_fmt)
                sheet.write(row, 2, prod['fg_uom_name'], prod_blank_fmt)
                for col in range(3, 9):
                    sheet.write(row, col, '', prod_blank_fmt)
                sheet.write_number(row, 9, prod['ready_to_make'], prod_ready_fmt)
                row += 1

                for bom in prod['boms']:
                    sheet.set_row(row, 19, None, {'level': 1, 'hidden': True})
                    sheet.write(row, 0, '', bom_blank_fmt)
                    sheet.write(row, 1, f"BoM: {bom['bom_name']}", bom_name_fmt)
                    for col in range(2, 9):
                        sheet.write(row, col, '', bom_blank_fmt)
                    sheet.write_number(row, 9, bom['ready_to_make'], bom_ready_fmt)
                    row += 1

                    for comp in bom['components']:
                        sheet.set_row(row, 18, None, {'level': 2, 'hidden': True})
                        sheet.write(row, 0, '', comp_blank_fmt)
                        sheet.write(row, 1, comp['component_name'], comp_name_fmt)
                        sheet.write(row, 2, comp['uom_name'], comp_uom_fmt)
                        sheet.write_number(row, 3, comp['bom_qty_per_unit'], comp_num_fmt)
                        sheet.write_number(row, 4, comp['opening_qty'], comp_num_fmt)
                        sheet.write_number(row, 5, comp['received_qty'], comp_num_fmt)
                        sheet.write_number(row, 6, comp['production_qty'], comp_num_fmt)
                        sheet.write_number(row, 7, comp['damage_repair_qty'], comp_num_fmt)
                        sheet.write_number(row, 8, comp['closing_qty'], comp_closing_fmt)
                        sheet.write(row, 9, '', comp_blank_fmt)
                        row += 1

    workbook.close()
    output.seek(0)
    return output.getvalue()
