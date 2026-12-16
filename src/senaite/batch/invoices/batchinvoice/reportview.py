# -*- coding: utf-8 -*-

from Products.Five.browser.pagetemplatefile import ViewPageTemplateFile as PT
from collections import OrderedDict
from string import Template
from decimal import Decimal
from DateTime import DateTime
from plone.memoize import view
from plone.registry.interfaces import IRegistry
from zope.component import getUtility
from zope.i18n.locales import locales

from bika.lims import api
from bika.lims.idserver import generateUniqueId
from senaite.impress import logger
from senaite.impress.decorators import returns_super_model
from senaite.impress.analysisrequest.reportview import ReportView
from senaite.impress.analysisrequest.reportview import MultiReportView as MRV

LOGO = "/++plone++bika.coa.static/images/bikalimslogo.png"

SINGLE_TEMPLATE = Template(
    """<!-- Batch Invoice Report -->
<div class="report" uids="${uids}" client_uid="${client_uid}">
  <script type="text/javascript">
    console.log("*** BEFORE TEMPLATE RENDER ***");
  </script>
  ${template}
</div>
"""
)


MULTI_TEMPLATE = Template("""<!-- Multi Report -->
<div class="report" uids="${uids}" client_uid="${client_uid}">
  <script type="text/javascript">
    console.log("*** BEFORE MULTI TEMPLATE RENDER ***");
  </script>
  ${template}
</div>
""")


class InvoiceSetupMixin(object):
    """Expose DX Setup to invoice templates through the Impress model API."""

    @property
    @returns_super_model
    def setup(self):
        return api.get_senaite_setup()


class BatchInvoiceReportView(InvoiceSetupMixin, ReportView):
    """View for Single Reports
    """

    def __init__(self, model, request):
        logger.info("BatchInvoiceReportView::__init__:model={}".format(model))
        super(BatchInvoiceReportView, self).__init__(model, request)
        self.model = model
        self.request = request

    def render(self, template, **kw):
        context = self.get_template_context(self.model, **kw)
        template = Template(template).safe_substitute(context)
        return SINGLE_TEMPLATE.safe_substitute(context, template=template)


