# -*- coding: utf-8 -*-
"""Robot acceptance layer for the Batch Invoices test site."""
from plone.app.robotframework.testing import REMOTE_LIBRARY_BUNDLE_FIXTURE
from plone.app.testing import FunctionalTesting
from plone.testing import zope
from senaite.batch.invoices.tests.base import SIMPLE_FIXTURE


SENAITE_BATCH_INVOICES_ACCEPTANCE_TESTING = FunctionalTesting(
    bases=(SIMPLE_FIXTURE, REMOTE_LIBRARY_BUNDLE_FIXTURE, zope.WSGI_SERVER_FIXTURE),
    name="senaite.batch.invoices:AcceptanceTesting",
)
