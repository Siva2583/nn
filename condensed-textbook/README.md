# Computer Science Fundamentals — Condensed Edition

A compact companion to the full textbook in this repository. Same subjects, same mechanism-first approach, same interview focus — written for revision and for readers who want the essentials without the long-form exposition.

A single PDF edition (77 pages, bookmarked, linked contents) is available at [Computer-Science-Fundamentals-Condensed.pdf](Computer-Science-Fundamentals-Condensed.pdf). A seven-day study schedule is also available as [STUDY-PLAN.md](STUDY-PLAN.md) and [Seven-Day-Interview-Plan.pdf](Seven-Day-Interview-Plan.pdf).

## Who this is for

- Engineers preparing for interviews who already know the vocabulary and need a fast, accurate refresher.
- Readers who want the mental model of a mechanism in one page rather than a chapter.
- Anyone reviewing before a system-design or backend interview where OS, database, and networking basics come up together.

## How it differs from the full edition

| Full edition | This edition |
| --- | --- |
| Chapters of 6,000–9,000 words | Chapters of roughly 900–1,300 words |
| One mechanism explored at length, with extended analogies | The mechanism, its failure modes, and the interview answer |
| 10 basic + 10 intermediate + 5 advanced questions per chapter | 5–6 questions per chapter, each with a short answer and one follow-up |
| 15 scenarios per subject | 10 scenarios per subject |
| Separate framework and reader's guide | One short guide (HOW-TO-USE.md) |

Nothing here is new theory: every statement is a compression of the corresponding full-edition chapter. Where the condensed text drops a detail, the full chapter is the place to read more.

## Structure

- **Part I — Operating Systems (8 chapters):** foundations, processes and threads, scheduling, synchronization, deadlocks, memory, I/O and files, and a scenario review.
- **Part II — Databases (9 chapters):** relational fundamentals, SQL, normalization, indexing, transactions, isolation, distributed operations, backend integration, and a scenario review.
- **Part III — Networks (8 chapters):** fundamentals, layering, addressing, transport, HTTP and TLS, DNS and the request lifecycle, security and architecture, and a scenario review.
- **Part IV — Interview Drills:** a 50-question bank, 20 tricky follow-ups, a backend synthesis, one timed mock interview, and one-page revision sheets.

## Conventions

Questions are numbered within each chapter and grouped at the end. Answers are deliberately short — the goal is a correct, complete sentence you could say aloud, followed by an optional follow-up that shows depth. Code examples use Java, Spring Boot, and PostgreSQL because those are the systems most interviewers probe; the underlying mechanisms are language-agnostic.

## A note on precision

Condensed material is optimized for recall, not completeness. Specific numbers, version-dependent behavior, and vendor details should be confirmed against the current official documentation before being quoted in an interview.