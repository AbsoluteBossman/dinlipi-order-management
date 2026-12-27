# Business rules

All rules are enforced on the server, in `orders/services.py` and `orders/forms.py`.
The BR numbers refer to the BRS documents in `docs/brs`.

## Orders (BR-02)
- Buyer, season, merchandiser, order date and ship date are required.
- The reference `RF-ORD-YYMM-NNN` is generated on save and cannot be edited.
- New orders are listed first. Adding a style to a New order makes it Running.
- An order is Late when its ship date has passed and it is not Shipped.
- A Shipped order is not locked.

## Styles (BR-03)
- Style number is unique across all orders, ignoring capitals.
- Quantity is at least 1. A new style has all four statuses Not Started.
- Adding data moves a status from Not Started to In Progress. A user can set it by hand.

## Operational bulletin (BR-04)
- An operation needs a name, a count of at least 1 and at least one employee.
- Worker counts are whole numbers and their total cannot exceed the operation count.
  A smaller total is allowed and shows as unassigned.
- Assignments are kept per work date and line.
- *Copy previous day* copies all lines of the latest earlier date.
- Total SMV = SMV x count. Total rate = rate x count.

## Purchase orders (BR-05)
- A PO number is unique within a style.
- A new PO starts with Lot-1, the first style colour and quantity 0.
- Quantities may exceed the style quantity; the screen shows the difference.

## Production and pay (BR-06)
- Quantity is a whole number of at least 1.
- Sewing needs a line, and every operation fully assigned on that date and line.
- Pay = pieces x operation rate x worker's count, fixed when the entry is saved.
- Status is Completed when packed quantity reaches the style quantity.

## Documents (BR-07)
- Files are stored on the server, up to 10 MB each.
- Deleting the last file returns the status to Not Started.

## Accounting (no BRS yet)
- Entries belong to an order and can optionally point to one of its styles.
- Each head is either Earning or Expenditure. Net balance = earning - expenditure.
- Head names are unique. A new sub head typed in an entry is remembered.
- Amount cannot be negative. Status is Pending or Settled.

## Where this system differs from the prototype

| Topic | Prototype and BRS v1.2 | This system | BRS to update |
|---|---|---|---|
| Login | Any name and password | Real user accounts | Login note |
| Ship date | Not checked | Cannot be before order date | BR-02 (new) |
| Currency | Can change any time | Locked once accounting entries exist | BR-02 (new) |
| Count edited in OB table | Unchecked | Cannot go below the number assigned | BR-04 (new) |
| Blank names, negative numbers | Accepted in tables | Refused | BR-04, BR-05 (new) |
| Removing all operations | Status stays | Returns to Not Started | BR-04 (new) |
| PO number match | Case sensitive | Capitals ignored | BR-05-01 |
| Add lot | Could repeat a number | Always an unused number | BR-05-03 |
| Removing last PO line with the cross | Status stays | Returns to Not Started | BR-05-05 |
| Sample worker counts | 0.5 each, which could not be saved | Whole numbers, so sample pay figures differ | none |
| Sample sewing pay | Recalculated each time | Stored like any other entry | BR-06-04 |
| PO count on dashboard | Counted lot lines | Counts PO numbers | none, matches BR-01-03 |
| Documents | Name and size only | Real upload and download | BR-07 (new) |

Sample documents have a name and size but no file behind them.

## To confirm with the team or supervisor
- Should a production stage be limited by the stage before it? It is off by default
  (`ENFORCE_STAGE_LIMITS`).
- Should a Shipped order be locked?
- Who may see and edit accounting?
