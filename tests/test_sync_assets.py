from arangodbtopostgis.sync_assets import _transform


def test_transform_uses_valid_arango_key_as_asset_uuid() -> None:
    asset_uuid = "c8f05b88-563e-4e51-9a9e-04f5f2c580dd"

    row = _transform({"_key": asset_uuid}, {})

    assert row is not None
    assert row["uuid"] == asset_uuid


def test_transform_skips_asset_with_non_uuid_key(caplog) -> None:
    row = _transform({"_key": "00271208"}, {})

    assert row is None
    assert "Skipping asset with non-UUID Arango _key '00271208'" in caplog.text
