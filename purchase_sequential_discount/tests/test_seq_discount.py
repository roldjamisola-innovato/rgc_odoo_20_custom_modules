from odoo.tests.common import TransactionCase


class TestPurchaseSequentialDiscount(TransactionCase):
    def setUp(self):
        super().setUp()
        # Use the unit UoM available in the demo/demo-less env
        self.uom_unit = self.env.ref('uom.product_uom_unit')
        # Create a supplier partner
        self.partner = self.env['res.partner'].create({
            'name': 'Test Vendor Seq Discount',
            'supplier_rank': 1,
        })
        # Create a simple product template + variant
        tmpl = self.env['product.template'].create({
            'name': 'Test MARTINI DRY 1L X 6',
            'type': 'product',
            'uom_id': self.uom_unit.id,
            'uom_po_id': self.uom_unit.id,
            'list_price': 0.0,
            'standard_price': 0.0,
        })
        self.product = tmpl.product_variant_id

    def test_seq_discount_applies(self):
        # Create a PO with seq discount '8' -> expect 8% discount applied
        po = self.env['purchase.order'].create({'partner_id': self.partner.id})
        line_vals = {
            'product_id': self.product.id,
            'name': self.product.display_name,
            'product_qty': 1.0,
            'product_uom': self.uom_unit.id,
            'price_unit': 728.4605,
            'seq_discount_input': '8',
            'order_id': po.id,
        }
        line = self.env['purchase.order.line'].create(line_vals)
        # Force recompute
        line._compute_amount()
        po._amount_all()

        # discount field should be set to 8.0 and subtotal approximately equals price_unit * 0.92
        self.assertAlmostEqual(float(line.discount), 8.0, places=2)
        expected = 728.4605 * (1.0 - 0.08)
        self.assertAlmostEqual(float(line.price_subtotal), expected, places=2)

    def test_no_seq_discount(self):
        # Create a PO with no seq discount and explicit discount 0.0 -> expect subtotal == unit price
        po = self.env['purchase.order'].create({'partner_id': self.partner.id})
        line_vals = {
            'product_id': self.product.id,
            'name': self.product.display_name,
            'product_qty': 1.0,
            'product_uom': self.uom_unit.id,
            'price_unit': 728.4605,
            'discount': 0.0,
            'order_id': po.id,
        }
        line = self.env['purchase.order.line'].create(line_vals)
        line._compute_amount()
        po._amount_all()

        self.assertAlmostEqual(float(line.discount), 0.0, places=2)
        self.assertAlmostEqual(float(line.price_subtotal), 728.4605, places=2)
