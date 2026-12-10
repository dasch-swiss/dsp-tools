# Problems

`ProblemDetails` holds one issue of one item:

- `detail` says what is wrong, for example `DuplicateName` or `RejectedByServer`.
- `context` says where, for example `GroupContext(name="editors")` or a `ClassName`.

`to_string()` gives a message for a person. `to_dict()` gives a dict for JSON or for a log.

Each item has a `validate()` method. It returns the problems of the item alone.
`set_up_project` also validates the references between the items. You do not need to call `validate()` before it.

## Reference

::: dsp_vre.models.problems

::: dsp_vre.models.problem_types

::: dsp_vre.models.contexts
