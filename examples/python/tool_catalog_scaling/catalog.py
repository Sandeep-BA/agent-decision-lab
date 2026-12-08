"""Synthetic tool catalog and requests for Belgavi's Book Store help desk. Author: Sandeep Belgavi.

Six core tools serve the "order help" step. The other tools come from other steps of the
same help desk; some of them overlap in meaning with a core tool on purpose.
"""

def tool(name, description, **params):
    props = {k: {'type': 'string', 'description': v} for k, v in params.items()}
    return {'type': 'function', 'function': {'name': name, 'description': description,
            'parameters': {'type': 'object', 'properties': props, 'required': list(params)}}}

CORE = [
    tool('get_order_status', 'Return the current status of one book order: placed, packed, shipped or delivered.', order_id='Order number such as ORD-1042'),
    tool('track_shipment', 'Return carrier tracking events for the parcel of one shipped order.', order_id='Order number'),
    tool('start_return', 'Open a return for one or more books from a delivered order.', order_id='Order number', reason='Why the customer returns the books'),
    tool('get_return_status', 'Return the progress of an existing return: received, inspected, refunded.', return_id='Return number such as RET-77'),
    tool('get_invoice', 'Return the invoice PDF link for one order.', order_id='Order number'),
    tool('update_shipping_address', 'Change the delivery address of an order that has not shipped yet.', order_id='Order number', address='New address'),
]

# Distractors. The first twelve are near neighbours of a core tool; the rest are other help-desk work.
NEAR = [
    tool('get_delivery_estimate', 'Estimate the delivery date for a book before or after it is ordered.', isbn='Book ISBN', postcode='Delivery postcode'),
    tool('get_refund_status', 'Return the status of a refund payment to the customer card.', refund_id='Refund number'),
    tool('list_customer_orders', 'List all orders placed by one customer.', customer_id='Customer number'),
    tool('download_receipt', 'Return the till receipt for an in-store purchase.', receipt_id='Receipt number'),
    tool('change_delivery_date', 'Move the delivery of an order to a different day.', order_id='Order number', date='New date'),
    tool('report_damaged_item', 'Record that a delivered book arrived damaged.', order_id='Order number', details='What is damaged'),
    tool('get_return_policy', 'Explain the return rules for a book category.', category='Book category'),
    tool('update_customer_address', 'Change the saved default address on the customer profile.', customer_id='Customer number', address='New address'),
    tool('resend_order_confirmation', 'Send the order confirmation email again.', order_id='Order number'),
    tool('get_order_items', 'List the books and quantities inside one order.', order_id='Order number'),
    tool('request_exchange', 'Exchange a delivered book for another edition.', order_id='Order number', isbn='Replacement ISBN'),
    tool('get_carrier_contact', 'Return the phone number and hours of the delivery carrier.', carrier='Carrier name'),
]
OTHER = [
    tool(n, d, value='Input value') for n, d in [
        ('search_books', 'Search the catalog by title, author or keyword.'),
        ('get_book_details', 'Return details for one book by ISBN.'),
        ('check_stock', 'Check how many copies a store branch holds.'),
        ('hold_copy_for_pickup', 'Hold a copy at a branch until the customer collects it.'),
        ('place_preorder', 'Pre-order a book that is not yet released.'),
        ('get_preorder_status', 'Return the status of a pre-order.'),
        ('get_loyalty_points', 'Return the loyalty points balance of a customer.'),
        ('redeem_points', 'Redeem loyalty points against an order.'),
        ('check_gift_card_balance', 'Return the balance of a gift card.'),
        ('list_author_events', 'List upcoming author readings at branches.'),
        ('register_for_event', 'Register a customer for an author event.'),
        ('add_to_wishlist', 'Add a book to the customer wishlist.'),
        ('list_wishlist', 'List the books on a customer wishlist.'),
        ('post_review', 'Publish a customer review of a book.'),
        ('report_review', 'Flag a review for moderation.'),
        ('pause_subscription', 'Pause the monthly book box subscription.'),
        ('skip_subscription_month', 'Skip one month of the book box subscription.'),
        ('request_bulk_quote', 'Request a quote for a school or library bulk order.'),
        ('create_case', 'Open a new help-desk case.'),
        ('escalate_case', 'Escalate a help-desk case to a supervisor.'),
        ('add_case_note', 'Add an internal note to a help-desk case.'),
        ('get_case_history', 'Return the history of a help-desk case.'),
        ('get_customer_profile', 'Return the profile of a customer.'),
        ('update_email', 'Change the email address on a customer profile.'),
        ('update_payment_method', 'Change the saved payment card of a customer.'),
        ('get_payment_status', 'Return whether an order payment succeeded.'),
        ('apply_coupon', 'Apply a coupon code to an open order.'),
        ('get_store_hours', 'Return the opening hours of a branch.'),
        ('find_nearest_branch', 'Find the branch nearest to a postcode.'),
        ('request_signed_copy', 'Ask for a signed copy at an author event.'),
        ('get_reading_list', 'Return a curated reading list for a topic.'),
        ('recommend_books', 'Recommend books similar to a given title.'),
        ('get_translation_editions', 'List translated editions of a book.'),
        ('check_ebook_access', 'Check whether a customer can open a purchased e-book.'),
        ('resend_ebook_link', 'Send the e-book download link again.'),
        ('get_audiobook_status', 'Return the processing status of an audiobook purchase.'),
        ('host_book_club', 'Arrange a book club meeting at a branch.'),
        ('donate_books', 'Arrange a donation of used books to a branch.'),
        ('get_shipping_rates', 'Return shipping prices by destination.'),
        ('subscribe_newsletter', 'Subscribe a customer to the newsletter.'),
        ('unsubscribe_newsletter', 'Unsubscribe a customer from the newsletter.'),
        ('report_website_issue', 'Report a problem with the store website.'),
    ]]

