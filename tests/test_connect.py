import stat

from portal import connect


def test_saved_settings_are_private(tmp_path):
    path = tmp_path / ".env"
    path.write_text("old")
    path.chmod(0o644)
    connect.save(path, "https://x.my.salesforce.com", "key", "secret")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert "PORTAL_BACKEND=salesforce" in path.read_text()
    assert "old" not in path.read_text()


def test_a_failed_sign_in_saves_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(connect, "ENV", tmp_path / ".env")
    monkeypatch.setattr("builtins.input", lambda _: "https://x.my.salesforce.com")
    monkeypatch.setattr(connect, "getpass", lambda _: "wrong")

    def refuse(self):
        raise connect.BackendUnavailable("Could not sign in to Salesforce.")

    monkeypatch.setattr(connect.SalesforceBackend, "_log_in", refuse)
    try:
        connect.main()
    except SystemExit as exc:
        assert "Nothing saved" in str(exc)
        assert "wrong" not in str(exc)
    assert not (tmp_path / ".env").exists()
