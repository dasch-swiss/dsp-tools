import pytest

from dsp_tools.commands.create.models.create_problems import CollectedProblems
from dsp_tools.commands.create.models.create_problems import InputProblemType
from dsp_tools.commands.create.models.parsed_ontology import ParsedClass
from dsp_tools.commands.create.models.parsed_project import DefaultPermissions
from dsp_tools.commands.create.models.parsed_project import GlobalLimitedViewPermission
from dsp_tools.commands.create.models.parsed_project import LimitedViewClasses
from dsp_tools.commands.create.models.parsed_project import LimitedViewPermissionsSelection
from dsp_tools.commands.create.models.parsed_project import ParsedPermissions
from dsp_tools.commands.create.project_validate import _check_for_invalid_default_permissions_overrule
from dsp_tools.commands.create.project_validate import _get_limited_view_classes
from dsp_tools.commands.create.project_validate import _get_private_file_values
from dsp_tools.utils.rdf_constants import KNORA_API_PREFIX
from test.unittests.commands.create.constants import ONTO_IRI
from test.unittests.commands.create.constants import ONTO_NAMESPACE_STR

KNORA_STILL_IMAGE = f"{KNORA_API_PREFIX}StillImageRepresentation"
KNORA_MOVING_IMAGE = f"{KNORA_API_PREFIX}MovingImageRepresentation"
KNORA_AUDIO = f"{KNORA_API_PREFIX}AudioRepresentation"

TEST_STILL_IMAGE = f"{ONTO_NAMESPACE_STR}TestStillImage"
TEST_MOVING_IMAGE = f"{ONTO_NAMESPACE_STR}TestMovingImage"
TEST_AUDIO = f"{ONTO_NAMESPACE_STR}TestAudio"
TEST_RESOURCE = f"{ONTO_NAMESPACE_STR}TestResource"
TEST_PROPERTY = f"{ONTO_NAMESPACE_STR}hasName"


@pytest.fixture
def known_props() -> list[str]:
    return [TEST_PROPERTY]


@pytest.fixture
def known_classes() -> list[str]:
    return [TEST_STILL_IMAGE, TEST_MOVING_IMAGE, TEST_AUDIO, TEST_RESOURCE]


@pytest.fixture
def still_image_classes() -> set[str]:
    return {TEST_STILL_IMAGE, f"{ONTO_NAMESPACE_STR}TestStillImage2"}


@pytest.fixture
def moving_image_classes() -> set[str]:
    return {TEST_MOVING_IMAGE}


@pytest.fixture
def audio_classes() -> set[str]:
    return {TEST_AUDIO}


@pytest.fixture
def limited_view_classes(
    still_image_classes: set[str], moving_image_classes: set[str], audio_classes: set[str]
) -> LimitedViewClasses:
    return LimitedViewClasses(
        still_image=still_image_classes,
        moving_image=moving_image_classes,
        audio=audio_classes,
    )


def test_check_overrule_no_overrule_private(
    known_props: list[str], known_classes: list[str], limited_view_classes: LimitedViewClasses
) -> None:
    perm = ParsedPermissions(
        default_permissions=DefaultPermissions.PRIVATE,
        overrule_private=None,
        overrule_limited_view=GlobalLimitedViewPermission.NONE,
    )
    problems, validated = _check_for_invalid_default_permissions_overrule(
        perm, known_props, known_classes, limited_view_classes
    )
    assert problems is None
    assert isinstance(validated, ParsedPermissions)
    assert validated.overrule_limited_view == GlobalLimitedViewPermission.NONE


def test_check_overrule_no_overrule_public(
    known_props: list[str], known_classes: list[str], limited_view_classes: LimitedViewClasses
) -> None:
    perm = ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC,
        overrule_private=None,
        overrule_limited_view=GlobalLimitedViewPermission.NONE,
    )
    problems, validated = _check_for_invalid_default_permissions_overrule(
        perm, known_props, known_classes, limited_view_classes
    )
    assert problems is None
    assert validated.overrule_limited_view == GlobalLimitedViewPermission.NONE


def test_check_overrule_no_limited_view(
    known_props: list[str], known_classes: list[str], limited_view_classes: LimitedViewClasses
) -> None:
    perm = ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC,
        overrule_private=[TEST_RESOURCE],
        overrule_limited_view=GlobalLimitedViewPermission.NONE,
    )
    problems, validated = _check_for_invalid_default_permissions_overrule(
        perm, known_props, known_classes, limited_view_classes
    )
    assert problems is None
    assert validated.overrule_limited_view == GlobalLimitedViewPermission.NONE


