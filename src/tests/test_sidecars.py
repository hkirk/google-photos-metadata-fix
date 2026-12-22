import json, os

from src import sidecars


def _write(path, data):
    with open(path, "w") as f:
        json.dump(data, f)


def test_non_string_titles_do_not_crash(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"x")
    _write(tmp_path / "a.jpg.supplemental-metadata.json", {"title": ["a.jpg"]})
    _write(tmp_path / "b.jpg.supplemental-metadata.json", {"title": None})
    _write(tmp_path / "c.json", ["not", "a", "dict"])

    assert sidecars.normalize_sidecars(str(tmp_path)) == 1
    assert sidecars.copy_missing_sidecars(str(tmp_path)) == 0
    assert (tmp_path / "a.jpg.json").exists()


def test_normalize_and_cross_folder_match(tmp_path):
    (tmp_path / "photos").mkdir()
    (tmp_path / "album").mkdir()
    (tmp_path / "photos" / "IMG_1(1).jpg").write_bytes(b"x")
    (tmp_path / "photos" / "IMG_2-edited.jpg").write_bytes(b"x")
    _write(tmp_path / "photos" / "IMG_1.jpg.supplemental-metadata(1).json", {"title": "IMG_1.jpg"})
    _write(tmp_path / "album" / "IMG_2.jpg.supplemental-metadata.json", {"title": "IMG_2.jpg"})

    assert sidecars.normalize_sidecars(str(tmp_path)) == 1
    assert (tmp_path / "photos" / "IMG_1(1).jpg.json").exists()
    assert sidecars.copy_missing_sidecars(str(tmp_path)) == 1
    assert (tmp_path / "photos" / "IMG_2-edited.jpg.json").exists()
