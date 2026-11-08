# -*- coding: utf-8 -*-
import unittest

from OFS.SimpleItem import SimpleItem
from Products.Archetypes.Storage.annotation import AnnotationStorage
from senaite.batch.invoices.behaviors import InvoiceSettings
from senaite.batch.invoices.behaviors import LaboratoryBilling
from senaite.batch.invoices.behaviors import invoice_text
from senaite.batch.invoices.upgrade.v01_00_002 import copy_fields
from senaite.batch.invoices.upgrade.v01_00_002 import SETTINGS


class InvoiceSettingsTests(unittest.TestCase):

    def test_defaults_and_storage(self):
        setup = SimpleItem()
        settings = InvoiceSettings(setup)
        self.assertFalse(settings.financials)
        self.assertEqual(settings.send_invoice_copies_to, [])
        settings.financials = True
        settings.invoice_footer = u"Pay within 30 days"
        self.assertTrue(InvoiceSettings(setup).financials)
        self.assertEqual(InvoiceSettings(setup).invoice_footer,
                         u"Pay within 30 days")

    def test_annotation_values_migrate_without_registration(self):
        source, target = SimpleItem(), SimpleItem()
        storage = AnnotationStorage()
        storage.set("Financials", source, False)
        storage.set("SendInvoiceCopiesTo", source, [])
        storage.set("InvoiceEmailBody", source,
                    u"Factur\u00e9 <br/>$recipients".encode("utf-8"))
        storage.set("InvoiceFooter", source, "Pay now")
        copy_fields(source, target, SETTINGS)
        settings = InvoiceSettings(target)
        self.assertIs(target.financials, False)
        self.assertEqual(target.send_invoice_copies_to, [])
        self.assertEqual(invoice_text(settings.invoice_email_body),
                         u"Factur\u00e9 <br/>$recipients")
        self.assertEqual(invoice_text(settings.invoice_footer), u"Pay now")
        # Repeating the upgrade must preserve edits in DX.
        settings.invoice_footer = u"Edited in DX"
        copy_fields(source, target, SETTINGS)
        self.assertEqual(settings.invoice_footer, u"Edited in DX")
        self.assertEqual(storage.get("InvoiceFooter", source), "Pay now")

    def test_lab_billing_migrates_from_annotations(self):
        lab = SimpleItem()
        AnnotationStorage().set("BillingEmailAddress", lab, "lab@example.com")
        copy_fields(lab, lab, {"BillingEmailAddress": "billing_email_address"})
        self.assertEqual(LaboratoryBilling(lab).billing_email_address,
                         u"lab@example.com")

    def test_unset_legacy_values_keep_dx_defaults(self):
        target = SimpleItem()
        copy_fields(SimpleItem(), target, SETTINGS)
        self.assertNotIn("invoice_footer", target.__dict__)
        self.assertEqual(invoice_text(InvoiceSettings(target).invoice_footer),
                         u"Invoices are payable on presentation.")
