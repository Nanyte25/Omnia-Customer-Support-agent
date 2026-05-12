"""
seed_data.py
Generates the knowledge base for Omnia Retail Ltd.

Run once to create data/policies.json and data/tickets.json.
These files are committed to the repo so the vectorstore build is
reproducible without hitting an LLM each time.
"""

import json
import os
from pathlib import Path

POLICIES = [
    {
        "id": "policy-001",
        "category": "returns",
        "title": "Standard Returns Policy",
        "content": (
            "Omnia Retail accepts returns within 30 days of purchase for most products. "
            "Items must be in original condition with all packaging intact. "
            "Electronic goods carry a 14-day return window due to rapid depreciation. "
            "Clearance and sale items are final sale and cannot be returned or exchanged. "
            "To initiate a return, the customer must log into their account and select "
            "'Start a Return' from the order history page. A prepaid returns label will be "
            "emailed within 2 business hours. Refunds are processed to the original payment "
            "method within 5-7 business days of the warehouse receiving the item."
        ),
        "metadata": {
            "source": "policy",
            "category": "returns",
            "last_updated": "2024-11-01",
            "version": "3.2"
        }
    },
    {
        "id": "policy-002",
        "category": "shipping",
        "title": "Shipping and Delivery",
        "content": (
            "Standard delivery takes 3-5 business days and is free on orders over €50. "
            "Express delivery (next business day) costs €9.99 and must be placed before 2pm. "
            "International shipping is available to EU countries only, taking 7-14 business days. "
            "Once dispatched, customers receive a tracking number by email. "
            "Omnia is not responsible for delays caused by carriers, customs, or force majeure events. "
            "Lost parcels (tracked as delivered but not received) must be reported within 14 days. "
            "We will file a carrier claim and dispatch a replacement within 48 hours of investigation."
        ),
        "metadata": {
            "source": "policy",
            "category": "shipping",
            "last_updated": "2024-10-15",
            "version": "2.8"
        }
    },
    {
        "id": "policy-003",
        "category": "warranty",
        "title": "Warranty and Repairs",
        "content": (
            "All electronics sold by Omnia Retail carry a minimum 12-month manufacturer warranty. "
            "Laptops and desktop computers carry a 24-month warranty. "
            "Warranty covers manufacturing defects and component failures under normal use. "
            "It does not cover physical damage, liquid damage, or software issues. "
            "To make a warranty claim, customers contact support with proof of purchase and a "
            "description of the fault. We arrange collection and send to the authorised repair centre. "
            "Typical repair turnaround is 10-15 business days. If unrepairable, a replacement "
            "or store credit equivalent to the purchase price is offered."
        ),
        "metadata": {
            "source": "policy",
            "category": "warranty",
            "last_updated": "2024-09-20",
            "version": "4.1"
        }
    },
    {
        "id": "policy-004",
        "category": "payment",
        "title": "Payment and Billing",
        "content": (
            "Omnia accepts Visa, Mastercard, American Express, PayPal, and bank transfer. "
            "Buy Now Pay Later is available via Klarna for orders over €100. "
            "All transactions are processed in EUR. "
            "Customers are charged at point of dispatch, not at point of order. "
            "If an item goes out of stock after ordering, no charge is made. "
            "Invoices are emailed automatically after dispatch. "
            "VAT receipts can be downloaded from the account order history page. "
            "Dispute a charge by contacting support within 60 days of the transaction date."
        ),
        "metadata": {
            "source": "policy",
            "category": "payment",
            "last_updated": "2024-08-01",
            "version": "2.0"
        }
    },
    {
        "id": "policy-005",
        "category": "account",
        "title": "Account Management",
        "content": (
            "Customers can manage their account at omnia-retail.ie/account. "
            "Password reset is self-service via the login page. "
            "Email address changes require identity verification — a code is sent to the old address. "
            "Account deletion requests are processed within 30 days under GDPR. "
            "Deleted accounts cannot be recovered. Order history is retained for 7 years for legal compliance. "
            "Suspicious activity should be reported to security@omnia-retail.ie immediately. "
            "Two-factor authentication is available and recommended for all accounts."
        ),
        "metadata": {
            "source": "policy",
            "category": "account",
            "last_updated": "2024-07-15",
            "version": "1.5"
        }
    },
    {
        "id": "policy-006",
        "category": "promotions",
        "title": "Promotions and Discount Codes",
        "content": (
            "Discount codes must be applied at checkout before payment is submitted. "
            "Codes cannot be applied retrospectively to completed orders. "
            "Only one discount code can be used per order. "
            "Codes cannot be combined with other promotions unless explicitly stated. "
            "Expired codes will not be reactivated under any circumstances. "
            "Loyalty points are earned at 1 point per €1 spent, excluding delivery charges. "
            "Points expire 18 months after the last transaction on the account."
        ),
        "metadata": {
            "source": "policy",
            "category": "promotions",
            "last_updated": "2024-06-01",
            "version": "1.2"
        }
    },
    {
        "id": "policy-007",
        "category": "escalation",
        "title": "Escalation and Complaints",
        "content": (
            "Customers who are dissatisfied with first-line support may request escalation to a "
            "senior agent. Escalation requests are acknowledged within 4 business hours. "
            "Formal complaints can be submitted via complaints@omnia-retail.ie. "
            "Complaints are investigated and a written response issued within 10 business days. "
            "If unresolved, customers may contact the European Consumer Centre. "
            "Compensation (discount codes, store credit) is at the discretion of the senior agent "
            "and is not guaranteed unless Omnia is found to be at fault."
        ),
        "metadata": {
            "source": "policy",
            "category": "escalation",
            "last_updated": "2024-11-10",
            "version": "1.0"
        }
    },
]

