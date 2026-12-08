# Copyright 2023 Camptocamp SA
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl)

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import AccountTaxChangeCommon


@tagged("post_install", "-at_install")
class TestAccountTaxChange(AccountTaxChangeCommon):
    def test_apply_tax_change(self):
        """Apply a tax change A to B on an invoice using tax A."""
        invoice = self.invoice_tax_a
        old_taxes = invoice.invoice_line_ids.tax_ids
        old_amount_tax = invoice.amount_tax
        self.apply_tax_change(self.tax_change_a2b, invoice)
        new_taxes = invoice.invoice_line_ids.tax_ids
        new_amount_tax = invoice.amount_tax
        self.assertNotEqual(old_taxes, new_taxes)
        self.assertEqual(new_taxes, self.tax_sale_b)
        self.assertNotEqual(old_amount_tax, new_amount_tax)

    def test_apply_tax_change_no_change(self):
        """Apply a tax change A to B on an invoice using already tax B."""
        invoice = self.invoice_tax_b
        old_taxes = invoice.invoice_line_ids.tax_ids
        old_amount_tax = invoice.amount_tax
        self.apply_tax_change(self.tax_change_a2b, invoice)
        new_taxes = invoice.invoice_line_ids.tax_ids
        new_amount_tax = invoice.amount_tax
        self.assertEqual(old_taxes, new_taxes, self.tax_sale_b)
        self.assertEqual(old_amount_tax, new_amount_tax)

    def test_apply_tax_change_invalid_invoice(self):
        """Run the tax change wizard on a non-elligible invoice."""
        invoice = self.invoice_tax_a
        invoice.state = "cancel"
        # Adding the invoice on the wizard
        with self.assertRaises(UserError):
            self.apply_tax_change(self.tax_change_a2b, invoice)
        # Or calling the wizard directly on the selected invoice
        with self.assertRaises(UserError):
            wiz_model = self.env["account.move.apply.tax.change"]
            wiz_model.with_context(
                active_model=invoice._name, active_ids=invoice.ids
            ).default_get(list(invoice._fields))

    def test_apply_tax_change_unnumbered_cancelled_invoice(self):
        """Both wizard entry points identify a cancelled, never-posted invoice."""
        invoice = self.invoice_tax_a
        invoice.button_cancel()
        self.assertFalse(invoice.display_name)
        old_taxes = invoice.invoice_line_ids.tax_ids
        expected_label = f"Invoice (ID: {invoice.id})"
        with self.assertRaises(UserError) as error:
            self.apply_tax_change(self.tax_change_a2b, invoice)
        self.assertIn(expected_label, str(error.exception))
        with self.assertRaises(UserError) as error:
            self.env["account.move.apply.tax.change"].with_context(
                active_model="account.move", active_ids=invoice.ids
            ).default_get(["invoice_ids"])
        self.assertIn(expected_label, str(error.exception))
        self.assertEqual(invoice.invoice_line_ids.tax_ids, old_taxes)

    def test_apply_tax_change_mixed_cancelled_invoice_labels(self):
        """Keep numbered invoice labels alongside the unnumbered fallback."""
        unnamed = self.invoice_tax_a
        numbered = self.invoice_tax_b
        unnamed.button_cancel()
        numbered.name = "INV/TEST/0001"
        numbered.button_cancel()
        self.assertFalse(unnamed.display_name)
        self.assertTrue(numbered.display_name)
        with self.assertRaises(UserError) as error:
            self.env["account.move.apply.tax.change"]._check_invoices(
                (unnamed | numbered).ids
            )
        self.assertIn(f"Invoice (ID: {unnamed.id})", str(error.exception))
        self.assertIn(numbered.display_name, str(error.exception))
