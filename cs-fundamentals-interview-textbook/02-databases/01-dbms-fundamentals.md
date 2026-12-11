# Chapter 1 — DBMS Fundamentals and the Relational Model

## 1.1 What a database management system is

A **database management system (DBMS)** is software that provides a declarative, shared, persistent, and controlled way to store and query data. It sits between application programs and the physical storage devices. The application asks for rows that satisfy a condition; the DBMS decides how to find them, how to keep concurrent updates consistent, how to recover after a crash, and how to enforce access rules.

A DBMS is not merely a library that reads and writes files. A file API exposes bytes and offsets; a DBMS exposes a logical data model, a query language, integrity constraints, transactions, and a catalog. Those abstractions are the product. The physical layout is an implementation detail that the application should not have to manage directly.

The word **database** can refer to two related things. In a narrow sense, it means the stored data itself. In a broader sense, it means the entire managed system: the data, the schema, the query processor, the storage engine, and the transaction manager. Context usually clarifies which is meant. In this book, "database" often refers to the logical collection of data, while "DBMS" refers to the software managing it.

### The DBMS's core responsibilities

A useful way to organize the design is to separate responsibilities:

- **Query processing.** Parse SQL, validate it against the catalog, transform it into an execution plan, and execute the plan.
- **Storage management.** Organize data into pages and extents, manage free space, and perform reads and writes.
- **Buffer management.** Keep frequently used pages in memory and decide which pages to evict.
- **Transaction management.** Group operations into atomic units and enforce isolation.
- **Recovery management.** Use logs and checkpointing to restore consistency after a failure.
- **Concurrency control.** Coordinate simultaneous access without corrupting data.
- **Authorization and security.** Decide which users or roles may perform which operations.
- **Integrity enforcement:** check constraints such as keys, foreign keys, and domain rules.
- **Catalog management:** store metadata about tables, indexes, views, users, and privileges.

These responsibilities overlap. A query plan may depend on statistics maintained by the catalog; a transaction may acquire locks managed by the concurrency-control subsystem; a buffer eviction may interact with recovery. The boundaries are conceptual, not rigid module walls.

## 1.2 Why a file system is not enough

It is tempting to say that a database is "just files" or that a file system is "just a database." Both statements obscure the important differences. A file system manages blocks, inodes, directories, and permissions. A DBMS manages records, relationships, queries, transactions, and integrity. The DBMS typically uses the file system as its storage layer, but it adds a substantial amount of logic above it.

Consider an application that stores customer orders in a collection of JSON files. At first, this can work. As requirements grow, several problems appear:

- **Redundancy and inconsistency.** The same customer address may be repeated in many order files. Updating it in one place but not another creates conflicting copies.
- **Weak query capability.** Finding "all orders over $500 placed last month" requires reading and parsing every file. The application must implement filtering, sorting, and aggregation itself.
- **Concurrency.** Two processes updating the same file can overwrite each other's changes. Implementing safe concurrent updates requires locking, atomic writes, and careful recovery.
- **Crash recovery.** If a process dies halfway through rewriting a file, the file may be truncated or partially updated. A DBMS uses logs and atomic commit protocols to avoid this.
- **Integrity.** The file system can enforce file-level permissions, but it cannot enforce "every order must reference an existing customer" or "the order total must equal the sum of its line items."
- **Security granularity.** File permissions are often coarse. A DBMS can grant one role the right to insert orders but not to read payroll data.
- **Query optimization.** A file-based application cannot easily ask the storage layer to choose an index or reorder operations.

A DBMS solves these problems by introducing a data model, a query language, a transaction manager, and a storage engine. The cost is additional complexity and overhead: the DBMS itself consumes memory and CPU, and a poorly designed schema or query can be slower than a specialized file format. The trade-off is usually worthwhile when data is shared, concurrent, valuable, or queried in changing ways.

### The boundary is not absolute

Modern systems blur the line. A file system may provide atomic rename, copy-on-write snapshots, or direct I/O. A database may expose file-like interfaces or store data in custom files. A search engine may use a database for metadata and its own inverted index for retrieval. The useful question is not "is this a database or a file?" but "which guarantees and abstractions does this layer provide, and which ones must the application supply?"

