# Overdue Guard terms

The words only Overdue Guard uses. Words it shares with other features (overdue, trusted
answers, Hard cap…) are in the shared [glossary](../glossary/README.md).

## Terms

### Force Again

**What it is**

Overdue Guard's optional step after it lowers a late grade to Hard, before it caps Hard's wait
(**Again when Hard would wait over**, *Never* by default): a grade nothing measured becomes Again
when Hard would still wait longer than that many days. It never applies to a
[measured grade](../glossary/README.md#measured-grade).

![Overdue Guard's grade path: the Force Again step after "Overdue: lower", before "Overdue: cap Hard's wait"](images/01-grade-path.png)

**Example**

Set to 7 days: on Dec 31 Hard would wait *1mo*, more than 7, so a pressed Good becomes Again.
The limit is read against Anki's Hard, before the [Hard cap](../glossary/README.md#hard-cap).
