# Problems

[`ProblemDetails`][dsp_vre.vre_results.ProblemDetails] holds one issue of one item:

- `detail` says what is wrong, for example [`DuplicateName`][dsp_vre.vre_results.DuplicateName]
  or [`RejectedByServer`][dsp_vre.vre_results.RejectedByServer].
- `context` says where, for example [`GroupContext(name="editors")`][dsp_vre.vre_results.GroupContext]
  or a [`ClassName`][dsp_vre.vre_data_model.ClassName].

`to_string()` gives a message for a person. `to_dict()` gives a dict for JSON or for a log.

Each item has a `validate()` method. It returns the problems of the item alone.
Each operation also validates the references between the items. You do not need to call `validate()` before it.

## Reference

::: dsp_vre.vre_results.ProblemDetails

::: dsp_vre.vre_results.sort_problems

::: dsp_vre.vre_results.BadCredentials

::: dsp_vre.vre_results.ServerUnreachable

::: dsp_vre.vre_results.RejectedByServer

::: dsp_vre.vre_results.MissingRight

::: dsp_vre.vre_results.UnsupportedByServer

::: dsp_vre.vre_results.AlreadyExists

::: dsp_vre.vre_results.NotFound

::: dsp_vre.vre_results.NotSupportedYet

::: dsp_vre.vre_results.CircularInheritance

::: dsp_vre.vre_results.DuplicateName

::: dsp_vre.vre_results.UnresolvedReference

::: dsp_vre.vre_results.UserMismatch

::: dsp_vre.vre_results.MissingLanguage

::: dsp_vre.vre_results.EmptyText

::: dsp_vre.vre_results.InvalidFormat

::: dsp_vre.vre_results.EmptyValue

::: dsp_vre.vre_results.MissingValue

::: dsp_vre.vre_results.InvalidShortcode

::: dsp_vre.vre_results.DataLicenseNotEnabled

::: dsp_vre.vre_results.InvalidRestrictedView

::: dsp_vre.vre_results.FileVisibilityOnPrivateClass

::: dsp_vre.vre_results.FileVisibilityInPrivateProject

::: dsp_vre.vre_results.DuplicateCardinality

::: dsp_vre.vre_results.LimitedViewNotAllowed

::: dsp_vre.vre_results.IsPartOfWithSeveralTargets

::: dsp_vre.vre_results.PartOfPropertyInCardinalities

::: dsp_vre.vre_results.PartOfTargetNotPlain

::: dsp_vre.vre_results.LinkTargetWithoutFile

::: dsp_vre.vre_results.ProblemType

::: dsp_vre.vre_results.Context

::: dsp_vre.vre_results.ServerContext

::: dsp_vre.vre_results.ProjectContext

::: dsp_vre.vre_results.LegalSetting

::: dsp_vre.vre_results.LegalSettingsContext

::: dsp_vre.vre_results.PermissionSettingsContext

::: dsp_vre.vre_results.UserContext

::: dsp_vre.vre_results.GroupContext

::: dsp_vre.vre_results.MembershipContext

::: dsp_vre.vre_results.DataModelContext

::: dsp_vre.vre_results.ControlledVocabularyContext

::: dsp_vre.vre_results.NodeContext
