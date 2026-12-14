# Custom Aged Receivable Module for Odoo 18

## ⚠️ Important - Odoo 18 Compatibility

This module has been updated to work with Odoo 18. The aged receivable report customization requires the **Enterprise** edition with the `account_reports` module.

## Features

This module extends the Aged Receivable report with the following custom fields:
- **Doc Code**: Company short name/code (e.g., AC, BZ, UC) - configurable in company settings
- **Partners**: Customer name display
- **Payment Terms**: Shows the payment terms defined for each invoice
- **Sales Invoice Number**: Displays the custom field `x_studio_sales_invoice_no`
- **Sales Agent/Customer Tags**: Shows all tags associated with the customer

## Installation

1. Copy this module folder to your Odoo addons directory
2. Update the apps list in Odoo (Apps > Update Apps List)
3. Search for "Custom Aged Receivable Report"
4. Click Install

## Configuration

### Setting Up Company Short Names

After installation, you should configure the short name for each company:

1. Go to **Settings > Companies > Manage Companies**
2. Open each company record
3. Set the **Short Name** field (e.g., "AC" for Alcoline Corporation, "BZ" for Bottlezone)
4. Save the changes

The Doc Code column in the Aged Receivable report will now use these configured short names.

### Fallback Logic

If the company short name is not configured, the module falls back to pattern matching:
- Companies with "Alcoline" in the name → AC
- Companies with "Bottlezone" in the name → BZ
- Companies with "Unitetris" in the name → UC
- Journals with "Burgos" → SG
- Journals with "Mabini" → U1
- Journals with "Delivery" or "DR" → DR

## Module Structure

```
custom_aged_receivable/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── res_partner.py
│   └── res_company.py          # NEW: Company shortname field
├── report/
│   ├── __init__.py
│   └── account_aged_partner.py # Updated to use company shortname
└── views/
    └── aged_receivable_views.xml # Includes company form view
```

## Requirements

- Odoo 18.0
- account module
- account_reports module (Enterprise)
- sale module
- base module

## Technical Details

The module inherits from:
- `account.aged.partner.balance.report.handler`: Adds custom column data processing
- `res.company`: Adds shortname field for company identification
- `res.partner`: Ensures customer tags are available

### Custom Columns Added

1. **doc_code** (sequence 3): Company short name
2. **customer_name** (sequence 4): Partner display name
3. **sales_invoice_no** (sequence 5): Custom sales invoice number
4. **customer_tags** (sequence 6): Customer tags (Sales Agent)
5. **payment_terms** (sequence 7): Invoice payment terms

## Version History

- **v1.1**: Added company shortname field and Doc Code column
- **v1.0**: Initial release with payment terms, sales invoice number, and customer tags

## Support

For issues or questions, please contact your Odoo administrator.

## Author

Ariel V. Recto
