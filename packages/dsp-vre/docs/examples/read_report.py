from dsp_vre import vre_data_model
from dsp_vre import vre_session


def write_classes(
    session: vre_session.Session,
    shortcode: str,
    properties: list[vre_data_model.Property],
    classes: list[vre_data_model.ResourceClass],
) -> None:
    """Write the classes with their properties, and print the entries of each class that is not complete."""
    result = vre_data_model.create_or_skip_data_model(session, shortcode, properties=properties, classes=classes)
    report = result.expect_report()
    for cls in classes:
        if not report.is_complete(cls.name):
            for entry in report.of(cls.name).entries:
                print(entry.to_string())
    for failure in report.failures:
        print(failure.outcome.problem.to_string())
