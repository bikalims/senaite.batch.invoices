# -*- coding: utf-8 -*-
"""Invoice fields on the Dexterity setup and laboratory."""
from copy import copy
from bika.lims import api
from plone.autoform import directives
from plone.autoform.interfaces import IFormFieldProvider
from plone.app.textfield import RichTextValue
from plone.app.textfield.widget import RichTextFieldWidget
from plone.supermodel import model
from senaite.core.schema import EmailField
from senaite.core.schema import RichTextField
from zope import schema
from zope.interface import implementer, provider
from zope.schema.vocabulary import SimpleVocabulary, SimpleTerm
from senaite.batch.invoices import _


@provider(IFormFieldProvider)
class IInvoiceSettings(model.Schema):
    model.fieldset("batch_invoicing", label=_(u"Batch Invoicing"), fields=[
        "financials", "invoice_for_published_samples_only",
        "send_invoice_copies_to", "invoice_email_body", "invoice_footer"])
    directives.write_permission(
        financials="cmf.ManagePortal",
        invoice_for_published_samples_only="cmf.ManagePortal",
        send_invoice_copies_to="cmf.ManagePortal",
        invoice_email_body="cmf.ManagePortal",
        invoice_footer="cmf.ManagePortal")
    financials = schema.Bool(title=_(u"Batch Invoicing"), default=False,
                             required=False)
    invoice_for_published_samples_only = schema.Bool(
        title=_(u"Invoice for published samples only"),
        description=_(u"If disabled, samples can be invoiced after registration"),
        default=False, required=False)
    send_invoice_copies_to = schema.List(
        title=_(u"Send Invoice copies to"), default=[], required=False,
        value_type=schema.Choice(vocabulary=SimpleVocabulary([
            SimpleTerm(u"ClientInvoiceEAddr", "ClientInvoiceEAddr",
                       _(u"Client invoice email address")),
            SimpleTerm(u"LabAccEAddr", "LabAccEAddr",
                       _(u"Lab accounts email address"))])))
    directives.widget("invoice_email_body", RichTextFieldWidget)
    invoice_email_body = RichTextField(
        title=_(u"Email body for Batch Invoicing notifications"),
        description=_(u"Supports $client_name, $recipients, $lab_name, "
                      u"$lab_address and $batches."),
        default=RichTextValue(u"Dear Sir/Madam<br/>Please find attached an invoice for "
                u"the analysis of your sample batches $batches.<br/>"
                u"Invoices are payable on presentation.<br/>"
                u"Best regards, $lab_name"), required=False)
    directives.widget("invoice_footer", RichTextFieldWidget)
    invoice_footer = RichTextField(
        title=_(u"Invoice footer for Batch Invoices"),
        default=RichTextValue(u"Invoices are payable on presentation."), required=False)


@provider(IFormFieldProvider)
class ILaboratoryBilling(model.Schema):
    billing_email_address = EmailField(
        title=_(u"Billing Email Address"),
        description=_(u"Laboratory billing email address"), required=False)
    directives.write_permission(billing_email_address="cmf.ManagePortal")


def stored_field(interface, name):
    def get(self):
        if name in self.context.__dict__:
            return self.context.__dict__[name]
        return copy(interface[name].default)

    def set(self, value):
        setattr(self.context, name, value)
    return property(get, set)


@implementer(IInvoiceSettings)
class InvoiceSettings(object):
    def __init__(self, context):
        self.context = context

    financials = stored_field(IInvoiceSettings, "financials")
    invoice_for_published_samples_only = stored_field(
        IInvoiceSettings, "invoice_for_published_samples_only")
    send_invoice_copies_to = stored_field(
        IInvoiceSettings, "send_invoice_copies_to")
    invoice_email_body = stored_field(IInvoiceSettings, "invoice_email_body")
    invoice_footer = stored_field(IInvoiceSettings, "invoice_footer")


@implementer(ILaboratoryBilling)
class LaboratoryBilling(object):
    def __init__(self, context):
        self.context = context

    billing_email_address = stored_field(
        ILaboratoryBilling, "billing_email_address")


def get_invoice_settings():
    return IInvoiceSettings(api.get_senaite_setup())


def invoice_text(value):
    """Return HTML for rendering a DX rich text field."""
    return getattr(value, "raw", value) or u""