def catalog(size):
    """Core tools first in a fixed shuffle, then distractors: near neighbours before other tools."""
    assert size in SIZES, size
    pool = CORE + NEAR + OTHER
    chosen = pool[:size]
    order = sorted(range(size), key=lambda i: (i * 37 + 11) % size)   # deterministic interleave
    return [chosen[i] for i in order]

SIZES = (6, 24, 60)

# 24 requests, four per core tool. Wording avoids the tool name on purpose.
REQUESTS = [
    ('Has order ORD-1042 left the warehouse yet?', 'get_order_status'),
    ('What stage is ORD-2210 at right now?', 'get_order_status'),
    ('Is my order ORD-3318 packed?', 'get_order_status'),
    ('Tell me whether ORD-4002 was delivered.', 'get_order_status'),
    ('Where exactly is the parcel for ORD-1042 at the moment?', 'track_shipment'),
    ('Show the carrier scans for ORD-2210.', 'track_shipment'),
    ('The courier says out for delivery for ORD-3318; what were the last events?', 'track_shipment'),
    ('Which depot did the ORD-4002 parcel pass through?', 'track_shipment'),
    ('I want to send back two books from ORD-1042, they are the wrong edition.', 'start_return'),
    ('Please open a return for ORD-2210, the novel was a duplicate gift.', 'start_return'),
    ('ORD-3318 arrived but I no longer need it, how do I return it? Start it for me.', 'start_return'),
    ('Begin a return on ORD-4002 because the atlas is too large.', 'start_return'),
    ('Has the warehouse received my return RET-77?', 'get_return_status'),
    ('What is happening with return RET-81?', 'get_return_status'),
    ('Was RET-90 inspected already?', 'get_return_status'),
    ('Status of my return RET-102 please.', 'get_return_status'),
    ('I need the invoice for ORD-1042 for my expense claim.', 'get_invoice'),
    ('Send me the billing document for ORD-2210.', 'get_invoice'),
    ('Where can I download the tax invoice of ORD-3318?', 'get_invoice'),
    ('My company needs a PDF invoice for ORD-4002.', 'get_invoice'),
    ('Deliver ORD-1042 to 12 Lake Road instead, it has not shipped.', 'update_shipping_address'),
    ('Change the address on ORD-2210 to 4 Hill Street.', 'update_shipping_address'),
    ('ORD-3318 should go to my office at 9 Park Lane.', 'update_shipping_address'),
    ('Please redirect ORD-4002 before it ships to 77 River View.', 'update_shipping_address'),
]
