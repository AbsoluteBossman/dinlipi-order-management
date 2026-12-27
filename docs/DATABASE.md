# Database ER diagram

Order -> Style -> OB, PO, production and documents. Accounting entries belong to an order.
`Counter` stands alone: it keeps the next order number.

![ER diagram](er_diagram.png)

```mermaid
erDiagram
    Buyer ||--o{ Order : "buyer"
    Order ||--o{ "Style" : "order"
    "Style" ||--o{ Operation : "style"
    Operation ||--o{ Assignment : "operation"
    Employee ||--o{ Assignment : "employee"
    "Style" ||--o{ POLine : "style"
    "Style" ||--o{ ProductionEntry : "style"
    ProductionEntry ||--o{ PayLine : "entry"
    Employee |o--o{ PayLine : "employee"
    "Style" ||--o{ StyleDocument : "style"
    AccountHead ||--o{ SubHead : "head"
    Order ||--o{ AccountEntry : "order"
    AccountHead ||--o{ AccountEntry : "head"
    "Style" |o--o{ AccountEntry : "style"
    AccountEntry ||--o{ EntryDocument : "entry"
    Counter {
        BigAuto id PK
        Char name UK
        PositiveInteger value
    }
    Buyer {
        BigAuto id PK
        Char name UK
    }
    Order {
        BigAuto id PK
        Char ref UK
        BigAuto buyer_id FK
        Char season
        Char merchandiser
        Date order_date
        Date ship_date
        Char currency
        Char payment_terms
        Char state
        Text remarks
        Integer rank
    }
    "Style" {
        BigAuto id PK
        BigAuto order_id FK
        Char style_no UK
        Char description
        Char item
        Char fabric
        PositiveInteger quantity
        Decimal fob
        Char colors
        Char ob_status
        Char po_status
        Char prod_status
        Char docs_status
        PositiveInteger operators
        PositiveInteger efficiency
        PositiveInteger hours
    }
    Employee {
        BigAuto id PK
        Char code UK
        Char name
    }
    Operation {
        BigAuto id PK
        BigAuto style_id FK
        Char name
        Char machine
        PositiveInteger count
        Decimal smv
        Decimal rate
    }
    Assignment {
        BigAuto id PK
        BigAuto operation_id FK
        Date work_date
        Char line
        BigAuto employee_id FK
        PositiveInteger count
    }
    POLine {
        BigAuto id PK
        BigAuto style_id FK
        Char po_number
        Char lot
        Char color
        Char size
        PositiveInteger quantity
        Date ship_date
        PositiveInteger position
    }
    ProductionEntry {
        BigAuto id PK
        BigAuto style_id FK
        Date date
        Char stage
        Char line
        PositiveInteger quantity
        Char created_by
    }
    PayLine {
        BigAuto id PK
        BigAuto entry_id FK
        BigAuto employee_id FK
        Char operation_name
        Char line
        Decimal pieces
        Decimal amount
    }
    StyleDocument {
        BigAuto id PK
        BigAuto style_id FK
        Char category
        Char name
        File file
        Char size_label
        Char uploaded_by
        Date uploaded_on
    }
    AccountHead {
        BigAuto id PK
        Char name UK
        Char type
    }
    SubHead {
        BigAuto id PK
        BigAuto head_id FK
        Char name
    }
    AccountEntry {
        BigAuto id PK
        BigAuto order_id FK
        BigAuto head_id FK
        Char sub_head
        BigAuto style_id FK
        Date date
        Char reference
        Decimal amount
        Char status
        Text remarks
    }
    EntryDocument {
        BigAuto id PK
        BigAuto entry_id FK
        Char name
        File file
        Char size_label
    }
```
