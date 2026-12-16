# Problems

`ProblemDetails` holds one issue of one item:

- `detail` says what is wrong, for example `DuplicateName` or `RejectedByServer`.
- `context` says where, for example `GroupContext(name="editors")` or a `ClassName`.

`to_string()` gives a message for a person. `to_dict()` gives a dict for JSON or for a log.

The return type of each operation names the problem kinds that it can return, for example
`Result[CreateProjectProblem]`. A type checker shows a `match` case that cannot occur, or a missing one.
[Problems per operation](problems-per-operation.md) lists the kinds of each operation.

Each item has a `validate()` method. It returns the problems of the item alone.
Each operation also validates the references between the items. You do not need to call `validate()` before it.

## Reference

::: dsp_vre._models.problems

::: dsp_vre._models.problem_types

::: dsp_vre._models.contexts
