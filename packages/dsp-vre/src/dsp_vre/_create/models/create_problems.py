from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


@dataclass
class CollectedProblems:
    header: str
    problems: list[CreateProblem]


@dataclass
class UserInformation:
    focus_object: str
    msg: UserInformationMessage


class UserInformationMessage(StrEnum):
    LIST_EXISTS_ON_SERVER = "The list already exists on the server, therefore it is skipped entirely."


@dataclass
class CreateProblem:
    problematic_object: str
    problem: ProblemType | str


@dataclass
class UploadProblem(CreateProblem):
    problem: UploadProblemType | str


class ProblemType(StrEnum): ...


class UploadProblemType(ProblemType):
    # Groups
    GROUP_COULD_NOT_BE_CREATED = "The group could not be created."
    # Lists
    LIST_COULD_NOT_BE_CREATED = "The list could not be created on the server."
    LIST_NODE_COULD_NOT_BE_CREATED = "The list node could not be created on the server."
    # Ontology
    CARDINALITY_COULD_NOT_BE_ADDED = "The cardinality could not be added."
    CARDINALITY_WITH_WRONG_SUBJECT_CONSTRAINT = (
        "The cardinality could not be added to this class, because this property specifies another subject constraint."
    )
    CARDINALITY_PROPERTY_NOT_FOUND = "The referenced property does not exist on the server."
    PROPERTY_COULD_NOT_BE_CREATED = "The property could not be created."
    PROPERTY_LIST_NOT_FOUND = "The property cannot be created, because the list it references does not exist."
    PROPERTY_SUPER_FAILED = "The property cannot be created, because its super-property was not created."
    PROPERTY_REFERENCES_FAILED_CLASS = "The property cannot be created, because a class it references was not created."
    CLASS_COULD_NOT_BE_CREATED = "The class could not be created."
    CLASS_SUPER_FAILED = "The class cannot be created, because its super-class was not created."
    ONTOLOGY_COULD_NOT_BE_CREATED = "The ontology cannot be created."