## 1.3 Database architecture

A simplified architecture looks like this:

```text
+-------------------------------------------------------------+
| Application / ORM / driver                                  |
+-------------------------------------------------------------+
| Query parser, validator, planner, optimizer                 |
+-------------------------------------------------------------+
| Execution engine: joins, aggregation, sorting, access paths |
+-------------------------------------------------------------+
| Transaction manager, lock manager, MVCC / recovery          |
+-------------------------------------------------------------+
| Buffer manager / page cache                                 |
+-------------------------------------------------------------+
| Storage manager: pages, extents, files                      |
+-------------------------------------------------------------+
| File system / raw device                                    |
+-------------------------------------------------------------+
```

The **query processor** receives SQL and turns it into an executable plan. Parsing checks syntax; validation checks that tables and columns exist and that the user has permission; the optimizer chooses among equivalent plans using statistics and cost estimates. The **execution engine** carries out the plan: scanning a table, probing an index, joining two inputs, sorting, aggregating, and returning rows.

The **storage manager** knows how pages are laid out on disk and how free space is tracked. The **buffer manager** caches pages in RAM. When an execution engine asks for a page, the buffer manager either returns it from memory or reads it from storage. When a page is modified, the buffer manager must eventually write it back, subject to the transaction and recovery rules.

The **transaction manager** coordinates atomicity and isolation. It may use locks, multi-versioning, or both. The **recovery manager** uses logs to undo incomplete transactions or redo committed ones after a crash. The **catalog** stores metadata: table definitions, column types, index definitions, statistics, and privileges. The catalog is itself data, often stored in tables protected by the DBMS.

Different databases implement these components differently. A shared-everything parallel database may distribute pages across nodes; an embedded database may run in-process; a cloud database may separate compute from storage. The conceptual roles remain useful even when their physical placement changes.

## 1.4 The relational model

The relational model represents a database as a collection of **relations**. A relation is conceptually a table: a set of rows, where each row has the same set of columns. The formal terminology is useful because it clarifies constraints:

- A **tuple** is a row.
- An **attribute** is a column.
- A **relation schema** defines the table's name, columns, and types.
- A **relation instance** is the set of tuples currently stored.
- A **domain** is the set of permissible values for an attribute.

The relational model is not defined by the SQL syntax. SQL is a language for querying and modifying relational data; the model is the underlying mathematical structure. This distinction matters because SQL has implementation-specific behavior — `NULL` semantics, duplicate handling, type coercion — that is not a perfect mirror of the formal model. A good interview answer can use the relational vocabulary without pretending that SQL is a pure implementation of the model.

### Why relations are useful

Relations are simple enough to reason about and powerful enough for many application domains. A table can be described by a schema; constraints can express which rows are valid; a query can specify the result set without prescribing the access path. The DBMS can change the physical storage — adding an index, repartitioning a table, caching pages — without changing the logical relation. This separation between logical description and physical implementation is a central benefit of declarative data systems.

## 1.5 Keys and relationships

A **key** is an attribute, or a set of attributes, whose values uniquely identify a tuple within a relation. Keys are how the relational model expresses identity and relationships.

### Candidate keys

A **candidate key** is a minimal set of attributes that uniquely identifies each tuple. "Minimal" means no proper subset of the key also uniquely identifies tuples. A table may have more than one candidate key. For example, a `users` table might have both a `user_id` column and an `email` column, where each is unique. Either could serve as a primary key, but only one is usually chosen.

### Super keys

A **super key** is any set of attributes whose values uniquely identify a tuple. Every candidate key is a super key, but a super key may contain extra attributes. For example, `(user_id, email)` is a super key if `user_id` alone is already unique, but it is not minimal. Super keys are useful for understanding uniqueness; candidate keys are the minimal versions.

### Primary keys

A **primary key** is a chosen candidate key used to identify rows within a table. It has several practical consequences:

- Its values must be unique.
- It generally cannot be null, because null would make it impossible to distinguish rows.
- It provides a stable reference for foreign keys.
- It often creates a unique index, which supports efficient lookups.

