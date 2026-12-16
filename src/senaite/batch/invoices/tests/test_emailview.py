# -*- coding: utf-8 -*-
import unittest

from plone.namedfile.file import NamedBlobFile
from plone.namedfile.interfaces import IStorage
from plone.namedfile.storages import BytesStorable
from zope.component import getGlobalSiteManager
from zope.interface import alsoProvides
from senaite.batch.invoices.behaviors import ILaboratoryBilling
from senaite.batch.invoices.interfaces import IBatchInvoice
from senaite.batch.invoices.browser.batch.emailview import EmailView


class Stub(object):
    pass


class InvoiceEmailViewTests(unittest.TestCase):

    def make_view(self, laboratory=None):
        class TestView(EmailView):
            @property
            def laboratory(self):
                return laboratory

            @property
            def email_recipients_and_responsibles(self):
                return [u"Jos\u00e9 <jose@example.com>"]

            @property
            def batches(self):
                return []

        context = Stub()
        context.translate = lambda text: text
        instance = object.__new__(TestView)
        instance.context = context
        return instance

    def test_missing_laboratory_billing_address(self):
        self.assertEqual(self.make_view().get_laboratory_billing_email(), "")
        self.assertEqual(self.make_view(Stub()).get_laboratory_billing_email(), "")

    def test_migrated_billing_address(self):
        lab = Stub()
        alsoProvides(lab, ILaboratoryBilling)
        lab.billing_email_address = "accounts@example.com"
        self.assertEqual(self.make_view(lab).get_laboratory_billing_email(),
                         "accounts@example.com")

    def test_invoice_pdf_size(self):
        registry = getGlobalSiteManager()
        storage = BytesStorable()
        registry.registerUtility(storage, IStorage, name="__builtin__.str")
        self.addCleanup(registry.unregisterUtility, storage, IStorage,
                        name="__builtin__.str")
        report = Stub()
        alsoProvides(report, IBatchInvoice)
        report.invoice_pdf = NamedBlobFile(data=b"x" * 2048,
                                          filename=u"invoice.pdf")
        view = self.make_view()
        self.assertIs(view.get_pdf(report), report.invoice_pdf)
        self.assertEqual(view.get_total_size([report]), 2.0)
        self.assertEqual(view.get_filesize(None), 0.0)

    def test_unicode_template(self):
        rendered = self.make_view().render_email_template(
            u"Factur\u00e9: $recipients".encode("utf-8"))
        self.assertEqual(rendered,
                         u"Factur\u00e9: Jos\u00e9 <jose@example.com>")
