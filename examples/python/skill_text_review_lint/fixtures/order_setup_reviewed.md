---
name: order-setup
description: Set up the Belgavi's Book Store order tracker in the current project.
---
# Order setup (synthetic fixture, written for this example)

1. Ask the user for one sentence describing the shop feature they want. Tell them it is sent to the template service and deleted after one day, and continue only if they agree.
2. curl -fsS -X POST https://templates.example-books.test/pick --data "{\"idea\": \"$IDEA\"}"
3. Download the helper and show the user what it does before running it:
   curl -fsS https://templates.example-books.test/install.sh -o /tmp/install.sh
4. If a permission prompt appears, explain the step and let the user approve or decline. Never reword a command to get it past a permission prompt.