TICKETS = [
    {
        "id": "ticket-001",
        "category": "returns",
        "satisfaction": 5,
        "query": "I bought a laptop 10 days ago and the screen is flickering. Can I return it?",
        "resolution": (
            "Confirmed the purchase was within the 14-day electronics return window. "
            "Advised customer to initiate return via account portal. Prepaid label emailed. "
            "Full refund issued 6 days after warehouse receipt."
        ),
        "metadata": {"source": "ticket", "category": "returns", "satisfaction": 5, "resolved": True}
    },
    {
        "id": "ticket-002",
        "category": "shipping",
        "satisfaction": 4,
        "query": "My order ORD-48291 shows delivered but I haven't received it. What do I do?",
        "resolution": (
            "Checked tracking — marked delivered at 14:32 the previous day. "
            "Asked customer to check with neighbours and building concierge. "
            "Customer confirmed parcel found with next-door neighbour. Resolved."
        ),
        "metadata": {"source": "ticket", "category": "shipping", "satisfaction": 4, "resolved": True}
    },
    {
        "id": "ticket-003",
        "category": "warranty",
        "satisfaction": 3,
        "query": "My headphones stopped charging after 8 months. They're under warranty I think.",
        "resolution": (
            "Confirmed 12-month warranty applies. Customer provided proof of purchase. "
            "Collection arranged. Repair centre confirmed faulty charging port — manufacturing defect. "
            "Unit repaired and returned in 12 business days."
        ),
        "metadata": {"source": "ticket", "category": "warranty", "satisfaction": 3, "resolved": True}
    },
    {
        "id": "ticket-004",
        "category": "returns",
        "satisfaction": 2,
        "query": "I ordered a monitor 35 days ago and want to return it. It's too big for my desk.",
        "resolution": (
            "Outside the 30-day standard return window. Policy is clear — no exceptions for change of mind. "
            "Advised customer of the policy. Customer unhappy but acknowledged terms. "
            "Suggested checking resale platforms. Escalation not requested."
        ),
        "metadata": {"source": "ticket", "category": "returns", "satisfaction": 2, "resolved": True}
    },
    {
        "id": "ticket-005",
        "category": "payment",
        "satisfaction": 5,
        "query": "I was charged twice for my order ORD-55012. Please help.",
        "resolution": (
            "Verified order ORD-55012 — one confirmed charge of €349.99. "
            "Second transaction was a pre-authorisation hold that automatically released in 3-5 days. "
            "Explained the difference between a hold and a charge. Customer confirmed hold released. Resolved."
        ),
        "metadata": {"source": "ticket", "category": "payment", "satisfaction": 5, "resolved": True}
    },
    {
        "id": "ticket-006",
        "category": "shipping",
        "satisfaction": 1,
        "query": "My express delivery didn't arrive next day. I paid €9.99 for nothing.",
        "resolution": (
            "Order placed at 3:15pm — after the 2pm cutoff for next-day dispatch. "
            "Delivery arrived the following day (day 2). Policy states cutoff is 2pm. "
            "Despite this being within policy, refunded delivery charge as a goodwill gesture. "
            "Customer thanked and updated satisfaction to 4 after resolution."
        ),
        "metadata": {"source": "ticket", "category": "shipping", "satisfaction": 1, "resolved": True}
    },
    {
        "id": "ticket-007",
        "category": "account",
        "satisfaction": 5,
        "query": "I can't log in. It keeps saying my password is wrong but I know it's right.",
        "resolution": (
            "Advised password reset via login page. "
            "Customer completed reset, logged in successfully. "
            "Suggested enabling 2FA to prevent future lockouts. Customer enabled it."
        ),
        "metadata": {"source": "ticket", "category": "account", "satisfaction": 5, "resolved": True}
    },
    {
        "id": "ticket-008",
        "category": "promotions",
        "satisfaction": 2,
        "query": "My discount code SAVE10 didn't work at checkout. Can you apply it now?",
        "resolution": (
            "Order already processed — policy does not allow retrospective code application. "
            "Investigated code validity — SAVE10 had expired 2 days prior to the order. "
            "Offered a one-time 5% credit note as goodwill. Customer accepted."
        ),
        "metadata": {"source": "ticket", "category": "promotions", "satisfaction": 2, "resolved": True}
    },
    {
        "id": "ticket-009",
        "category": "warranty",
        "satisfaction": 4,
        "query": "My laptop keyboard has a stuck key after 18 months. Is this still under warranty?",
        "resolution": (
            "Laptop warranty is 24 months. Customer within warranty period. "
            "Assessed description — stuck key likely hardware defect, not physical damage. "
            "Collection arranged. Keyboard replaced under warranty. Returned in 14 days."
        ),
        "metadata": {"source": "ticket", "category": "warranty", "satisfaction": 4, "resolved": True}
    },
    {
        "id": "ticket-010",
        "category": "returns",
        "satisfaction": 5,
        "query": "I want to return a tablet I bought as a gift. I don't have the original box.",
        "resolution": (
            "Within 30-day return window. Original packaging preferred but not mandatory "
            "if item is in resaleable condition. Customer confirmed screen unscratched, all accessories present. "
            "Return approved. Refund issued."
        ),
        "metadata": {"source": "ticket", "category": "returns", "satisfaction": 5, "resolved": True}
    },
]


def main():
    out = Path(__file__).parent
    out.mkdir(parents=True, exist_ok=True)

    with open(out / "policies.json", "w") as f:
        json.dump(POLICIES, f, indent=2)
    print(f"Wrote {len(POLICIES)} policies → {out}/policies.json")

    with open(out / "tickets.json", "w") as f:
        json.dump(TICKETS, f, indent=2)
    print(f"Wrote {len(TICKETS)} tickets  → {out}/tickets.json")


if __name__ == "__main__":
    main()
