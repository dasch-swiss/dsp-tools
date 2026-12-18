# Problems

[`ProblemDetails`][dsp_vre._models.problems.ProblemDetails] holds one issue of one item:

- `detail` says what is wrong, for example [`DuplicateName`][dsp_vre._models.problem_types.DuplicateName]
  or [`RejectedByServer`][dsp_vre._models.problem_types.RejectedByServer].
- `context` says where, for example [`GroupContext(name="editors")`][dsp_vre._models.contexts.GroupContext]
  or a [`ClassName`][dsp_vre._models.names.ClassName].

`to_string()` gives a message for a person. `to_dict()` gives a dict for JSON or for a log.

Each item has a `validate()` method. It returns the problems of the item alone.
Each operation also validates the references between the items. You do not need to call `validate()` before it.

## Reference

::: dsp_vre._models.problems

::: dsp_vre._problems

::: dsp_vre._models.problem_types

::: dsp_vre._models.contexts
