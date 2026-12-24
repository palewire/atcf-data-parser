"""Test the command-line interface."""

from unittest.mock import patch

import pandas as pd
from click.testing import CliRunner

from atcf_data_parser.cli import cli

URL = "https://example.com/aep182023.dat.gz"


def test_get_fixed_width_data():
    """Test that the fixed-width command prints each line of the downloaded file."""
    with patch(
        "atcf_data_parser.cli.get_gzipped_url", return_value="line one\nline two"
    ) as mock:
        result = CliRunner().invoke(cli, ["get-fixed-width-data", URL])
    assert result.exit_code == 0
    assert result.output == "line one\nline two\n"
    mock.assert_called_once_with(URL)


def test_get_comma_delimited_data():
    """Test that the comma-delimited command prints the dataframe as CSV."""
    df = pd.DataFrame({"BASIN": ["EP"], "CY": [18]})
    with patch("atcf_data_parser.cli.get_dataframe", return_value=df) as mock:
        result = CliRunner().invoke(cli, ["get-comma-delimited-data", URL])
    assert result.exit_code == 0
    assert result.output.startswith("BASIN,CY\nEP,18\n")
    mock.assert_called_once_with(URL)


def test_missing_argument():
    """Test that a missing URL is reported as a usage error."""
    result = CliRunner().invoke(cli, ["get-fixed-width-data"])
    assert result.exit_code == 2
