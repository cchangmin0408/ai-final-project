import csv
import re

import config
import main
import pytest


def test_missing_csv_file_raises_instead_of_returning_empty_rows(tmp_path):
    missing_file = tmp_path / "missing.csv"

    with pytest.raises(FileNotFoundError):
        main.읽기(missing_file)


def test_cleaning_keeps_inclusive_boundaries_and_counts_invalid_values():
    settings = {
        "날짜열": "날짜",
        "분류열": "음식종류",
        "수치열": "금액",
        "최댓값": 80000,
    }
    rows = [
        {"날짜": "2026-03-01", "음식종류": "치킨", "금액": "0"},
        {"날짜": "2026-03-02", "음식종류": "피자", "금액": "80000"},
        {"날짜": "2026-03-03", "음식종류": "한식", "금액": ""},
        {"날짜": "2026-03-04", "음식종류": "중식", "금액": "모름"},
        {"날짜": "2026-03-05", "음식종류": "분식", "금액": "-1"},
        {"날짜": "2026-03-06", "음식종류": "분식", "금액": "80001"},
    ]

    kept, discarded = main.정제(rows, settings)

    assert kept == [
        ("2026-03-01", "치킨", 0),
        ("2026-03-02", "피자", 80000),
    ]
    assert discarded == {
        "수치가 비어 있음": 1,
        "숫자가 아님": 1,
        "범위 밖": 2,
    }


def test_summary_counts_duplicate_rows_as_separate_orders(capsys):
    rows = [
        ("2026-03-01", "분식", 100),
        ("2026-03-01", "분식", 100),
        ("2026-03-02", "치킨", 50),
    ]

    main.분석하고_출력하기(rows, config.설정())

    output = capsys.readouterr().out
    assert re.search(r"분식\s+200 원", output)
    assert re.search(r"분식\s+2 건", output)
    assert re.search(r"분식\s+100 원", output)
    assert "전체 평균: 83.3 원" in output


def test_main_analyzes_the_selected_delivery_order_csv(capsys):
    main.main()

    output = capsys.readouterr().out
    assert "읽은 행 수: 105" in output
    assert "분석할 행 수: 101" in output
    assert "수치가 비어 있음 4" in output
    assert "숫자가 아님 0" in output
    assert "범위 밖 0" in output
    assert re.search(r"중식\s+780,506 원", output)
    assert "80,000 원" in output
    assert "전체 평균: 28296.4 원" in output


def test_export_writes_sorted_csv_summary_and_handles_empty_data(tmp_path):
    rows = [
        ("2026-03-01", "분식", 100),
        ("2026-03-02", "치킨", 50),
        ("2026-03-03", "분식", 100),
    ]
    output_path = tmp_path / "summary.csv"

    main.내보내기(rows, config.설정(), output_path)

    with output_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        summary = list(reader)

    assert reader.fieldnames == ["분류", "합계", "건수", "최댓값"]
    assert summary == [
        {"분류": "분식", "합계": "200", "건수": "2", "최댓값": "100"},
        {"분류": "치킨", "합계": "50", "건수": "1", "최댓값": "50"},
    ]

    empty_path = tmp_path / "empty.csv"
    main.내보내기([], config.설정(), empty_path)
    with empty_path.open(encoding="utf-8-sig", newline="") as stream:
        empty_reader = csv.DictReader(stream)
        assert empty_reader.fieldnames == ["분류", "합계", "건수", "최댓값"]
        assert list(empty_reader) == []
