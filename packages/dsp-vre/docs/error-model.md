---
status: proposed
date: 2026-12-22
---

# Error Model of `dsp-vre`

## Summary

Today, every operation of `dsp-vre` returns the same result type, with one shared list of 27 problem kinds
([ADR 0001](developers/adr/0001-public-interface.md)). This causes three difficulties:

- The signature of an operation doesn't tell you which problems it can actually return.
- The list grows with every new operation, for all callers.
- If a class was created but its visibility could not be set, the result doesn't tell you which of the two failed.

This document proposes a different model:

- Each operation declares its own success type and its own short list of problems, so the signature tells you what can
  go wrong.
- An operation that writes several things returns a report with one entry per write.
- What happens to an item that already exists depends on which function you call, and the function name says so.
- If the connection is lost halfway, you still get the report of everything that was written before.

The first part of this document shows what it is like to use the model. The decisions and their reasons follow.
How it works internally is at the end, and you don't need that part to judge the interface.

## Using It

### The Input

All examples use the same small project: one user, and one data model with a class `Book` that has a title.

```python
from typing import assert_never

from dsp_vre import vre_data_model
from dsp_vre import vre_permissions
from dsp_vre import vre_project
from dsp_vre import vre_results
from dsp_vre import vre_session
from dsp_vre import vre_texts

shortcode = "4123"
biblio = vre_data_model.names("biblio")

project = vre_project.project(
    shortcode=shortcode,
    shortname="biblio-demo",
    longname="A bibliography",
    description=vre_texts.description(en="Books and their genres."),
    keywords=["bibliography"],
)
legal_settings = vre_project.legal_settings(
    enabled_media_licenses=[vre_project.License.CC_BY_4_0], data_copyright_holder="DaSCH"
)
editor = vre_permissions.user(
    username="editor", email="editor@example.com", given_name="Ed", family_name="Itor", password="a-long-password"
)
membership = vre_permissions.membership(
    user=vre_permissions.user_account(username="editor", email="editor@example.com"),
    role=vre_permissions.ProjectRole.WRITE,
)
data_model = vre_data_model.data_model(biblio, label="Bibliography")
title = vre_data_model.text_one_line_property(biblio.prop("hasTitle"), label=vre_texts.label(en="Title"))
book = vre_data_model.plain_class(
    biblio.cls("Book"),
    label=vre_texts.label(en="Book"),
    cardinalities=[vre_data_model.one_cardinality(biblio.prop("hasTitle"))],
    visibility=vre_permissions.Visibility.PRIVATE,
)
```

The membership refers to the user by username and email, and the cardinality refers to the property by name. This is
how `dsp-vre` works today, and the proposal doesn't change it. It means that you can add someone who already has an
account, without knowing their password, or use a property that is already on the server.

### A Script That Should Stop at the First Problem

Every operation returns a result, which is either a `Success` or a `Failure`. An operation doesn't raise an exception
when something goes wrong on the server. If you want one, call `expect()` on the result:

```python
session = vre_session.connect(server="http://localhost:3333", email="root@example.com", password="test").expect()

vre_project.create_project(session, project, legal_settings).expect()
vre_data_model.create_or_skip_data_model(
    session, shortcode, data_models=[data_model], properties=[title], classes=[book]
).expect()
```

`expect()` means "I expect that everything worked". If it did, you get the value, for example the session. If anything
failed, even a single write out of many, `expect()` raises an exception. There is one exception class for each kind of
problem, for example `NotFoundError`.

`expect()` can only raise once the operation has finished. By then, the operation has written everything it could, not
just the items before the first failure.

### Finding Out What Was Written

Creating the data model above takes several writes, and each can succeed or fail on its own. The operation therefore
returns a report with one entry per write. A failed write doesn't stop the others, unless they depend on it.

If you want to look at the report even though some writes failed, call `expect_report()` instead of `expect()`:

```python
report = vre_data_model.create_or_skip_data_model(
    session, shortcode, data_models=[data_model], properties=[title], classes=[book]
).expect_report()
for failed in report.failures:
    print(f"{failed.step.to_string()}: {failed.outcome.problem.to_string()}")
if not report.is_complete(book.name):
    for step_entry in report.of(book.name).entries:
        print(step_entry.to_string())
```

Suppose the data model and the class are already on the server, but the class has a different visibility there. The
server also rejects the new property. The report then looks like this:

| `step` (what was written)       | `item` (what it belongs to) | `outcome`                  |
| ------------------------------- | --------------------------- | -------------------------- |
| The data model `biblio`         | The data model              | `Success(Existing)`        |
| `biblio:Book`                   | `biblio:Book`               | `Success(Existing)`        |
| `visibility of biblio:Book`     | `biblio:Book`               | `Failure(OtherVisibility)` |
| `biblio:hasTitle`               | `biblio:hasTitle`           | `Failure(Rejected)`        |
| `biblio:Book / biblio:hasTitle` | `biblio:Book`               | `Failure(NotAttempted)`    |

`Book` has three entries because the class, its visibility and its cardinality are three separate writes. The property
was still tried after the visibility failed, because it doesn't depend on it. The cardinality does depend on the
property, so it was not attempted, and its `blocked_by` names `biblio:hasTitle`.

The two methods differ only in how they treat failed writes:

| What happened                                        | `expect()`         | `expect_report()`  |
| ---------------------------------------------------- | ------------------ | ------------------ |
| Every write succeeded                                | Returns the report | Returns the report |
| Some writes failed                                   | Raises             | Returns the report |
| The operation could not start, or was cut off midway | Raises             | Raises             |

`expect_report()` exists only for operations that return a report. On the result of `connect`, for example, it is a type
error.

### Items That May Already Exist

You decide what happens to an existing item by choosing the function. Two cases come up in practice.

**Users.** Add someone to the project, and create their account first if they don't have one:

```python
vre_permissions.create_or_ensure_users(session, [editor]).expect()
vre_permissions.add_or_skip_memberships(session, shortcode, [membership]).expect()
```

The username `editor` might already belong to somebody else. `create_or_ensure_users` notices this, because it compares
the email on the server with the email in your input. If they differ, you get the problem `UserMismatch`, the first line
raises, and the stranger is not added to your project. `create_or_skip_users` would not notice, because it doesn't
compare anything.

**Projects.** Create the project if it isn't there yet, and carry on if it is:

```python
vre_project.create_or_skip_project(session, project, legal_settings).expect()
```

The strict `create_project` is safer against a mistyped shortcode. If the project exists, it reports `AlreadyExists` and
leaves the legal settings alone (`NotAttempted`), so you can't change somebody else's project by accident.
`create_or_skip_project` doesn't protect you from that.

### Reacting to One Particular Problem

Often you know which problem to expect. Catch its exception, and read the details from `error.problem`:

```python
try:
    vre_project.create_project(session, project, legal_settings).expect()
except vre_results.AlreadyExistsError as error:
    print(f"The project is on the server: {error.problem.iri}")
```

To catch every kind of problem, use `except vre_results.ExpectationFailedError`.

The drawback is that mypy can't tell you whether the operation is able to raise this exception at all. If it isn't, the
`except` block is simply never used. If you want mypy to check this, use `match` as in the next section.

### Handling Every Problem

This is the signature of `create_users`, without its optional parameters:

```python
type CreateUserProblem = AlreadyExists | MissingRight | Rejected


def create_users(
    session: Session, users: Sequence[User]
) -> Result[
    Report[Created, CreateUserProblem],
    InvalidInput | Stopped[Created, CreateUserProblem],
]: ...
```

`Result[A, B]` means "a `Success` containing `A`, or a `Failure` containing `B`". So there are two cases:

- **`Success` with a `Report`.** The operation ran to the end. For each user, the report says either `Created`, or which
  of the three `CreateUserProblem`s occurred.
- **`Failure`.** Either the input was invalid and nothing was written (`InvalidInput`), or the operation was cut off
  midway, for example by a lost connection (`Stopped`). `Stopped` contains the report up to that point, which is why it
  has the same two types in its brackets.

A `Success` therefore means that the operation ran to the end, not that every write worked.

A caller that wants to handle everything uses `match`. If a later version of `create_users` can return another problem,
mypy points to the `assert_never`:

