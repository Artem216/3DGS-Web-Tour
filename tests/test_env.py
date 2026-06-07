from gaussian_tour.env import EnvCheck, format_env_report, required_failures


def test_required_failures_only_required() -> None:
    checks = [
        EnvCheck("ffmpeg", True, "/usr/bin/ffmpeg"),
        EnvCheck("gsplat", False, "missing", required=False),
        EnvCheck("colmap", False, "missing", required=True),
    ]

    assert [check.name for check in required_failures(checks)] == ["colmap"]
    report = format_env_report(checks)
    assert "ffmpeg" in report
    assert "MISSING" in report
