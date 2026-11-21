from hlrd_safe.cli import build_parser


def test_expected_commands_exist():
    parser = build_parser()
    subparsers = next(
        action for action in parser._actions
        if getattr(action, "dest", None) == "command"
    )
    assert set(subparsers.choices) == {
        "doctor", "show-results", "verify-evidence", "reproduce-results"
    }
