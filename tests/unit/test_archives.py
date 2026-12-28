import zipfile

import pytest

from monetization.acquire import extract_archive
from monetization.runtime import Blocked


def test_zip_integrity_and_no_overwrite(tmp_path):
    archive = tmp_path / "official-name-test.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("transactions.csv", "TEST ONLY")
    destination = tmp_path / "out"
    assert extract_archive(archive, destination)["status"] == "extracted"
    assert (destination / "transactions.csv").read_text(encoding="utf-8") == "TEST ONLY"
    with pytest.raises(Blocked, match="overwrite"):
        extract_archive(archive, destination)


@pytest.mark.parametrize("name", ["../transactions.csv", "/transactions.csv", "user_logs.csv"])
def test_archive_traversal_allowlist(tmp_path, name):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(name, "TEST ONLY")
    with pytest.raises(Blocked):
        extract_archive(archive, tmp_path / "out")


def test_symlink_rejected(tmp_path):
    archive = tmp_path / "link.zip"
    with zipfile.ZipFile(archive, "w") as z:
        i = zipfile.ZipInfo("transactions.csv")
        i.create_system = 3
        i.external_attr = 0o120777 << 16
        z.writestr(i, "other")
    with pytest.raises(Blocked, match="symlink"):
        extract_archive(archive, tmp_path / "out")
