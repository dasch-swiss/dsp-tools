def clean_and_turn_input_list_into_string_list(input_list: list[str]) -> list[str]:
    return [found for x in input_list if (found := str(x).strip())]