```python
match vre_permissions.create_users(session, [editor]):
    case vre_results.Success(value=users):
        for refused in users.failed:
            match refused:
                case vre_results.AlreadyExists(iri=iri):
                    print(f"The user is on the server: {iri}")
                case vre_results.MissingRight():
                    raise SystemExit("Log in as a system admin or as a project admin.")
                case vre_results.Rejected(reason=reason):
                    print(reason)
                case vre_results.NotAttempted():
                    print(refused.to_string())
                case _:
                    assert_never(refused)
    case vre_results.Failure(problem=problem):
        match problem:
            case vre_results.InvalidInput():
                raise SystemExit(problem.to_string())  # nothing was written
            case vre_results.Stopped(report=stopped_report, cause=cause):
                for entry in stopped_report.entries:
                    print(entry.to_string())
                raise cause
            case _:
                assert_never(problem)
```

Two details may be surprising:

- `NotAttempted` is handled here but doesn't appear in the signature. Any report can contain it, so listing it in every
  signature would only add noise.
- The `Failure` branch has a second `match` inside. Writing `case Failure(problem=InvalidInput())` directly would be
  shorter, but mypy then doesn't recognise that `InvalidInput` has been dealt with, and the `assert_never` check fails.

## Decisions

### Problems and Defects

The model distinguishes two ways in which something can go wrong:

- A **problem** is an answer. The operation did its job and found out that, for example, the project doesn't exist or
  you lack a right.
- A **defect** means there is no answer. For example, the connection was lost, or the server had an internal error.

1. **Each operation lists its own problems.** Examples are `NotFound`, `MissingRight`, `Rejected` and `Conflict`.
   `MissingRight` also says which role you need, where that is known.
2. **All input errors together are one problem.** `InvalidInput` holds the complete list. Callers normally print it, so
   there is no need to tell the individual errors apart in the signature.
3. **A defect ends the operation, and the operation returns `Stopped`.** `Stopped` has two fields: `cause` is the
   defect, and `report` says what happened to each write. Writes from before the defect keep their outcome. The write
   that was interrupted is `OutcomeUnknown`, because the server may or may not have carried it out. The rest are
   `NotAttempted`. If the defect came before the first write was planned, the report is empty and nothing was written.
4. **An operation that writes can fail as a whole in three ways:** `InvalidInput`, `NotFound` or `Stopped`. An operation
   can leave some of these out or add others. All other problems are in the report.