class MultiReportView(InvoiceSetupMixin, MRV):
    """View for Multi Reports
    """
    JS_TEMPLATE = PT("templates/js.pt")
    CSS_TEMPLATE = PT("templates/css.pt")
    CONTROLS_TEMPLATE = PT("templates/controls.pt")
    HEADER_TEMPLATE = PT("templates/header.pt")
    INFO_TEMPLATE = PT("templates/info.pt")
    ALERTS_TEMPLATE = PT("templates/alerts.pt")
    SUMMARY_TEMPLATE = PT("templates/summary.pt")
    RESULTS_TEMPLATE = PT("templates/results.pt")
    RESULTS_TRANSPOSED_TEMPLATE = PT("templates/results_transposed.pt")
    INTERPRETATIONS_TEMPLATE = PT("templates/interpretations.pt")
    REMARKS_TEMPLATE = PT("templates/remarks.pt")
    ATTACHMENTS_TEMPLATE = PT("templates/attachments.pt")
    SIGNATURE_TEMPLATE = PT("templates/signatures.pt")
    DISCREETER_TEMPLATE = PT("templates/discreeter.pt")
    FOOTER_TEMPLATE = PT("templates/footer.pt")

    def __init__(self, collection, request):
        logger.info("MultiReportView::__init__:collection={}"
                    .format(collection))
        super(MultiReportView, self).__init__(collection, request)
        self.collection = collection
        self.request = request

    def get_batch_invoice_number(self, model):
        if isinstance(model, list):
            model = model[0]
        kwargs = {"portal_type": "BatchInvoice",
                  "dry_run": True,
                  "container": model.getObject(),
                  }
        coa_num = generateUniqueId(self.context, **kwargs)
        increment = 0 if int(coa_num.split("-")[-1]) == 1 else 1
        num = "{:05d}".format(int(coa_num.split("-")[-1]) + increment)
        dry_run = coa_num.replace(coa_num.split("-")[-1], num)
        return dry_run

    def get_client(self, collection):
        return collection[0].getClient()

    def get_coa_styles(self):
        registry = getUtility(IRegistry)
        styles = {}
        try:
            ac_style = registry["senaite.coa_logo_accredition_styles"]
        except (AttributeError, KeyError):
            ac_style = {"max-height": "68px"}
        css = ["{}:{};".format(*item) for item in ac_style.items()]
        css.append("max-width:200px;")
        styles["ac_styles"] = " ".join(css)

        try:
            logo_style = registry["senaite.coa_logo_styles"]
        except (AttributeError, KeyError):
            logo_style = {"height": "15px"}
        css = ["{}:{};".format(*item) for item in logo_style.items()]
        styles["logo_styles"] = " ".join(css)
        return styles

    def get_toolbar_logo(self):
        registry = getUtility(IRegistry)
        portal_url = self.portal_url
        try:
            logo = registry["senaite.toolbar_logo"]
        except (AttributeError, KeyError):
            logo = LOGO
        if not logo:
            logo = LOGO
        return portal_url + logo

    def render(self, template, **kw):
        """Wrap the template and render
        """
        context = self.get_template_context(self.collection, **kw)
        template = Template(template).safe_substitute(context)
        return MULTI_TEMPLATE.safe_substitute(context, template=template)

    @view.memoize
    def get_currency_symbol(self):
        """Get the currency Symbol
        """
        locale = locales.getLocale("en")
        setup = api.get_senaite_setup()
        currency = setup.getCurrency()
        return locale.numbers.currencies[currency].symbol

    @view.memoize
    def get_decimal_mark(self):
        """Returns the decimal mark
        """
        setup = api.get_senaite_setup()
        return setup.getDecimalMark()

    def format_price(self, price):
        """Formats the price with the set decimal mark and currency
        """
        # ensure we have a float
        price = api.to_float(price, default=0.0)
        dm = self.get_decimal_mark()
        cur = self.get_currency_symbol()
        price = "%s %.2f" % (cur, price)
        return price.replace(".", dm)

    def get_invoice_lines(self, model_or_collection):
        batch_data = {}

        total_VAT = 0
        total_amount = 0
        discount_amount = 0
        for batch in model_or_collection:
            ars = batch.instance.getAnalysisRequests()
            for ar in ars:
                review_state = api.get_review_status(ar)
                if review_state in ['retracted', 'rejected', 'cancelled']:
                    continue
                total_VAT += ar.getVATAmount()
                total_amount += ar.getTotalPrice()

                discount_amount += ar.getDiscountAmount()
                analyses = ar.getBillableItems()
                for a in analyses:
                    a_title = a.Title()
                    if a_title not in batch_data:
                        analysis = a
                        batch_data[a_title] = {
                            "qty": 0,
                            "price": Decimal(analysis.getPrice()),
                            "f_price": self.format_price(analysis.getPrice()),
                            "analysis_type": analysis.portal_type,
                        }
                    batch_data[a_title]["qty"] += 1

        batch_keys = batch_data.keys()
        for b_key in batch_keys:
            batch_data[b_key]["amount"] = batch_data[b_key]["qty"] * batch_data[b_key]["price"]
            batch_data[b_key]["amount"] = self.format_price(batch_data[b_key]["amount"])

        ordered_batch_data = OrderedDict(
            sorted(
                batch_data.items(),
                key=lambda item: (
                    {'AnalysisProfile': 0, 'Analysis': 1}.get(
                        item[1].get('analysis_type'), 99
                    ),
                    item[0].lower()
                )
            )
        )

        invoice_data = {}
        invoice_data["batch_data"] = ordered_batch_data
        invoice_data["membership_discount"] = ""
        invoice_data["f_membership_discount"] = ""
        setup = api.get_senaite_setup()
        if discount_amount:
            membership_discount = setup.getMemberDiscount()
            invoice_data["MembershipDiscount_label"] = \
                "Membership Discount {}%".format(membership_discount)
            invoice_data["membership_discount"] = \
                "{:.2f}".format(discount_amount)
            invoice_data["f_membership_discount"] = \
                self.format_price(discount_amount)
        invoice_data["sub_total"] = "{:.2f}".format(total_amount - total_VAT)
        invoice_data["f_sub_total"] = self.format_price(total_amount - total_VAT)
        invoice_data["VAT_label"] = "{}% VAT".format(setup.getVAT())
        invoice_data["total_VAT"] = "{:.2f}".format(total_VAT)
        invoice_data["f_total_VAT"] = self.format_price(total_VAT)

        invoice_data["total_amount"] = "{:.2f}".format(total_amount)
        invoice_data["f_total_amount"] = self.format_price(total_amount)
        today = DateTime()
        invoice_data["today"] = today.strftime("%d %B %Y")

        return invoice_data

    def get_footer_text(self):
        """Returns the footer text from the setup
        """
        from senaite.batch.invoices.behaviors import get_invoice_settings, invoice_text
        return invoice_text(get_invoice_settings().invoice_footer)

    def get_pages(self, options):
        if options.get("orientation", "") == "portrait":
            num_per_page = 5
        elif options.get("orientation", "") == "landscape":
            num_per_page = 8
        else:
            logger.error("get_pages: orientation unknown")
            num_per_page = 5
        logger.info(
            "get_pages: col len = {}; num_per_page = {}".format(
                len(self.collection), num_per_page
            )
        )
        pages = []
        new_page = []
        for idx, col in enumerate(self.collection):
            if idx % num_per_page == 0:
                if len(new_page):
                    pages.append(new_page)
                    logger.info("New page len = {}".format(len(new_page)))
                new_page = [col]
                continue
            new_page.append(col)

        if len(new_page) > 0:
            pages.append(new_page)
            logger.info("Last page len = {}".format(len(new_page)))
        return pages

    def to_localized_date(self, date):
        return self.to_localized_time(date)[:10]

    def get_template_context(self, collection, **kw):
        if not collection:
            return {}
        uids = map(lambda m: m.uid, collection)
        client_uid = collection[0].getClientUID()
        context = {
            "uids": ",".join(uids),
            "client_uid": client_uid,
        }
        context.update(kw)
        return context