The primary key is a relational concept and a physical implementation choice. In PostgreSQL, a primary key creates a unique B-tree index and enforces uniqueness and not-null constraints. The database does not require the primary key to be the "first" column or to have a particular physical layout.

### Foreign keys

A **foreign key** is an attribute or set of attributes in one table that references a candidate key in another table. It enforces **referential integrity**: a value in the child table must match an existing key value in the parent table, or be null if the column is nullable. For example, `orders.customer_id` can be a foreign key referencing `customers.id`. An attempt to insert an order with an unknown customer ID fails unless constraints are deferred or disabled.

Foreign keys are not merely documentation. The database can enforce them, and enforcement has a cost: each insert or update may require a lookup in the parent table, and deleting or updating a parent row may cascade or be restricted. The choice to enforce a foreign key is therefore both a data-modeling decision and a performance decision.

### Composite keys

A **composite key** is a key made of more than one attribute. In an order-line table, `(order_id, product_id)` might uniquely identify a line if an order cannot contain the same product twice. Composite keys are common in junction tables that represent many-to-many relationships. They also create index-design questions: the order of columns in a composite index matters, and a query that filters only on the second column may not benefit from an index whose leftmost column is the first.

### Natural versus surrogate keys

A **natural key** is an existing business identifier, such as an email address or a country code. A **surrogate key** is an artificial identifier, often an integer or a UUID, introduced for stability and simplicity. Surrogate keys can be convenient because internal identifiers rarely change, but they are not automatically better. A natural key can expose duplicate data or create cascading updates if a business identifier changes. A surrogate key adds a column and may encourage joins. The choice depends on the domain and the access patterns.

## 1.6 Constraints and integrity

A **constraint** is a rule that the database enforces on the data. Constraints are part of the schema, not merely application conventions. They protect against bugs in any client, not only the one that happens to validate input correctly.

Common constraint categories include:

- **Domain constraints:** values must belong to a permitted type or range. A `CHECK (age >= 0)` constraint or a `NOT NULL` constraint are examples.
- **Entity integrity:** the primary key must be unique and non-null, so each row has a distinct identity.
- **Referential integrity:** foreign-key values must reference existing rows, or be null where allowed.
- **Business rules:** constraints that encode domain-specific invariants, such as a column value being one of a set of states.

A `UNIQUE` constraint is related to keys but not identical to a primary key. A table can have multiple unique constraints, and a unique column may allow one null value (the exact behavior for multiple nulls depends on the database). A primary key is usually chosen for identity; unique constraints protect alternative identifiers.

Constraints have a performance and design cost. Every check consumes CPU, and some constraints require indexes or locks. But constraints are often cheaper than discovering corruption in production. A foreign-key constraint can prevent orphaned rows that would otherwise require expensive cleanup. A check constraint can turn an invalid state into an immediate error rather than a silent data-quality problem.

## 1.7 Relational versus non-relational databases

The relational model is not the only option. **Non-relational** systems — often grouped under NoSQL — include document stores, key-value stores, wide-column stores, and graph databases. They make different trade-offs:

- A **document store** organizes data as JSON-like documents, often with a flexible schema. It can fit nested application objects naturally, but cross-document joins and multi-document transactions may be limited or expensive.
- A **key-value store** maps keys to opaque values. It can be extremely fast and horizontally scalable for simple lookups, but query flexibility is limited.
- A **wide-column store** organizes data into rows with dynamic columns, often optimized for large-scale distributed writes.
- A **graph database** models entities and relationships explicitly, which can be efficient for highly connected data.

The relational model remains a strong default for transactional business data because it provides declarative querying, constraints, joins, and a mature ecosystem. NoSQL systems can be better for specific workloads: enormous write throughput, flexible schemas, geographic distribution, or specialized access patterns. The choice is not a religious one. A well-designed system may use a relational database for transactions and a search engine for full-text retrieval, or a key-value store for caching and a relational database for durable records.

