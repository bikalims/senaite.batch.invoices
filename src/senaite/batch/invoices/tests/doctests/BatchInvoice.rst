Batch Invoice
-------------

Running this test from the buildout directory:

    bin/test test_textual_doctests -t BatchInvoice

Test Setup
..........

Needed Imports:

    >>> from AccessControl.PermissionRole import rolesForPermissionOn
    >>> from bika.lims.utils.analysisrequest import create_analysisrequest
    >>> from bika.lims.utils.analysisrequest import create_partition
    >>> from bika.lims.workflow import doActionFor as do_action_for
    >>> from bika.lims.workflow import isTransitionAllowed
    >>> from bika.lims.workflow import getAllowedTransitions
    >>> from DateTime import DateTime
    >>> from plone.app.testing import setRoles
    >>> from plone.app.testing import TEST_USER_ID
    >>> from plone.app.testing import TEST_USER_PASSWORD
    >>> from bika.lims import api
    >>> from senaite.core.catalog import SAMPLE_CATALOG
    >>> from senaite.core.catalog import SETUP_CATALOG
    >>> from plone import api as plone_api

Functional Helpers:

    >>> def timestamp(format="%Y-%m-%d"):
    ...     return DateTime().strftime(format)

    >>> def start_server():
    ...     from Testing.ZopeTestCase.utils import startZServer
    ...     ip, port = startZServer()
    ...     return "http://{}:{}/{}".format(ip, port, portal.id)

    >>> def new_sample(services, client, contact, sample_type, date_sampled=None, **kw):
    ...     values = {
    ...         'Client': api.get_uid(client),
    ...         'Contact': api.get_uid(contact),
    ...         'DateSampled': date_sampled or DateTime().strftime("%Y-%m-%d"),
    ...         'SampleType': api.get_uid(sample_type)}
    ...     values.update(kw)
    ...     service_uids = map(api.get_uid, services)
    ...     sample = create_analysisrequest(client, request, values, service_uids)
    ...     return sample

    >>> def get_roles_for_permission(permission, context):
    ...     allowed = set(rolesForPermissionOn(permission, context))
    ...     return sorted(allowed)

Variables:

    >>> portal = self.portal
    >>> request = self.request
    >>> setup = api.get_senaite_setup()
    >>> bika_setup = api.get_bika_setup()

We need to create some basic objects for the test:

    >>> setRoles(portal, TEST_USER_ID, ['LabManager',])
    >>> client = api.create(portal.clients, "Client", Name="Client One", ClientID="C1", MemberDiscountApplies=False)
    >>> contact = api.create(client, "Contact", Firstname="Rita", Lastname="Mohale")
    >>> sampletype = api.create(setup.sampletypes, "SampleType", title="Blood", Prefix="B")
    >>> labcontact = api.create(bika_setup.bika_labcontacts, "LabContact", Firstname="Lab", Lastname="Manager")
    >>> department = api.create(setup.departments, "Department", title="Clinical Lab", Manager=labcontact)
    >>> category = api.create(setup.analysiscategories, "AnalysisCategory", title="Blood", Department=department)
    >>> MC = api.create(bika_setup.bika_analysisservices, "AnalysisService", title="Malaria Count", Keyword="MC", Price="10", Category=category.UID(), Accredited=True)
    >>> MS = api.create(bika_setup.bika_analysisservices, "AnalysisService", title="Malaria Species", Keyword="MS", Price="10", Category=category.UID(), Accredited=True)


Create a new sample:

    >>> sample = new_sample([MC, MS], client, contact, sampletype)
    >>> api.get_workflow_status_of(sample)
    'sample_due'

The report uses the Dexterity laboratory and its contact and bank details:

    >>> from senaite.batch.invoices.batchinvoice.reportview import MultiReportView
    >>> view = MultiReportView([], request)
    >>> from senaite.batch.invoices.batchinvoice.reportview import BatchInvoiceReportView
    >>> view.setup.instance == portal.setup
    True
    >>> single = BatchInvoiceReportView(sample, request)
    >>> single.setup.instance == portal.setup
    True
    >>> lab = view.laboratory
    >>> lab.instance == setup.laboratory
    True
    >>> fields = ("Phone", "EmailAddress", "TaxNumber", "PostalAddress",
    ...           "PhysicalAddress", "BankName", "BankBranch", "AccountType",
    ...           "AccountNumber", "Name", "LabURL")
    >>> [key for key in fields if not hasattr(lab, key)]
    []
    >>> view.get_invoice_lines([])["VAT_label"] == "{}% VAT".format(setup.getVAT())
    True

The installation registers both invoice behaviors on the DX types:

    >>> "senaite.batch.invoices.settings" in portal.portal_types["Setup"].behaviors
    True
    >>> "senaite.batch.invoices.laboratory_billing" in portal.portal_types["Laboratory"].behaviors
    True

The invoice header also works without the optional COA registry entries:

    >>> styles = view.get_coa_styles()
    >>> styles["ac_styles"]
    'max-height:68px; max-width:200px;'
    >>> styles["logo_styles"]
    'height:15px;'

An upgrade copies the old laboratory address once and keeps later DX edits:

    >>> from Products.Archetypes.Storage.annotation import AnnotationStorage
    >>> from senaite.batch.invoices.upgrade.v01_00_002 import migrate_configuration
    >>> from senaite.batch.invoices.behaviors import LaboratoryBilling
    >>> from OFS.SimpleItem import SimpleItem
    >>> old_lab = bika_setup.get("laboratory")
    >>> if old_lab is None:
    ...     _ = bika_setup._setObject("laboratory", SimpleItem())
    ...     old_lab = bika_setup.get("laboratory")
    >>> AnnotationStorage().set("BillingEmailAddress", old_lab, "old@example.com")
    >>> migrate_configuration(portal)
    >>> billing = LaboratoryBilling(setup.laboratory)
    >>> billing.billing_email_address == u"old@example.com"
    True
    >>> billing.billing_email_address = u"new@example.com"
    >>> migrate_configuration(portal)
    >>> billing.billing_email_address == u"new@example.com"
    True
