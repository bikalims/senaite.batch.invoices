# -*- coding: utf-8 -*-
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from senaite.batch.invoices.tests.base import SimpleTestCase


class TestNavigationUninstall(SimpleTestCase):

    def test_remove_navigation(self):
        portal = self.portal
        setRoles(portal, TEST_USER_ID, ["Manager"])
        setup = portal.setup
        setup.setSidebarFolders(("worksheets", "batch_invoices", "clients"))
        portal.portal_setup.runAllImportStepsFromProfile(
            "profile-senaite.batch.invoices:uninstall")
        self.assertEqual(setup.getSidebarFolders(), ("worksheets", "clients"))
        self.assertIn("batch_invoices", portal.objectIds())
        for name in ("Client", "Batch"):
            actions = portal.portal_types[name].listActions()
            self.assertNotIn("batch_invoices", [a.id for a in actions])
        self.assertNotIn("BatchInvoice",
                         portal.portal_types["Batch"].allowed_content_types)

    def test_legacy_invoice_transition(self):
        from AccessControl import Unauthorized
        from bika.lims.content.batch import Batch
        from senaite.batch.invoices.setuphandlers import uninstall
        from senaite.batch.invoices.setuphandlers import restore_invoice_transition

        portal = self.portal
        workflow = portal.portal_workflow.senaite_batch_workflow
        if workflow.states.get("invoiced") is None:
            workflow.states.addState("invoiced")
        if workflow.transitions.get("invoice") is None:
            workflow.transitions.addTransition("invoice")
        workflow.transitions["invoice"].new_state_id = "invoiced"
        states = workflow.states
        states["open"].transitions = ("cancel", "invoice", "close")
        states["invoiced"].transitions = ("invoice", "close")
        states["closed"].transitions = ("open",)
        batch = Batch("test-batch").__of__(portal.batches)
        self.assertTrue(workflow.isActionSupported(batch, "invoice"))
        uninstall(portal.portal_setup)
        uninstall(portal.portal_setup)
        self.assertFalse(workflow.isActionSupported(batch, "invoice"))
        self.assertRaises(Unauthorized, workflow.doActionFor, batch, "invoice")
        self.assertEqual(states["open"].transitions, ("cancel", "close"))
        self.assertEqual(states["invoiced"].transitions, ("close",))
        restore_invoice_transition(portal)
        self.assertTrue(workflow.isActionSupported(batch, "invoice"))
        self.assertEqual(states["open"].transitions,
                         ("cancel", "invoice", "close"))
        self.assertEqual(states["invoiced"].transitions, ("invoice", "close"))
        self.assertEqual(states["closed"].transitions, ("open",))

    def test_invoice_dispatch_requires_invoice_layer(self):
        from bika.lims.interfaces import IBatch, IBatchFolder, IClient
        from bika.lims.interfaces import IWorkflowActionAdapter
        from senaite.batch.invoices.interfaces import ISenaiteBatchInvoicesLayer
        from zope.component import getSiteManager
        from zope.publisher.interfaces.browser import IBrowserRequest

        lookup = getSiteManager().adapters.lookup
        for context in (IBatch, IBatchFolder, IClient):
            args = (IWorkflowActionAdapter, "workflow_action_invoice")
            self.assertIsNone(lookup((context, IBrowserRequest), *args))
            self.assertIsNotNone(lookup(
                (context, ISenaiteBatchInvoicesLayer), *args))