> **Interview trap:** "NoSQL means no schema." Many NoSQL systems have schemas, or at least schema-on-read conventions and validation rules. The difference is often where the schema is enforced and how rigidly. Similarly, "SQL databases can't scale" is outdated; modern relational systems support replication, partitioning, and distributed deployments. The meaningful comparison is about consistency models, query capabilities, operational trade-offs, and workload fit.

## 1.7 A backend example: an order record

Consider an e-commerce order table:

```sql
CREATE TABLE orders (
    order_id       BIGINT PRIMARY KEY,
    customer_id    BIGINT NOT NULL REFERENCES customers(id),
    status         TEXT NOT NULL CHECK (status IN ('created', 'paid', 'shipped', 'cancelled')),
    total_cents    INTEGER NOT NULL CHECK (total_cents >= 0),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

The `order_id` is a surrogate primary key. The `customer_id` is a foreign key that prevents an order from referencing a nonexistent customer. The `status` check constraint restricts the lifecycle states. The `total_cents` check prevents negative totals. The `created_at` default records when the row was inserted.

Each constraint expresses an invariant that would otherwise live in application code. The application could forget to check `status`; the database will not. The application could insert an order for a deleted customer; the foreign key prevents it. This does not mean the application should never validate input — early validation improves error messages and avoids unnecessary work — but database constraints are the last line of defense and make the data model self-documenting.

## 1.8 How to explain this in an interview

A concise answer might be:

> "A DBMS is a transactional data manager, not just a file-reading library. It provides a relational model, a declarative query language, integrity constraints, concurrency control, and recovery. The relational model represents data as relations — tables of tuples — and uses keys to identify rows and express relationships. A primary key uniquely identifies a row; a foreign key enforces referential integrity. Constraints encode invariants that would otherwise be scattered across application code. The DBMS sits above a file system or storage engine, but it adds query planning, buffering, locking or MVCC, and logging."

If the interviewer asks why a database is needed at all, mention redundancy, concurrent access, crash recovery, and ad hoc querying. If the conversation turns to NoSQL, avoid declaring one model universally superior; describe the trade-offs.

## 1.9 Common misconceptions

**"A database is just a file with a query language."** The query language is only one part. The transaction manager, concurrency control, recovery system, and constraint enforcement are what make a database reliable under concurrent and failure-prone conditions.

**"A primary key is always an integer."** A primary key can be any unique, non-null column or combination of columns. Surrogate integer keys are common, but natural keys and UUIDs are also used.

**"A foreign key is just a comment."** A foreign key can be enforced by the database, and enforcement prevents orphaned references. Some applications choose not to enforce foreign keys for performance or migration reasons, but that is a deliberate trade-off, not the definition.

**"A unique constraint and a primary key are identical."** Both enforce uniqueness, but a primary key also implies non-nullness and is usually the row's identity. A table can have several unique constraints but only one primary key.

**"NoSQL is always faster."** NoSQL systems can be faster for specific access patterns, especially simple key lookups or high-volume writes. Relational systems can be extremely fast for indexed queries and transactions. Performance depends on schema, indexes, query shape, concurrency, and hardware.

**"Normalization means splitting everything into tiny tables."** Normalization reduces redundancy and update anomalies, but it does not mean eliminating all duplication. Denormalization is sometimes a deliberate, controlled trade-off.

## 1.10 Key takeaways

- A DBMS provides persistent, shared, transactional data management with declarative querying and integrity enforcement.
- The relational model represents data as relations; SQL is the language used to query and modify them.
- Keys identify rows: candidate keys are minimal unique identifiers, the primary key is chosen for identity, and foreign keys enforce relationships.
- Constraints encode invariants and protect data quality beyond any single application's validation.
- Relational and non-relational systems make different trade-offs; the right choice depends on access patterns, consistency needs, and operational constraints.

---

## Chapter 1 question bank

### Basic

**1. What is a DBMS?**

**Answer:** A DBMS is software that manages persistent, shared data, providing a data model, query language, integrity constraints, concurrency control, and recovery.

**Plain-English explanation:** It is the layer that lets many programs safely read and write the same data without each one inventing its own file format and locking scheme.

**Follow-up:** Is a database the same as a DBMS?

**Follow-up answer:** Not exactly. The database is the data and its schema; the DBMS is the software managing it. In casual usage, "database" often refers to the whole system.

**2. Why not store application data in ordinary files?**

**Answer:** Files can work for small, single-writer workloads, but they do not provide declarative querying, record-level integrity, concurrent transaction management, or crash recovery without substantial custom code.

**Plain-English explanation:** A file system manages bytes and permissions; a database manages records, relationships, and the invariants between them.

**Follow-up:** Could a highly specialized application build those features itself?**

**Follow-up answer:** Yes, and some systems do. The question is whether the cost and risk are justified. A DBMS provides these capabilities as a reusable, tested foundation.

**3. What is a relation?**

**Answer:** In the relational model, a relation is a table-like structure consisting of tuples (rows) with the same set of attributes (columns).

**Plain-English explanation:** It is a set of records with a consistent shape, where each column has a defined meaning and type.

**Follow-up:** Is a relation the same as a SQL table?**

**Follow-up answer:** Conceptually close, but SQL tables include implementation details such as physical storage, constraints, and type coercion. The relational model is the mathematical abstraction; SQL is a practical language for working with it.

**4. What is a candidate key?**

**Answer:** A candidate key is a minimal set of attributes whose values uniquely identify each tuple in a relation.

**Plain-English explanation:** It is the smallest combination of columns that acts as a unique identifier.

**Follow-up:** Can a table have more than one candidate key?**

**Follow-up answer:** Yes. A users table might have both a user ID and a unique email address; either could identify the row, though only one is usually chosen as the primary key.

**5. What is a primary key?**

**Answer:** A primary key is the candidate key chosen to identify rows within a table. Its values must be unique, and it is typically non-null.

**Plain-English explanation:** It is the row's official identity, used by other tables to refer to it.

**Follow-up:** Does the primary key determine the physical order of rows?**

**Follow-up answer:** Not necessarily. A primary key often creates a unique index, but the table's heap or storage order is a separate implementation detail. In PostgreSQL, for example, a primary key does not by itself guarantee that rows are physically sorted by that key.

**6. What is a foreign key?**

**Answer:** A foreign key is an attribute or set of attributes in one table that references a candidate key in another table, enforcing referential integrity.

**Plain-English explanation:** It prevents an order from claiming to belong to a customer who does not exist.

**Follow-up:** Can a foreign key be null?**

**Follow-up answer:** Yes, if the column is nullable. A null foreign key means "no reference," not "a reference to a null row." The exact semantics depend on the database's null handling.

**7. What is a composite key?**

**Answer:** A composite key is a key made up of two or more attributes that together uniquely identify a row.

**Plain-English explanation:** Sometimes no single column is unique, but a combination is.

**Follow-up:** Why does column order matter in a composite index?**

**Follow-up answer:** A B-tree index is ordered by the leftmost column first. A query that filters only on a later column may not use the index efficiently unless the index is designed for that access pattern.

**8. What is a constraint?**

**Answer:** A constraint is a rule enforced by the database on the allowed data, such as a uniqueness, not-null, check, or foreign-key constraint.

**Plain-English explanation:** It is a built-in guardrail that prevents invalid rows from being stored.

**Follow-up:** Are constraints only for performance?**

**Follow-up answer:** No. Their primary purpose is correctness and data integrity. They can also help the optimizer, but that is an additional benefit.

**9. What is referential integrity?**

**Answer:** Referential integrity is the guarantee that references between tables point to existing rows, or are null where permitted.

**Plain-English explanation:** A child record cannot claim a parent that does not exist.

**Follow-up:** What happens if a parent row is deleted while children reference it?**

**Follow-up answer:** The database may reject the delete, cascade it, or set child references to null, depending on the foreign-key action. Silently leaving orphans is not referential integrity.

**10. What is a schema?**

**Answer:** A schema is the structural definition of the database: tables, columns, types, constraints, indexes, and often ownership or namespace information.

**Plain-English explanation:** It is the blueprint that describes what valid data looks like.

**Follow-up:** Is a schema the same as the data?**

**Follow-up answer:** No. The schema is the structure; the instance is the data currently stored. Changing the schema is a structural change; changing the data is not.

### Intermediate

**11. Why is a file system insufficient for a multi-user transactional application?**

**Answer:** A file system provides block storage and file-level permissions, but it does not by itself provide record-level constraints, declarative querying, transactional atomicity, isolation, or crash recovery for application data.

**Plain-English explanation:** It can store the bytes, but it does not know what an order, customer, or payment means, so it cannot enforce the business invariants.

**Follow-up:** Does that mean databases do not use file systems?**

**Follow-up answer:** Many databases use the file system as a storage layer. The DBMS adds its own page management, logging, and concurrency control above it. Some databases use raw devices or custom storage engines instead.

**12. What is the difference between a super key and a candidate key?**

**Answer:** A super key is any set of attributes that uniquely identifies tuples; a candidate key is a minimal super key, with no unnecessary attributes.

**Plain-English explanation:** `(id, name)` may be a super key if `id` alone is unique, but it is not minimal. `(id)` is the candidate key.

**Follow-up:** Why does minimality matter?**

**Follow-up answer:** Minimal keys avoid redundant identifiers and make constraints and indexes simpler to reason about. A non-minimal key still enforces uniqueness, but it may imply unnecessary uniqueness among attributes that are not actually identifiers.

**13. What is the difference between a natural key and a surrogate key?**

**Answer:** A natural key comes from the domain, such as an email address or ISBN; a surrogate key is an artificial identifier, often an integer or UUID.

**Plain-English explanation:** A natural key is meaningful to the business; a surrogate key is a database-generated label.

**Follow-up:** Why might a surrogate key be preferable?**

**Follow-up answer:** It is usually stable, compact, and independent of business changes. A natural key can change, be reused, or be exposed in URLs; a surrogate key avoids coupling internal references to mutable business data.

**14. What is data independence?**

**Answer:** Data independence is the ability to change the physical storage or organization of data without changing the logical schema or application queries.

**Plain-English explanation:** The application asks for rows by name; the database can add an index or move pages without rewriting the application.

**Follow-up:** What are the two forms?**

**Follow-up answer:** Logical data independence concerns changing the logical schema without rewriting applications; physical data independence concerns changing storage structures without changing the logical schema.

**15. Why can a database enforce a constraint that an application cannot?**

**Answer:** The database sees every write path, including other applications, scripts, and administrative tools. An application-level check protects only one code path; a database constraint protects the invariant at the point of storage.

**Plain-English explanation:** A rule in the warehouse's loading dock applies to every truck, not just the ones driven by one company.

**Follow-up:** Are application checks still useful?**

**Follow-up answer:** Yes. Early validation gives better error messages and avoids unnecessary work, and it can enforce rules that are not expressible as database constraints. Database constraints are the final backstop.

**16. What is the difference between a `UNIQUE` constraint and a primary key?**

**Answer:** Both enforce uniqueness, but a primary key also implies non-nullness and is conventionally the row's identity. A table can have multiple unique constraints but only one primary key.

**Plain-English explanation:** A primary key is the main identifier; unique constraints protect other alternative identifiers.

**Follow-up:** Can a unique column contain nulls?**

**Follow-up answer:** Often yes, depending on the database and the number of nulls. In PostgreSQL, multiple nulls are allowed in a unique column by default. The exact behavior is implementation-specific.

**17. Why might a database not enforce foreign keys?**

**Answer:** Enforcement adds lookups and locking overhead, and some systems or migration strategies prefer to handle referential integrity in application code. Disabling enforcement is a deliberate trade-off, not a statement that relationships do not matter.

**Plain-English explanation:** The database can check every relationship, but that check costs time and may constrain bulk operations.

**Follow-up:** What is the risk of not enforcing them?**

**Follow-up answer:** Orphaned rows and inconsistent reports become possible. Cleanup is harder because invalid references may already be distributed across many tables.

**18. What is the difference between a schema and an instance?**

**Answer:** The schema is the structure — tables, columns, types, constraints. The instance is the actual data stored at a given moment.

**Plain-English explanation:** The schema is the form; the instance is the filled-in responses.

**Follow-up:** Can the schema change without changing the data?**

**Follow-up answer:** Some schema changes require data migration or table rewrites; others are metadata-only. The distinction between logical schema and physical storage affects how expensive a change is.

**19. What is a composite primary key, and when is it useful?**

**Answer:** A composite primary key uses multiple columns to uniquely identify a row. It is useful in junction tables for many-to-many relationships, where `(student_id, course_id)` identifies enrollment.

**Plain-English explanation:** The combination is unique even though neither column alone is.

**Follow-up:** What are the trade-offs?**

**Follow-up answer:** Composite keys can make foreign-key references and joins more verbose, and index column order matters. A surrogate key may be simpler, but it adds a column and changes the identity model.

**20. Why is the relational model more than a set of tables?**

**Answer:** It defines relations, domains, keys, and integrity constraints, and it separates logical structure from physical storage. SQL is one implementation language, not the entire model.

**Plain-English explanation:** The tables are the visible surface; the guarantees about uniqueness, relationships, and consistency are the substance.

**Follow-up:** Does SQL always follow the formal model exactly?**

**Follow-up answer:** No. SQL adds practical features and has implementation-specific behavior, especially around nulls, duplicate rows, type conversion, and transaction isolation. Understanding the formal model helps, but production SQL requires knowing the particular database.

### Advanced

**21. How would you explain the difference between a primary key and a unique index?**

**Answer:** A primary key is a logical identity constraint; a unique index is a physical structure that enforces uniqueness. A primary key is usually implemented with a unique index, but the concepts are not identical. A table can have multiple unique indexes and only one primary key.

**Plain-English explanation:** The key is the rule; the index is one way to enforce and accelerate it.

**Follow-up:** Can a unique index exist without a constraint?**

**Follow-up answer:** Yes. Some databases allow creating an index with a uniqueness property without declaring a formal unique constraint, and the catalog and enforcement semantics may differ. The practical distinction matters for migrations and introspection.

**22. How can a database enforce a foreign key efficiently?**

**Answer:** It typically maintains an index on the referenced parent key and checks each child insert or update against it. It may also need to handle parent deletes or updates according to the configured action.

**Plain-English explanation:** The database looks up the parent row by key; an index makes that lookup fast.

**Follow-up:** Why is an index on the child column also useful?**

**Follow-up answer:** Queries that join or filter by the foreign key benefit from an index on the child column. The parent-side index supports the integrity check; the child-side index supports access paths. They serve different purposes.

**23. What happens to a transaction's locks when it rolls back?**

**Answer:** The database releases the locks held by the transaction and undoes its changes using the recovery mechanism. Other transactions waiting on those locks can proceed.

**Plain-English explanation:** Rolling back frees the resources the transaction was holding and removes its partial work.

**Follow-up:** Does rollback always mean no external side effects occurred?**

**Follow-up answer:** No. Database rollback undoes database changes, but it cannot automatically undo an email that was sent, a payment captured by an external provider, or a message published to another system. Those require compensating actions or careful transaction boundaries.

**24. Why can a schema change be expensive even if the logical change seems small?**

**Answer:** Adding a column may require rewriting a table, updating indexes, or holding locks; changing a type may require validation and conversion. The cost depends on the database's implementation and the table size.

**Plain-English explanation:** The logical change is one line, but the physical storage and indexes may need to be rebuilt.

**Follow-up:** How do online migration techniques help?**

**Follow-up answer:** They use expand-contract patterns: add new structures compatibly, backfill in batches, switch reads and writes gradually, and remove old structures only after they are no longer needed. This reduces lock duration and downtime.

**25. Is a database's logical schema the same as its physical schema?**

**Answer:** No. The logical schema describes tables, columns, and constraints as seen by applications. The physical schema describes pages, extents, indexes, partitions, compression, and storage layout.

**Plain-English explanation:** The logical schema is the menu; the physical schema is the kitchen layout that produces it.

**Follow-up:** Why is the distinction useful?**

**Follow-up answer:** It lets the database optimize storage without changing application queries, and it lets administrators reason about performance and capacity separately from the data model.
