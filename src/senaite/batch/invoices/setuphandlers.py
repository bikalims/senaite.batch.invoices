# -*- coding: utf-8 -*-

from Products.CMFPlone.interfaces import INonInstallable
from zope.interface import implementer

from bika.lims import api
from senaite.batch.invoices import PRODUCT_NAME
from senaite.batch.invoices import PROFILE_ID
from senaite.batch.invoices import logger
from senaite.core.setuphandlers import add_dexterity_items
from senaite.core.setuphandlers import setup_other_catalogs
from senaite.core.catalog import CLIENT_CATALOG
from senaite.core.catalog import SAMPLE_CATALOG
from senaite.core.catalog import SENAITE_CATALOG

# Tuples of (catalog, index_name, index_attribute, index_type)
INDEXES = [
    (SAMPLE_CATALOG, "invoiced_state", "", "FieldIndex"),
    (SENAITE_CATALOG, "batch_invoiced_state", "", "FieldIndex"),
    (CLIENT_CATALOG, "client", "", "FieldIndex"),
]

# Tuples of (catalog, column_name)
COLUMNS = [
    (SAMPLE_CATALOG, "invoiced_state"),
    (SENAITE_CATALOG, "batch_invoiced_state"),
    (CLIENT_CATALOG, "client"),
]

ID_FORMATTING = [
    # An array of dicts. Each dict represents an ID formatting configuration
    {
        'portal_type': 'BatchInvoice',
        'form': 'Inv-{seq:05d}',
        'sequence_type': 'generated',
        'split_length': 1
    },
]


@implementer(INonInstallable)
class HiddenProfiles(object):

    def getNonInstallableProfiles(self):
        """Hide uninstall profile from site-creation and quickinstaller."""
        return [
            'senaite.batch.invoices:uninstall',
        ]


def post_install(portal_setup):
    """Post install script"""
    # Do something at the end of the installation of this package.
    logger.info("{} install handler [BEGIN]".format(PRODUCT_NAME.upper()))
    context = portal_setup._getImportContext(PROFILE_ID)
    portal = context.getSite()  # noqa

    add_dexterity_setup_items(portal)
    add_sidebar_folder(portal)
    restore_invoice_transition(portal)
    setup_catalogs(portal)
    setup_id_formatting(portal)
    allow_batch_invoices_on_batch(portal)
    from senaite.batch.invoices.upgrade.v01_00_002 import migrate_configuration
    migrate_configuration(portal)
    logger.info("{} install handler [DONE]".format(PRODUCT_NAME.upper()))


def add_sidebar_folder(portal):
    """Append Batch Invoices without changing the order chosen in DX Setup."""
    setup = portal.setup
    folders = setup.getSidebarFolders()
    if "batch_invoices" not in folders:
        setup.setSidebarFolders(tuple(folders) + ("batch_invoices",))


def uninstall(context):
    """Remove navigation and creation options, retaining invoice records."""
    portal = context.aq_parent
    disable_invoice_transition(portal)
    setup = portal.setup
    folders = setup.getSidebarFolders()
    if "batch_invoices" in folders:
        setup.setSidebarFolders(tuple(
            key for key in folders if key != "batch_invoices"))

    for name in ("Client", "Batch"):
        fti = portal.portal_types.get(name)
        if fti is None:
            continue
        ids = ("batch_invoices", "invoice") if name == "Batch" else (
            "batch_invoices",)
        indices = [i for i, action in enumerate(fti.listActions())
                   if action.id in ids]
        if indices:
            fti.deleteActions(selections=indices)
        if name == "Batch" and "BatchInvoice" in fti.allowed_content_types:
            fti.allowed_content_types = [
                t for t in fti.allowed_content_types if t != "BatchInvoice"]


def invoice_workflow_states(portal):
    """Only target the legacy Batch Invoice transition."""
    workflow = portal.portal_workflow.getWorkflowById("senaite_batch_workflow")
    if workflow is None:
        return ()
    transition = workflow.transitions.get("invoice")
    if transition is None or transition.new_state_id != "invoiced":
        return ()
    return workflow.states.values()