5. **After `Stopped`, call the operation again to finish the work.** Use a variant that accepts existing items (see
   [the variants](#one-function-for-each-way-to-treat-an-existing-item)). Repeating a strict operation would report
   `AlreadyExists` for everything the first call created.
6. **Only `expect()` and `expect_report()` raise exceptions.** Every other call returns a result. This includes
   `connect`, which returns `Stopped` if it can't reach the server.
7. **Each problem kind is a final class.** With the mypy option `warn_unreachable`, mypy then also reports code that
   handles a problem the operation can't return. This repository doesn't use the option today.

### Exceptions

There are two families of exceptions, one for problems and one for defects:

```text
ExpectationFailedError        There was a problem
├── AlreadyExistsError
├── BadCredentialsError
├── ConflictError
├── InvalidInputError
├── MissingRightError
├── NotAttemptedError
├── NotFoundError
├── OtherVisibilityError
├── OutcomeUnknownError
├── RejectedError
├── UnresolvedLinkError
└── UserMismatchError

DefectError                   There was a defect
├── ConnectionLostError
├── NotLoggedInError
├── ServerError
└── InternalError
    ├── UnexpectedStatusError
    ├── MalformedAnswerError
    └── UnsupportedDataError
```

**Problems.** Every problem has a matching exception: `NotFound` has `NotFoundError`, and so on. The exception carries
the problem in its field `problem`. mypy knows the exact type, so `error.problem.iri` works for an `AlreadyExistsError`.

**Defects.** These are grouped by what you can do about them:

| Exception             | What happened                                     | What you can do                           |
| --------------------- | ------------------------------------------------- | ----------------------------------------- |
| `ConnectionLostError` | The server didn't answer.                         | Check the connection and call again.      |
| `NotLoggedInError`    | The server answered 401.                          | Log in again and use the new session.     |
| `ServerError`         | The server answered 5xx.                          | Try again, it may work.                   |
| `InternalError`       | `dsp-vre` doesn't understand the server's answer. | Report it to us. Trying again won't help. |

`InternalError` is never raised itself, only its three subclasses, which say what exactly was not understood:

- `UnexpectedStatusError`: a status code that `dsp-vre` doesn't expect for this request.
- `MalformedAnswerError`: an answer that can't be read, for example because a field is missing.
- `UnsupportedDataError`: data that `dsp-vre` doesn't know, for example an unknown data license.

Most callers only need the four groups. We can add subclasses later without breaking them.

`NotAttemptedError` and `OutcomeUnknownError` are rare. You only see them if you call `expect()` on the `outcome` of a
single entry in a report.

**Exceptions don't contain the report.** For `Stopped`, `expect()` raises the original defect, for example
`ConnectionLostError`, and the report is gone. The reason is a limitation of Python: exception classes can't be generic,
so a report attached to an exception would lose its exact types, and mypy could no longer check the code that reads it.
If you need the report after a lost connection, use `match` and read it from `Stopped`.

### Reports

1. **A failed write only blocks the writes that depend on it.** All others are still tried. There is no parameter to
   change this. If we ever need an operation that stops at the first failure, it will be a separate function.
2. **An operation with more than one write returns a report, even for a single item.** A private class, for example,
   needs one write for the class and one for its visibility.
3. **The entries are a flat list, in the order of the writes.** Each entry has a `step` (what was written), an `item`
   (the input item it belongs to) and an `outcome`. A successful outcome is `Created` with the IRI of the new item,
   `Existing`, or `Written` for something that has no IRI, such as a setting or a cardinality.
4. **The input is checked completely before the first write.**
5. **`expect()` is the strict method, and has the short name.** A `Success` can contain failed writes. If `expect()` let
   those through, a script could carry on after a failure without anyone noticing. Whoever wants to continue with an
   incomplete report has to say so with `expect_report()`.
6. **Creating resources is different, and returns a `Batch`.** It has one result per resource and also knows the links
   between them. Calling the operation again after a lost connection would create duplicates, because resources have no
   unique name. The operation therefore returns `Failure(StoppedBatch(...))` with a resume state, which you pass to the
   next call. Take it from the result before you call `expect()`, which raises only the defect.

### One Function for Each Way to Treat an Existing Item

There can be up to three variants of an operation:

| Variant  | Example                  | If the item already exists                                                             |
| -------- | ------------------------ | -------------------------------------------------------------------------------------- |
| Strict   | `create_users`           | It is a problem: `AlreadyExists`.                                                      |
| Skip     | `create_or_skip_users`   | It is fine: `Existing`. Nobody checks whether it matches your input.                   |
| Verified | `create_or_ensure_users` | It is fine if it matches your input. If not, you get a problem that says what differs. |

1. **They are separate functions, not a parameter,** because each then has an exact signature. The strict variant never
   returns `Existing`, and the other two never return `AlreadyExists`.
2. **We only build the variants that somebody needs.** Users have all three. Projects have two: `create_project` and
   `create_or_skip_project`.
3. **The name always shows the variant, even if there is only one.** Examples are `create_or_skip_groups`,
   `add_or_skip_memberships`, `create_or_skip_controlled_vocabularies` and `create_or_skip_data_model`.
4. **Skipping applies to each write, not to the whole item.** If a class exists but lacks a cardinality, the cardinality
   is added.
5. **The docstring of a verified variant says what is compared.** `create_or_ensure_users` compares the username and the
   email, but not the names or the password.
6. **A skip variant still compares where ignoring a difference would be dangerous.** `add_or_skip_memberships` checks
   that username and email belong to the same person, and `create_or_skip_data_model` checks the visibility.

There is one exception to the first point. The server enables some licenses for every new project, so the report of
`create_project` can contain `Existing` for those. The entry for the project itself is never `Existing`.

A name consists of the verb, then the variant, then the object: `create_or_skip_users`. The verb has a fixed meaning:

| Verb     | Meaning                                                       | Examples                                                      |
| -------- | ------------------------------------------------------------- | ------------------------------------------------------------- |
| `create` | Makes something new that has its own name or IRI.             | Project, user, group, data model, class, property, vocabulary |
| `add`    | Attaches something to an existing item.                       | Membership                                                    |
| `set`    | Replaces a value that is always there, so it has no variants. | Legal settings, permission settings                           |

## Consequences

What gets better:

- The signature says what can go wrong, and mypy checks callers that want to handle all of it.
- The function name says what happens to existing items.
- A new operation doesn't affect the problem lists of the others.
- After a lost connection, you know what was written.

What it costs:

- There are two levels to understand: the result, and the report inside it. A `Success` can contain failed writes.
- A `Failure` doesn't always mean that nothing was written. It does for `InvalidInput` and `NotFound`, but not for
  `Stopped` and `StoppedBatch`.
- Every new problem kind needs two classes, the problem and its exception.
- There are more public functions, and callers have to choose between the variants.
- After an interrupted strict operation, you need a different function to finish the work.
- Internally, defects follow two rules: a primitive raises them, and an operation returns them.
- All existing callers break. The package is still at 0.x.
- The current HTTP clients discard the status code when the server refuses a request, so the code that sends the writes
  has to be rewritten rather than moved.
- A run in which many items already exist sends more requests than the first run, because each refused write is followed
  by a read.

## Changes to ADR 0001 if the Proposal Is Accepted

This document doesn't change ADR 0001. If the team accepts the proposal, a later change rewrites these parts:

| Part of ADR 0001                | Today                                                                        | With this proposal                                                                             |
| ------------------------------- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Principle 5, one item or many   | An operation accepts one item or a collection.                               | An operation takes a sequence, or one project with its settings.                               |
| Principle 6, results            | A bulk operation returns the created items and the failures.                 | An operation returns a report. Creating resources returns a batch.                             |
| Principle 7, one kind of item   | Each operation writes one kind of item.                                      | An operation can write several kinds, for example a data model with its classes.               |
| Principle 7, items that exist   | `create_project` fails if the project exists. `add_group` skips the group.   | The caller chooses a variant. Skipping still adds missing children.                            |
| Principle 8, continuation       | An interrupted bulk operation returns a state.                               | Calling a skip or verified variant finishes the work. Only creating resources returns a state. |
| Principle 11, functional errors | Every runtime condition is a result, including an unreachable server.        | The same, and `expect()` turns it into an exception.                                           |
| Result Model                    | `Success`, `PartialSuccess`, `Failure` and `Interrupted` for all operations. | `Result[A, B]`. The report replaces `PartialSuccess`, and `Stopped` replaces `Interrupted`.    |

The other principles, the package name, the domains and the import paths don't change.

## Open Questions

1. **Running the writes.** How does one write pass a value to a later one, and how are the writes ordered if they form a
   tree? Can `create_project` plan everything up front?
2. **`part_of` and circular links.** Both need a second write after the item exists. How
   should an operation write them?
3. **`set_legal_settings`.** A `set` operation should replace the old value. This one keeps a different value that is
   already on the server, and reports `Existing`. Should we change its behaviour or its name?
4. **"Exists, but differs".** `UserMismatch` and `OtherVisibility` are two problems of this type. Should one
   general kind replace them if a third comes up?
5. **`warn_unreachable`.** Should this repository switch on the mypy option?
6. **The meaning of a 500.** DSP-API answers 500 when a lock is taken, where trying again helps, but also for real bugs.
   `ServerError` can't tell them apart. Can DSP-API use another status for the lock
   ([DEV-8714](https://linear.app/dasch/issue/DEV-8714))?
7. **Long-running tasks, updates, deletes and file uploads.** The model has only been worked out for operations that
   create items or replace settings. Does it also fit these?

## Alternatives

### A Parameter Instead of Variants

A single function could take a parameter such as `on_existing=SKIP`. Its signature would then have to cover all
behaviours at once, or have one overload for each. A strict caller would have to handle `Existing`, and a skipping
caller `AlreadyExists`, although neither can happen.

The same applies to a parameter that decides whether to continue after a failed write. Nobody needs that choice today.

### Exceptions for All Failures

This would be the most familiar style in Python. But a Python signature doesn't show which exceptions a function raises,
and a type checker doesn't check them.

### An Exception That Contains the Report

After a lost connection, the operation could raise an exception that carries the report. All functions would then treat
defects in the same way. But the report would lose its exact types (see [Exceptions](#exceptions)), and the signature
wouldn't show that the operation can be interrupted. If the caller forgets to catch the exception, the resume state is
lost.

### Four Problem Categories

Pull request [#2574](https://github.com/dasch-swiss/dsp-tools/pull/2574) proposes a single `Result` class that sorts all
problems into four categories: input, conflict, not found and server.

| Question                                     | Four categories                       | This proposal                                                                                |
| -------------------------------------------- | ------------------------------------- | -------------------------------------------------------------------------------------------- |
| What does the signature say?                 | The same `Result` for every operation | The success type and the problems                                                            |
| How many cases does a caller handle?         | Four, for every operation             | Those of the operation. `create_or_skip_data_model` has 3 for the whole and 6 in the report. |
| What does a new kind change for callers?     | Nothing                               | mypy reports each `match` that doesn't handle it.                                            |
| How does a script stop after a failure?      | With an `if` for the problems         | With `expect()`                                                                              |
| Is a lost connection a result?               | Yes, a `ServerProblem`                | Yes, `Stopped` with the report                                                               |
| Can you tell that nothing was written?       | Yes, with `wrote_nothing`             | By the kind: every `Failure` except `Stopped` and `StoppedBatch`                             |
| Can you see that an item was partly written? | For each item                         | For each write, with the item it belongs to                                                  |

## How It Works Inside

This part is for people who work on `dsp-vre` itself.

### Primitives and Operations

A **primitive** is an internal function that does exactly one write, for one item. The public operations never talk to
the server directly when they write. They check the input, plan the writes, and call one primitive for each.

1. **A primitive is always strict.** The variants of an operation use the same plan, and only treat an `AlreadyExists`
   from the primitive differently.
2. **A primitive tries the write first, and reads only if the server refuses.** It then reads as much as it needs to
   name the precise problem. For example, a 403 for an item that exists becomes `AlreadyExists`, not `MissingRight`.
   The exception is a route that only accepts IRIs, where the primitive has to look up the IRIs first.
3. **A primitive receives only what it writes.** `create_class` writes a class without cardinalities and visibility, so
   it takes a `ClassDefinition` and not the public class. `ClassDefinition.from_class(book)` makes one from the other.
   These narrower classes stay private unless we explicitly decide otherwise.
4. **A primitive can be given values that are already known.** DSP-API wants the date of the last change with every
   write to a data model. Each successful write returns the new date, so the operation passes it to the next primitive
   as `version`. Without it, the primitive reads the date from the server. These values are immutable, and
   primitives share no other state.
5. **A primitive raises a defect, and the operation catches it.** A single write has nothing to report, so an exception
   is the simplest solution there. The operation turns it into `Stopped` with the report.
6. **Primitives are not public.** They live in modules with an underscore, and no `vre_*` module exports them. A
   convention test will make sure that only the operations import them.

### A Primitive in Code

This is the primitive `create_project`, without its docstring. The public operation has the same name:

```python
def create_project(session: Session, project: Project) -> Result[Created, AlreadyExists | MissingRight | Rejected]:
    context = project.as_context()
    answer = call(session, "POST", "/admin/projects", payload=serialise_project(to_parsed.project_metadata(project)))
    if answer.ok:
        return Success(Created(context=context, iri=answer.json().text("project", "id")))
    return refused_create(
        answer, context, lambda: _find_project(session, project.shortcode), needs=RequiredRole.SYSTEM_ADMIN
    )
```

If the server refuses, `refused_create` calls `_find_project` to see whether the project exists. If it does, the problem
is `AlreadyExists`. Otherwise, a 403 becomes `MissingRight` and a 400 becomes `Rejected`.

Defects are raised in three places: `call` raises them for a lost connection, a 401 and a 5xx, `refused_create` for an
unexpected status code, and `answer.json().text(...)` if the field is missing or is not a text.

### The Variants in Code

The three operations for users share one function, `_run_users`, which checks the input and writes the users one by one.
They differ only in the function that writes a single user. `create_users` uses the primitive itself, and the other two
use one of these:

```python
def _create_or_skip(session: Session, user: User) -> Result[Created | Existing, UserProblem]:
    return skip_existing(primitives.create_user(session, user))


def _create_or_ensure(session: Session, user: User) -> Result[Created | Existing, CreateOrEnsureUserProblem]:
    return treat_existing(primitives.create_user(session, user), lambda _: _same_user(session, user))
```

`create_or_skip_data_model` works in the same way with more writes, ordered by their dependencies.

## Wishes for DSP-API

When DSP-API refuses a write, it often doesn't say clearly why, and the primitive has to find out. The full list is in
[DEV-8714](https://linear.app/dasch/issue/DEV-8714). These three changes would help the most:

1. An error code in every error response. Today, a primitive needs a second request, or has to search the text of the
   message.
2. Setting the visibility when creating a class or property. Today, a private class takes two requests.
3. Accepting the shortcode instead of the project IRI. Today, a primitive has to look up the IRI first.