def test_check_overrule_limited_view_all(
    known_props: list[str], known_classes: list[str], limited_view_classes: LimitedViewClasses
) -> None:
    perm = ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC,
        overrule_private=None,
        overrule_limited_view=GlobalLimitedViewPermission.ALL,
    )
    problems, validated = _check_for_invalid_default_permissions_overrule(
        perm, known_props, known_classes, limited_view_classes
    )
    assert problems is None
    assert validated.overrule_limited_view == GlobalLimitedViewPermission.ALL


@pytest.mark.parametrize(
    ("iri", "expected_still", "expected_moving", "expected_audio"),
    [
        (TEST_STILL_IMAGE, {TEST_STILL_IMAGE}, set(), set()),
        (TEST_MOVING_IMAGE, set(), {TEST_MOVING_IMAGE}, set()),
        (TEST_AUDIO, set(), set(), {TEST_AUDIO}),
    ],
)
def test_check_overrule_valid_single_media_type(
    known_props: list[str],
    known_classes: list[str],
    limited_view_classes: LimitedViewClasses,
    iri: str,
    expected_still: set[str],
    expected_moving: set[str],
    expected_audio: set[str],
) -> None:
    perm = ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC,
        overrule_private=None,
        overrule_limited_view=LimitedViewPermissionsSelection([iri]),
    )
    problems, validated = _check_for_invalid_default_permissions_overrule(
        perm, known_props, known_classes, limited_view_classes
    )
    assert problems is None
    assert isinstance(validated.overrule_limited_view, LimitedViewClasses)
    assert validated.overrule_limited_view.still_image == expected_still
    assert validated.overrule_limited_view.moving_image == expected_moving
    assert validated.overrule_limited_view.audio == expected_audio


def test_check_overrule_unknown_private(
    known_props: list[str], known_classes: list[str], limited_view_classes: LimitedViewClasses
) -> None:
    perm = ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC,
        overrule_private=[f"{ONTO_NAMESPACE_STR}Unknown"],
        overrule_limited_view=LimitedViewPermissionsSelection([TEST_STILL_IMAGE]),
    )
    problems, _validated = _check_for_invalid_default_permissions_overrule(
        perm, known_props, known_classes, limited_view_classes
    )
    assert isinstance(problems, CollectedProblems)
    assert len(problems.problems) == 1
    assert problems.problems[0].problem == InputProblemType.UNKNOWN_IRI_IN_PERMISSIONS_OVERRULE
    assert problems.problems[0].problematic_object == "onto:Unknown"


def test_check_overrule_unknown_limited_view(
    known_props: list[str], known_classes: list[str], limited_view_classes: LimitedViewClasses
) -> None:
    perm = ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC,
        overrule_private=None,
        overrule_limited_view=LimitedViewPermissionsSelection([f"{ONTO_NAMESPACE_STR}Unknown"]),
    )
    problems, _validated = _check_for_invalid_default_permissions_overrule(
        perm, known_props, known_classes, limited_view_classes
    )
    assert isinstance(problems, CollectedProblems)
    assert len(problems.problems) == 1
    assert problems.problems[0].problem == InputProblemType.UNKNOWN_IRI_IN_PERMISSIONS_OVERRULE
    assert problems.problems[0].problematic_object == "onto:Unknown"


def test_check_overrule_invalid_wrong_superclass(
    known_props: list[str], known_classes: list[str], limited_view_classes: LimitedViewClasses
) -> None:
    perm = ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC,
        overrule_private=None,
        overrule_limited_view=LimitedViewPermissionsSelection([TEST_RESOURCE]),
    )
    problems, _validated = _check_for_invalid_default_permissions_overrule(
        perm, known_props, known_classes, limited_view_classes
    )
    assert isinstance(problems, CollectedProblems)
    assert len(problems.problems) == 1
    assert problems.problems[0].problem == InputProblemType.INVALID_LIMITED_VIEW_PERMISSIONS_OVERRULE
    assert problems.problems[0].problematic_object == "onto:TestResource"


