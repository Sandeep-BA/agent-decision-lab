"""Synthetic Belgavi's Book Store help-desk corpus. Author: Sandeep Belgavi."""
DOCS = {
 'D1': 'Returns: a book can be returned within 30 days of delivery if it is unread and in its original condition.',
 'D2': 'Damaged items: if a book arrives damaged, send a photo within 7 days and we ship a replacement at no cost.',
 'D3': 'Gift cards cannot be exchanged for cash and do not expire.',
 'D4': 'Preorders are charged when the book ships, not when the order is placed.',
 'D5': 'Signed editions are final sale and cannot be returned unless they arrive damaged.',
 'D6': 'Refunds go back to the original payment method within 5 to 10 business days after we receive the return.',
 'D7': 'Standard shipping takes 3 to 6 business days; express shipping takes 1 to 2 business days.',
 'D8': 'To change a shipping address, contact the help desk before the order status becomes packed.',
 'D9': 'Ebooks can be downloaded up to five times from the account library page.',
 'D10': 'School and library orders over 50 copies receive a quote from the bulk orders team.',
 'D11': 'Lost parcels are investigated with the carrier for up to 10 business days before a reshipment.',
 'D12': 'Store credit is issued instead of a refund when the original payment method is no longer available.',
}
QUERIES = [
 ('my novel came with a ripped cover what do I do', 'D2'),
 ('how long until I get my money back', 'D6'),
 ('can I send back a signed copy', 'D5'),
 ('when will you charge me for a book that is not out yet', 'D4'),
 ('I moved, can I update where my order goes', 'D8'),
 ('the package never arrived', 'D11'),
 ('how many times can I download my ebook', 'D9'),
 ('my card was closed, how do I get refunded', 'D12'),
 ('is there a deadline to return a book', 'D1'),
 ('do gift cards run out', 'D3'),
 ('how fast is express delivery', 'D7'),
 ('we need 200 copies for a school', 'D10'),
]

DISTRACT = {
 'X1': 'Returns for school orders are handled by the bulk orders team, not the help desk.',
 'X2': 'Damaged gift wrap is replaced on request, but the gift message cannot be changed after packing.',
 'X3': 'Refund status is shown on the order page once the return parcel is scanned at the warehouse.',
 'X4': 'Shipping fees are not refunded unless the book arrived damaged or the wrong title was sent.',
 'X5': 'Ebook purchases cannot be refunded after the first download.',
 'X6': 'Address book entries in your account can be edited at any time from the profile page.',
 'X7': 'Express shipping is unavailable for preorders and oversized art books.',
 'X8': 'Store events and signings are announced on the events page two weeks ahead.',
 'X9': 'Carrier tracking can take 24 hours to show the first scan after the label is printed.',
 'X10': 'Gift cards bought with a promotion code cannot be combined with other discounts.',
 'X11': 'Covers of paperbacks may show minor shelf wear and are not considered damaged.',
 'X12': 'Bank transfers for large orders must reference the quote number.',
}
ALL = {**DOCS, **DISTRACT}
