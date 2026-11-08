# -*- coding: utf-8 -*-
"""Move invoice configuration to Dexterity without deleting legacy data."""
from Acquisition import aq_base
from Products.Archetypes.Storage.annotation import AnnotationStorage
from Products.CMFPlone.utils import safe_unicode
from bika.lims import api
from plone.app.textfield import RichTextValue
from senaite.batch.invoices import PRODUCT_NAME
from senaite.core.upgrade import upgradestep


SETTINGS = {
    "Financials": "financials",
    "InvoiceForPublishedSamplesOnly": "invoice_for_published_samples_only",
    "SendInvoiceCopiesTo": "send_invoice_copies_to",
    "InvoiceEmailBody": "invoice_email_body",
    "InvoiceFooter": "invoice_footer",
}
MISSING = object()


def legacy_value(source, name):
    if source is None:
        return MISSING
    source = aq_base(source)
    try:
        value = AnnotationStorage().get(name, source)
    except AttributeError:
        value = source.__dict__.get(name, MISSING)
    if value is MISSING:
        return value
    # Text fields can contain Archetypes BaseUnit instances.
    if hasattr(value, "getRaw"):
        value = value.getRaw()
    if isinstance(value, basestring):
        return safe_unicode(value)
    if isinstance(value, (list, tuple)):
        return [safe_unicode(item) for item in value]
    return value


def copy_fields(source, target, mapping):
    """Only fill fields that have never been saved on the DX target."""
    for old_name, new_name in mapping.items():
        if new_name in aq_base(target).__dict__:
            continue
        value = legacy_value(source, old_name)
        if value is not MISSING:
            if new_name in ("invoice_email_body", "invoice_footer"):
                value = RichTextValue(value or u"")
            setattr(target, new_name, value)


def migrate_configuration(portal):
    setup = portal.get("setup")
    old_setup = portal.get("bika_setup")
    copy_fields(old_setup, setup, SETTINGS)
    laboratory = setup.get("laboratory")
    if laboratory is not None:
        mapping = {"BillingEmailAddress": "billing_email_address"}
        # Consolidated laboratories may already carry the legacy value.
        copy_fields(laboratory, laboratory, mapping)
        if old_setup is not None:
            copy_fields(old_setup.get("laboratory"), laboratory, mapping)


def enable_behaviors(portal):
    for type_name, behavior in (
        ("Setup", "senaite.batch.invoices.settings"),
        ("Laboratory", "senaite.batch.invoices.laboratory_billing"),
    ):
        fti = portal.portal_types[type_name]
        if behavior not in fti.behaviors:
            fti.behaviors = tuple(fti.behaviors) + (behavior,)


@upgradestep(PRODUCT_NAME, "1.0.2")
def upgrade(tool):
    portal = api.get_portal()
    enable_behaviors(portal)
    migrate_configuration(portal)
