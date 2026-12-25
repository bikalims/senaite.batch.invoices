Invoice workflow dispatch
-------------------------

Invoice actions on the main batches folder must open the preview and preserve
all selected UIDs instead of running the generic workflow transition.

    >>> from bika.lims.interfaces import IWorkflowActionAdapter
    >>> from zope.component import getMultiAdapter
    >>> from senaite.batch.invoices.browser.workflow.batch import WorkflowActionInvoiceAdapter
    >>> portal = self.portal
    >>> from zope.interface import alsoProvides
    >>> from senaite.batch.invoices.interfaces import ISenaiteBatchInvoicesLayer
    >>> request = self.request
    >>> alsoProvides(request, ISenaiteBatchInvoicesLayer)
    >>> adapter = getMultiAdapter((portal.batches, request),
    ...     IWorkflowActionAdapter, name="workflow_action_invoice")
    >>> isinstance(adapter, WorkflowActionInvoiceAdapter)
    True
    >>> expected = portal.absolute_url() + "/batches/invoice?items=batch-one,batch-two"
    >>> adapter("invoice", ["batch-one", "batch-two"]) == expected
    True
    >>> request.response.getHeader("location") == expected
    True

DX settings and laboratory fields are available through their behaviors:

    >>> from senaite.batch.invoices.behaviors import IInvoiceSettings
    >>> from senaite.batch.invoices.behaviors import ILaboratoryBilling
    >>> settings = IInvoiceSettings(portal.setup)
    >>> settings.financials
    False
    >>> settings.financials = True
    >>> IInvoiceSettings(portal.setup).financials
    True
    >>> laboratory = portal.setup.get("laboratory")
    >>> billing = ILaboratoryBilling(laboratory)
    >>> billing.billing_email_address = u"billing@example.com"
    >>> ILaboratoryBilling(laboratory).billing_email_address
    u'billing@example.com'

The runtime helpers read the same values through the registered behaviors:

    >>> from senaite.batch.invoices.behaviors import get_invoice_settings
    >>> from senaite.batch.invoices.browser.batch.emailview import EmailView
    >>> IInvoiceSettings.providedBy(get_invoice_settings())
    True
    >>> get_invoice_settings().financials
    True
    >>> email = object.__new__(EmailView)
    >>> email.get_laboratory_billing_email()
    u'billing@example.com'

Installation adds Batch Invoices to the SENAITE sidebar once:

    >>> from senaite.batch.invoices.setuphandlers import add_sidebar_folder
    >>> from senaite.core.browser.viewlets.sidebar import SidebarNavigationAPI
    >>> sidebar = SidebarNavigationAPI(portal, request)
    >>> folders = sidebar.get_selected_folders()
    >>> folders[-1] == "batch_invoices"
    True
    >>> tree = sidebar._build_tree(portal, 1, (), folders)
    >>> [item["id"] for item in tree["children"]].count("batch_invoices")
    1

Preserve custom ordering, including an existing invoice entry:

    >>> portal.setup.setSidebarFolders(("worksheets", "clients"))
    >>> add_sidebar_folder(portal)
    >>> add_sidebar_folder(portal)
    >>> sidebar.get_selected_folders() == ("worksheets", "clients", "batch_invoices")
    True
    >>> portal.setup.setSidebarFolders(("batch_invoices", "samples"))
    >>> add_sidebar_folder(portal)
    >>> sidebar.get_selected_folders() == ("batch_invoices", "samples")
    True
    >>> portal.setup.setSidebarFolders(())
    >>> add_sidebar_folder(portal)
    >>> sidebar.get_selected_folders() == ("batch_invoices",)
    True
