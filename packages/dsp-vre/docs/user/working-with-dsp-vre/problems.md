# Problems

A [`Failure`][dsp_vre.vre_results.Failure] holds one problem. An
[`InvalidInput`][dsp_vre.vre_results.InvalidInput] problem holds a list of
[`ProblemDetails`][dsp_vre.vre_results.ProblemDetails].

## The Problem of a Failure

Each kind of problem is a class of its own, for example [`BadCredentials`][dsp_vre.vre_results.BadCredentials].
`context` says where the problem is. The other fields depend on the kind.
`to_string()` gives a message for a person.

## Problem Details

[`ProblemDetails`][dsp_vre.vre_results.ProblemDetails] holds one issue of one item:

- `detail` says what is wrong, for example [`DuplicateName`][dsp_vre.vre_results.DuplicateName]
  or [`UnresolvedReference`][dsp_vre.vre_results.UnresolvedReference].
- `context` says where, for example [`GroupContext(name="editors")`][dsp_vre.vre_results.GroupContext]
  or a [`ClassName`][dsp_vre.vre_data_model.ClassName].

`to_string()` gives a message for a person. `to_dict()` gives a dict for JSON or for a log.

Each item has a `validate()` method. It returns the problems of the item alone.
Each operation validates its input before the first write. You do not need to call `validate()` before it.
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] also validates the references
between the items.
[`add_or_skip_memberships`][dsp_vre.vre_permissions.add_or_skip_memberships] looks for the users and the groups on the
server. A missing user or group is a [`NotFound`][dsp_vre.vre_results.NotFound] in the report.

## Reference

::: dsp_vre.vre_results.Problem

::: dsp_vre.vre_results.BadCredentials

::: dsp_vre.vre_results.InvalidInput

::: dsp_vre.vre_results.AlreadyExists

::: dsp_vre.vre_results.NotFound

::: dsp_vre.vre_results.MissingRight

::: dsp_vre.vre_results.RequiredRole

::: dsp_vre.vre_results.Rejected

::: dsp_vre.vre_results.UserMismatch

::: dsp_vre.vre_results.VisibilityMismatch

::: dsp_vre.vre_results.Conflict

::: dsp_vre.vre_results.NotAttempted

::: dsp_vre.vre_results.OutcomeUnknown

::: dsp_vre.vre_results.Stopped

::: dsp_vre.vre_results.ProblemDetails

::: dsp_vre.vre_results.sort_problems

::: dsp_vre.vre_results.BadCredentials

::: dsp_vre.vre_results.ServerUnreachable

::: dsp_vre.vre_results.RejectedByServer

::: dsp_vre.vre_results.OperationNotAllowed

::: dsp_vre.vre_results.UnsupportedByServer

::: dsp_vre.vre_results.ProjectNotFound

::: dsp_vre.vre_results.NotSupportedYet

::: dsp_vre.vre_results.CircularInheritance

::: dsp_vre.vre_results.DuplicateName

::: dsp_vre.vre_results.UnresolvedReference

::: dsp_vre.vre_results.MissingLanguage

::: dsp_vre.vre_results.EmptyText

::: dsp_vre.vre_results.InvalidFormat

::: dsp_vre.vre_results.EmptyValue

::: dsp_vre.vre_results.MissingValue

::: dsp_vre.vre_results.InvalidShortcode

::: dsp_vre.vre_results.DataLicenseNotCreativeCommons

::: dsp_vre.vre_results.InvalidRestrictedView

::: dsp_vre.vre_results.FileVisibilityOnPrivateClass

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

::: dsp_vre.vre_results.PermissionSetting

::: dsp_vre.vre_results.PermissionSettingsContext

::: dsp_vre.vre_results.UserContext

::: dsp_vre.vre_results.GroupContext

::: dsp_vre.vre_results.MembershipContext

::: dsp_vre.vre_results.ProjectAdminContext

::: dsp_vre.vre_results.GroupMembershipContext

::: dsp_vre.vre_results.DataModelContext

::: dsp_vre.vre_results.CardinalityContext

::: dsp_vre.vre_results.VisibilityContext

::: dsp_vre.vre_results.FileVisibilityContext

::: dsp_vre.vre_results.ControlledVocabularyContext

::: dsp_vre.vre_results.NodeContext
