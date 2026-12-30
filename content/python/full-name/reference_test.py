import pytest
from solution import full_name


def test_case_0():
    assert full_name("Ada", "Byron") == "Ada Byron"


def test_case_1():
    assert full_name("  Ada", "Byron") == "Ada Byron"


def test_case_2():
    assert full_name("Ada ", "Byron") == "Ada Byron"


def test_case_3():
    assert full_name("Ada", "Byron  ") == "Ada Byron"


def test_case_4():
    assert full_name("Ada", "  Byron") == "Ada Byron"
