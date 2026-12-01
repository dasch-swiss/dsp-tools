from dsp_tools.commands.excel2json.project import _sort_project_dict


def test_sort_project_dict_keeps_hide_data_on_test() -> None:
    unsorted = {
        "users": [],
        "hide_data_on_test": True,
        "default_permissions_overrule": {},
        "default_permissions": "public",
        "shortcode": "0001",
    }
    result = _sort_project_dict(unsorted)
    assert list(result) == [
        "shortcode",
        "default_permissions",
        "default_permissions_overrule",
        "hide_data_on_test",
        "users",
    ]
