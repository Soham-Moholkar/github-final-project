"""Version 1 starter manifests for the supported sensitive-write policy format."""

from .policy import POLICY_PATH

TEMPLATES = (
    (
        "ownership",
        "Resource ownership",
        "Record the expected ownership check for an order cancellation.",
        "PATCH /orders/:id/cancel",
        ("status",),
        ("assertOrderOwner",),
    ),
    (
        "payment_approval",
        "Payment approval",
        "Record the business approval required before writing a refund amount.",
        "PATCH /payments/:id/refund",
        ("amount",),
        ("assertRefundAllowed",),
    ),
    (
        "state_transition",
        "Sensitive state transition",
        "Record the expected state transition check for order fulfillment.",
        "PATCH /orders/:id/fulfillment",
        ("status",),
        ("assertFulfillmentTransition",),
    ),
)


def policy_templates():
    return {
        "path": POLICY_PATH,
        "templates": [
            {
                "id": identifier,
                "title": title,
                "description": description,
                "manifest": {"version": 1, "invariants": [{
                    "id": identifier, "route": route, "fields": fields,
                    "controls": controls, "description": description,
                }]},
            }
            for identifier, title, description, route, fields, controls in TEMPLATES
        ],
    }