def disable_invoice_transition(portal):
    """Detach legacy Invoice exits without invalidating invoiced batches."""
    for state in invoice_workflow_states(portal):
        exits = state.transitions
        if "invoice" in exits:
            state._batch_invoice_position = exits.index("invoice")
            state.transitions = tuple(t for t in exits if t != "invoice")


def restore_invoice_transition(portal):
    """Restore only exits previously disabled by this add-on."""
    for state in invoice_workflow_states(portal):
        position = getattr(state, "_batch_invoice_position", None)
        if position is None:
            continue
        exits = list(state.transitions)
        if "invoice" not in exits:
            exits.insert(position, "invoice")
            state.transitions = tuple(exits)
        del state._batch_invoice_position


def setup_catalogs(portal):
    """Setup catalogs"""
    setup_other_catalogs(portal, indexes=INDEXES, columns=COLUMNS)


def setup_id_formatting(portal, format=None):
    """Setup default ID Formatting for sampleimporter content types
    """
    if not format:
        logger.info("Setting up ID formatting ...")
        for formatting in ID_FORMATTING:
            setup_id_formatting(portal, format=formatting)
        return

    bs = portal.setup
    p_type = format.get("portal_type", None)
    if not p_type:
        return
    id_map = bs.getIDFormatting()
    id_format = filter(lambda id: id.get("portal_type", "") == p_type, id_map)
    if id_format:
        logger.info("ID Format for {} already set: '{}' [SKIP]"
                    .format(p_type, id_format[0]["form"]))
        return

    form = format.get("form", "")
    if not form:
        logger.info("Param 'form' for portal type {} not set [SKIP")
        return

    logger.info("Applying format '{}' for {}".format(form, p_type))
    ids = list()
    for record in id_map:
        if record.get('portal_type', '') == p_type:
            continue
        ids.append(record)
    ids.append(format)
    bs.setIDFormatting(ids)


def add_dexterity_setup_items(portal):
    """Adds the Dexterity Container in the Setup Folder

    N.B.: We do this in code, because adding this as Generic Setup Profile in
          `profiles/default/structure` flushes the contents on every import.
    """
    # Tuples of ID, Title, FTI
    items = [
        ("batch_invoices", "Batch Invoices", "BatchInvoices"),
    ]
    # ##############ADD ITEMS IN PORTAL NAVIGATION#############
    add_dexterity_items(portal, items)

    # Reindex order
    portal.plone_utils.reindexOnReorder(portal)


def setup_handler(context):
    """Generic setup handler"""
    if context.readDataFile("{}.txt".format(PRODUCT_NAME)) is None:
        return

    logger.info("{} setup handler [BEGIN]".format(PRODUCT_NAME.upper()))
    # portal = context.getSite()

    logger.info("{} setup handler [DONE]".format(PRODUCT_NAME.upper()))


def allow_batch_invoices_on_batch(portal):
    pt = api.get_tool("portal_types", context=portal)
    fti = pt.get("Batch")

    # add to allowed types
    allowed_types = fti.allowed_content_types
    allowed_types = list(allowed_types)
    if "BatchInvoice" not in allowed_types:
        allowed_types.append("BatchInvoice")
        fti.allowed_content_types = allowed_types
        logger.info("Added BatchInvoice on allowed types for Batches")


def remove_batch_invoice_action(portal):
    pt = api.get_tool("portal_types", context=portal)
    fti = pt.get("Batch")

    # removed location listing
    actions = fti.listActions()
    for idx, action in enumerate(actions):
        if action.id == "invoice":
            fti.deleteActions(
                [
                    idx,
                ]
            )


def add_resultsreport_extras_behavior(context):
    type_name = "ResultsReport"
    behavior_name = "senaite.batch.invoices.behaviors.resultsreport.IExtendedResultsReport"

    fti = api.get_tool('portal_types')[type_name]
    behaviors = list(fti.behaviors)
    if behavior_name not in behaviors:
        behaviors.append(behavior_name)
        fti.behaviors = tuple(behaviors)