class TestGetLimitedViewClasses:
    def test_no_limited_view_classes(self) -> None:
        classes = [
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}TextResource",
                labels={"en": "Text"},
                comments={},
                supers=[f"{KNORA_API_PREFIX}Resource"],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}PDFResource",
                labels={"en": "PDF"},
                comments={},
                supers=[f"{KNORA_API_PREFIX}DocumentRepresentation"],
                onto_iri=ONTO_IRI,
            ),
        ]
        result = _get_limited_view_classes(classes)
        assert result.still_image == set()
        assert result.moving_image == set()
        assert result.audio == set()

    @pytest.mark.parametrize(
        ("knora_parent", "expected_still", "expected_moving", "expected_audio"),
        [
            (
                KNORA_STILL_IMAGE,
                {f"{ONTO_NAMESPACE_STR}Photo", f"{ONTO_NAMESPACE_STR}Painting"},
                set(),
                set(),
            ),
            (KNORA_MOVING_IMAGE, set(), {f"{ONTO_NAMESPACE_STR}Video"}, set()),
            (KNORA_AUDIO, set(), set(), {f"{ONTO_NAMESPACE_STR}Recording"}),
        ],
    )
    def test_direct_inheritance(
        self,
        knora_parent: str,
        expected_still: set[str],
        expected_moving: set[str],
        expected_audio: set[str],
    ) -> None:
        name_map = {
            KNORA_STILL_IMAGE: [f"{ONTO_NAMESPACE_STR}Photo", f"{ONTO_NAMESPACE_STR}Painting"],
            KNORA_MOVING_IMAGE: [f"{ONTO_NAMESPACE_STR}Video"],
            KNORA_AUDIO: [f"{ONTO_NAMESPACE_STR}Recording"],
        }
        classes = [
            ParsedClass(name=n, labels={"en": n}, comments={}, supers=[knora_parent], onto_iri=ONTO_IRI)
            for n in name_map[knora_parent]
        ]
        result = _get_limited_view_classes(classes)
        assert result.still_image == expected_still
        assert result.moving_image == expected_moving
        assert result.audio == expected_audio

    @pytest.mark.parametrize(
        ("knora_parent", "expected_still", "expected_moving", "expected_audio"),
        [
            (
                KNORA_STILL_IMAGE,
                {f"{ONTO_NAMESPACE_STR}Level1", f"{ONTO_NAMESPACE_STR}Level2"},
                set(),
                set(),
            ),
            (
                KNORA_MOVING_IMAGE,
                set(),
                {f"{ONTO_NAMESPACE_STR}Level1", f"{ONTO_NAMESPACE_STR}Level2"},
                set(),
            ),
            (
                KNORA_AUDIO,
                set(),
                set(),
                {f"{ONTO_NAMESPACE_STR}Level1", f"{ONTO_NAMESPACE_STR}Level2"},
            ),
        ],
    )
    def test_deep_inheritance(
        self,
        knora_parent: str,
        expected_still: set[str],
        expected_moving: set[str],
        expected_audio: set[str],
    ) -> None:
        classes = [
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Level1",
                labels={"en": "L1"},
                comments={},
                supers=[knora_parent],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Level2",
                labels={"en": "L2"},
                comments={},
                supers=[f"{ONTO_NAMESPACE_STR}Level1"],
                onto_iri=ONTO_IRI,
            ),
        ]
        result = _get_limited_view_classes(classes)
        assert result.still_image == expected_still
        assert result.moving_image == expected_moving
        assert result.audio == expected_audio

    def test_complex_multi_branch_hierarchy(self) -> None:
        classes = [
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Photo",
                labels={"en": "Photo"},
                comments={},
                supers=[KNORA_STILL_IMAGE],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Painting",
                labels={"en": "Painting"},
                comments={},
                supers=[KNORA_STILL_IMAGE],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}DigitalPhoto",
                labels={"en": "Digital"},
                comments={},
                supers=[f"{ONTO_NAMESPACE_STR}Photo"],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}FilmPhoto",
                labels={"en": "Film"},
                comments={},
                supers=[f"{ONTO_NAMESPACE_STR}Photo"],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}OilPainting",
                labels={"en": "Oil"},
                comments={},
                supers=[f"{ONTO_NAMESPACE_STR}Painting"],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Watercolor",
                labels={"en": "Water"},
                comments={},
                supers=[f"{ONTO_NAMESPACE_STR}Painting"],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}HDRPhoto",
                labels={"en": "HDR"},
                comments={},
                supers=[f"{ONTO_NAMESPACE_STR}DigitalPhoto"],
                onto_iri=ONTO_IRI,
            ),
        ]
        result = _get_limited_view_classes(classes)
        assert result.still_image == {
            f"{ONTO_NAMESPACE_STR}Photo",
            f"{ONTO_NAMESPACE_STR}Painting",
            f"{ONTO_NAMESPACE_STR}DigitalPhoto",
            f"{ONTO_NAMESPACE_STR}FilmPhoto",
            f"{ONTO_NAMESPACE_STR}OilPainting",
            f"{ONTO_NAMESPACE_STR}Watercolor",
            f"{ONTO_NAMESPACE_STR}HDRPhoto",
        }
        assert result.moving_image == set()
        assert result.audio == set()

    def test_mixed_representation_types(self) -> None:
        classes = [
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Photo",
                labels={"en": "Photo"},
                comments={},
                supers=[KNORA_STILL_IMAGE],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}DigitalPhoto",
                labels={"en": "Digital"},
                comments={},
                supers=[f"{ONTO_NAMESPACE_STR}Photo"],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Video",
                labels={"en": "Video"},
                comments={},
                supers=[KNORA_MOVING_IMAGE],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Recording",
                labels={"en": "Recording"},
                comments={},
                supers=[KNORA_AUDIO],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}PDF",
                labels={"en": "PDF"},
                comments={},
                supers=[f"{KNORA_API_PREFIX}DocumentRepresentation"],
                onto_iri=ONTO_IRI,
            ),
            ParsedClass(
                name=f"{ONTO_NAMESPACE_STR}Text",
                labels={"en": "Text"},
                comments={},
                supers=[f"{KNORA_API_PREFIX}Resource"],
                onto_iri=ONTO_IRI,
            ),
        ]
        result = _get_limited_view_classes(classes)
        assert result.still_image == {f"{ONTO_NAMESPACE_STR}Photo", f"{ONTO_NAMESPACE_STR}DigitalPhoto"}
        assert result.moving_image == {f"{ONTO_NAMESPACE_STR}Video"}
        assert result.audio == {f"{ONTO_NAMESPACE_STR}Recording"}


