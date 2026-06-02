import pytest


class Validator:

    @staticmethod
    def compare(actual: str, expected: str):
        pytest.assume(actual == expected)