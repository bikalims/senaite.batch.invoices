Invoice workflow dispatch
-------------------------

Invoice actions on the main batches folder must open the preview and preserve
all selected UIDs instead of running the generic workflow transition.

    >>> from bika.lims.interfaces import IWorkflowActionAdapter
    >>> from zope.component import getMultiAdapter
    >>> from senaite.batch.invoices.browser.workflow.batch import WorkflowActionInvoiceAdapter
    >>> portal = self.portal
    >>> request = self.request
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
