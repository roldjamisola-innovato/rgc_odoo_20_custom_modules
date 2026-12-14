
{
    "name": "Purchase Sequential Discount",
    "version": "20.0.1.0.0",
    "depends": ["purchase", "web"],
    "author": "Innovato Information Technology Solutions",
    "website": "https://www.innovatotec.com",
    "category": "Accounting",
    "summary": "Apply sequential discounts on Purchase Order lines.",
    "data": ["views/seq_discount_view.xml"],
    "assets": {
        "web.assets_backend": [
            "purchase_sequential_discount/static/src/js/seq_discount_live_widget.js",
        ],
    },
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