class TestGetPrivateFileValues:
    @staticmethod
    def _cls(name: str, supers: list[str]) -> ParsedClass:
        return ParsedClass(
            name=f"{ONTO_NAMESPACE_STR}{name}", labels={"en": name}, comments={}, supers=supers, onto_iri=ONTO_IRI
        )

    @staticmethod
    def _permissions(default: DefaultPermissions, private: list[str] | None) -> ParsedPermissions:
        return ParsedPermissions(
            default_permissions=default,
            overrule_private=private,
            overrule_limited_view=GlobalLimitedViewPermission.NONE,
        )

    @pytest.mark.parametrize(
        ("knora_class", "file_value"),
        [
            ("StillImageRepresentation", "hasStillImageFileValue"),
            ("MovingImageRepresentation", "hasMovingImageFileValue"),
            ("AudioRepresentation", "hasAudioFileValue"),
            ("DocumentRepresentation", "hasDocumentFileValue"),
            ("TextRepresentation", "hasTextFileValue"),
            ("ArchiveRepresentation", "hasArchiveFileValue"),
        ],
    )
    def test_each_kind_of_file_through_a_super_class(self, knora_class: str, file_value: str) -> None:
        classes = [
            self._cls("Parent", [f"{KNORA_API_PREFIX}{knora_class}"]),
            self._cls("Child", [f"{ONTO_NAMESPACE_STR}Parent"]),
        ]
        permissions = self._permissions(DefaultPermissions.PUBLIC, [f"{ONTO_NAMESPACE_STR}Child"])
        assert _get_private_file_values(permissions, classes) == {
            f"{ONTO_NAMESPACE_STR}Child": f"{KNORA_API_PREFIX}{file_value}"
        }

    def test_a_private_class_without_a_file_and_a_private_property(self) -> None:
        classes = [self._cls("Book", [f"{KNORA_API_PREFIX}Resource"])]
        permissions = self._permissions(DefaultPermissions.PUBLIC, [f"{ONTO_NAMESPACE_STR}Book", TEST_PROPERTY])
        assert _get_private_file_values(permissions, classes) == {}

    def test_a_private_project_needs_no_overrule(self) -> None:
        classes = [self._cls("Photo", [KNORA_STILL_IMAGE])]
        permissions = self._permissions(DefaultPermissions.PRIVATE, [f"{ONTO_NAMESPACE_STR}Photo"])
        assert _get_private_file_values(permissions, classes) == {}
