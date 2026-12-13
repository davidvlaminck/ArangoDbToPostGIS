from arangodbtopostgis.sync_assetrelaties import _transform as transform_assetrelatie
from arangodbtopostgis.sync_bestekkoppelingen import _transform as transform_bestekkoppeling
from arangodbtopostgis.sync_betrokkenerelaties import _transform as transform_betrokkenerelatie


def test_assetrelaties_skips_non_uuid_asset_references() -> None:
    row = transform_assetrelatie(
        {
            "_key": "c8f05b88-563e-4e51-9a9e-04f5f2c580dd",
            "_from": "assets/00271208",
            "_to": "assets/5c81d732-70ce-42e5-9d6f-21eb06f092ca",
        },
        ({}, {}),
    )

    assert row is None


def test_bestekkoppelingen_skips_non_uuid_asset_references() -> None:
    row = transform_bestekkoppeling(
        {
            "_key": "edge-key",
            "_from": "assets/00271208",
            "DtcBestekkoppeling_bestekId": {
                "DtcIdentificator_identificator": "a9bfeccc-c381-47a2-9818-805e9a80b212"
            },
            "volgnummer": 1,
        }
    )

    assert row is None


def test_betrokkenerelaties_skips_non_uuid_asset_references() -> None:
    row = transform_betrokkenerelatie(
        {
            "_key": "c8f05b88-563e-4e51-9a9e-04f5f2c580dd",
            "_from": "assets/00271208",
            "_to": "agents/agent-key",
        },
        ({}, {}, {"agent-key": "5c81d732-70ce-42e5-9d6f-21eb06f092ca"}),
    )

    assert row is None
