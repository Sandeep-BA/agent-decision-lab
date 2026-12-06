"""Synthetic help-desk sentence pairs; label 1 means the same request. Author: Sandeep Belgavi."""
ROWS = [  # (a, b, same_request)
 ("Where is my order of three novels?", "My order with three novels has not arrived, where is it?", 1),
 ("I want to return a damaged cookbook.", "The cookbook arrived damaged and I would like to send it back.", 1),
 ("Can I change the delivery address for order B-1002?", "Please update the shipping address on order B-1002.", 1),
 ("How long does a refund take after I return a book?", "After sending a book back, when will I get my money?", 1),
 ("The ebook download link has expired.", "My download link for the ebook no longer works.", 1),
 ("Do you ship to Singapore?", "Can books be delivered to Singapore?", 1),
 ("I was charged twice for one order.", "My card shows two payments for a single order.", 1),
 ("Cancel my order before it ships.", "Please stop my order, I no longer want it, it has not shipped yet.", 1),
 ("The wrong edition was sent to me.", "I received a different edition from the one I ordered.", 1),
 ("Is the signed copy still in stock?", "Do you still have signed copies available?", 1),
 ("Pages 40 to 60 are missing from my book.", "My copy skips from page 39 to page 61.", 1),
 ("Can I use two gift cards on one order?", "Is it possible to pay for one order with two gift cards?", 1),
 ("Where is my order of three novels?", "Where is your store located?", 0),
 ("I want to return a damaged cookbook.", "Do you sell cookbooks for children?", 0),
 ("Can I change the delivery address for order B-1002?", "Can I change the email address on my account?", 0),
 ("How long does a refund take after I return a book?", "How long does shipping take to Singapore?", 0),
 ("The ebook download link has expired.", "Do ebooks expire after a year?", 0),
 ("Do you ship to Singapore?", "Do you have a store in Singapore?", 0),
 ("I was charged twice for one order.", "I ordered the same book twice by mistake.", 0),
 ("Cancel my order before it ships.", "My order shipped but tracking is not updating.", 0),
 ("The wrong edition was sent to me.", "When will the new edition be published?", 0),
 ("Is the signed copy still in stock?", "Can the author sign a copy I already own?", 0),
 ("Pages 40 to 60 are missing from my book.", "How many pages does this book have?", 0),
 ("Can I use two gift cards on one order?", "Can I buy a gift card for a friend?", 0),
]
PAIRS = [(a, b) for a, b, _ in ROWS]
LABELS = [same for _, _, same in ROWS]
