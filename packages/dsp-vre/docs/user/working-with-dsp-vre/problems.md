# Problems

`ProblemDetails` holds one issue of one item:

- `detail` says what is wrong, for example `DuplicateName` or `RejectedByServer`.
- `context` says where, for example `GroupContext(name="editors")` or a `ClassName`.

`to_string()` gives a message for a person. `to_dict()` gives a dict for JSON or for a log.

[Problems per operation](problems-per-operation.md) lists the problem kinds of each operation.
The reference of each operation lists them too.

Each item has a `validate()` method. It returns the problems of the item alone.
Each operation also validates the references between the items. You do not need to call `validate()` before it.

## Reference

::: dsp_vre._models.problems

::: dsp_vre._models.problem_types

::: dsp_vre._models.contexts
