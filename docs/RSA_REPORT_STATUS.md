# RSA Report Migration Status

| Report | Status | Notes |
|---|---|---|
| Report0000 | verified | dummy test query, compatible | testsheet (dev only) (rows=10, qt=0) |
| Report0188 | verified | local assets has no toezichtgroep column | Toezichtsgroep EMT_VHS bevat geen assets (Legacy) (rows=5, qt=0.15) | verified identical vs remote (6 rows)
| Report0212 | data-stale | Assets met DA- in diens naampad (rows=647, qt=0.17) |
| Report0187 | data-stale | local assets has no toezichtgroep column | Toezichtsgroepen bevatten geen Legacy-assets: AWV_EW_AN; AWV_EW_VB; AWV_EW_OW; AWV_EW_WV; AWV_EW_LB (rows=172, qt=0.2) | count matches remote (172) but 1 row uuid/name differs (WO0030/BAFG, AWV_EW_OV): data difference, not query error
| Report0114 | data-stale | commentaar→notitie; identiteiten join→tz jsonb for toezichter | EAN Nummer niet als commentaar gedocumenteerd (rows=35, qt=0.28) | row count differs remote 35 vs local 39; comment content differences (data-stale)
| Report0143 | data-stale | commentaar→notitie alias | Boom zonder naam (rows=29434, qt=0.29) | comment field content differs on ~6 rows (data-stale)
| Report0190 | verified | commentaar→notitie; toezichter/toezichtgroep/schadebeheerder via tz jsonb | Toezichtsgroep en Schadebeheerder zijn tegengesteld (Legacy) (rows=468, qt=0.29) | verified identical vs remote (468 rows)
| Report0030 | data-stale | geometrie assetuuid→asset_uuid, wkt_string→wkt, geometry→geom | Netwerkelementen hebben een (afgeleide) locatie (rows=52, qt=0.3) | 1 row differs (geometry null asset not in local) - data-stale
| Report0196 | verified | geometrie assetuuid→asset_uuid, geometry→geom; betrokkenerelaties bronassetuuid→bron_asset_uuid, doeluuid→doel_agent_uuid; commentaar→notitie | Lichtmast heeft een locatie (rows=16, qt=0.34) | verified identical vs remote (16 rows)
| Report0177 | data-stale | no column changes needed (uuid,naam,actief,toestand) | Actieve assets met toestand verwijderd (zichtbaar in Elisa-Infra) (rows=4856, qt=0.37) | data differs: 99 remote-only (with names), 111 local-only (names empty); data-stale
| Report0189 | data-stale | betrokkenerelaties doeluuid→doel_agent_uuid, bronuuid→bron_asset_uuid | Agent EMT_VHS (rol=toezichtsgroep) bevat geen assets (OTL) (rows=306, qt=0.38) | 5 remote-only rows (data-stale)
| Report0180 | data-stale | attribuutwaarden→assets.attributes jsonb (Controller_serienummer) | SegmentControllers hun serienummer volgt een bepaalde regex validatie (rows=69, qt=0.52) | 1 extra local row (data-stale)
| Report0197 | data-stale | commentaar→notitie; toezichter→tz jsonb→identiteiten join | Asset (Legacy) heeft een inactieve toezichter (rows=7, qt=0.52) | 7 remote vs 54 local rows (data-stale)
| Report0169 | data-stale | geometrie assetuuid→asset_uuid, geometry→geom; SRID 3812 | Seinbruggen zijn 90 graden geöriënteerd (rows=10, qt=0.54) | 10 remote vs 2 local (data-stale)
| Report0175 | data-stale | attribuutwaarden→assets.attributes jsonb; assetrelaties bronuuid→bron_asset_uuid, doeluuid→doel_asset_uuid, relatietype→relatietype_uuid | SegmentControllers (SegC (OTL) - [HoortBij] - SegC (LGC)) hebben identieke serienummers. (rows=1251, qt=0.6) | 1253 vs 1252 (data-stale)
| Report0198 | data-stale | betrokkenerelaties bronassetuuid→bron_asset_uuid, doeluuid→doel_agent_uuid; commentaar→notitie | Asset (OTL) heeft een inactieve toezichter (rows=522, qt=0.63) | 777 vs 500 rows (data-stale)
| Report0200 | data-stale | betrokkenerelaties bronassetuuid→bron_asset_uuid, doeluuid→doel_agent_uuid | Assets hebben foutieve toezichters (rows=2605, qt=0.65) | 2606 vs 2603 rows (data-stale)
| Report0043 | data-stale | schema-compatible (a.uuid, a_t.uri, a.toestand, a.actief) | Instanties van deprecated classes (rows=4, qt=0.71) | row count differs remote 10417 vs local 10416 (data-stale)
| Report0138 | data-stale | assetrelaties bronuuid→bron_asset_uuid, doeluuid→doel_asset_uuid, relatietype→relatietype_uuid; betrokkenerelaties bronassetuuid→bron_asset_uuid, doeluuid→doel_agent_uuid; toezichter/toezichtgroep via tz jsonb + toezichtgroepen join | Bijhorende assets hebben een verschillende toezichtshouder (assettype = Voedingskabel) (rows=34, qt=0.78) | same UUIDs but toezichter naam differs (empty string vs NULL): data-stale
| Report0201 | data-stale | created regex table + triggers in new DB; query uses a.naam, a.uuid, a.assettype, a.actief, at.uuid, at.naam, at.uri | Naamgeving overzicht (rows=3, qt=0.86) | counts differ: Wegkantkast 14285 vs 14282, Laagspanningsbord 10417 vs 10416, HSCabine 618 vs 609 (data-stale)
| Report0113 | verified | geometrie assetuuid→asset_uuid, geometry→geom; commentaar→notitie | Dubbele geometrie - Galgpaal (rows=120, qt=0.87) | verified identical vs remote (120 rows)
| Report0170 | verified | naampad_parent ambiguity fix (a.*→explicit columns) | Actieve assets hebben een inactieve parent-asset (rows=505, qt=0.89) | verified identical vs remote (505 rows)
| Report0139 | data-stale | same as Report0138 (beschermbuis assettype) | Bijhorende assets hebben een verschillende toezichtshouder (assettype = Beschermbuis) (rows=12213, qt=0.91) | 12214 rows, toezichter naam differs (data-stale)
| Report0031 | rewritten | Netwerkelementen met gebruik 'L2-switch' hebben een hoortbij relatie naar installatie L2AccesStructuur (rows=366, qt=0.96) |
| Report0142 | rewritten | Dubbele Aanvullende Geometrie (rows=1004, qt=0.99) |
| Report0069 | todo | [EM-Infra] [ontbrekende gegevens] installaties EW Limburg (rows=2, qt=1.1) |
| Report0071 | todo | [EM-Infra] [ontbrekende gegevens] installaties EW Vlaams-Brabant (rows=39, qt=1.17) |
| Report0070 | todo | [EM-Infra] [ontbrekende gegevens] installaties EW Oost-Vlaanderen (rows=88, qt=1.18) |
| Report0183 | rewritten | Teletransmissieverbinding (TT) ODF met meerdere HoortBij-relaties naar een KabelnetToegang (rows=5, qt=1.23) |
| Report0068 | todo | [EM-Infra] [ontbrekende gegevens] installaties EW Antwerpen (rows=391, qt=1.28) |
| Report0220 | rewritten | EAN-nummer ontbreekt (assettypes: DNBLaagspanning en DNBHoogspanning) (rows=1021, qt=1.34) |
| Report0219 | rewritten | Identieke (niet-unieke) EAN-nummers bij meerdere assets (assettypes: DNBLaagspanning en DNBHoogspanning) (rows=1130, qt=1.4) |
| Report0141 | rewritten | Bijhorende assets hebben een verschillende toezichtshouder (assettype = overige) (rows=3203, qt=1.42) |
| Report0167 | todo | Ontbrekende gegevens installaties V&W-WW (rows=105, qt=1.48) |
| Report0066 | todo | [EM-Infra] [ontbrekende gegevens] installaties BMI (rows=727, qt=1.49) |
| Report0171 | todo | Assets conform naamconventies OTL EW-Infrastructuur (rows=330571, qt=1.49) |
| Report0164 | todo | Ontbrekende gegevens installaties V&W-WL (rows=88, qt=1.51) |
| Report0109 | rewritten | Geometrie is geldig: geen opeenvolgende punten (rows=1435, qt=1.53) |
| Report0161 | todo | Ontbrekende gegevens installaties BMI (rows=126, qt=1.55) |
| Report0163 | todo | Ontbrekende gegevens installaties V&W-WA (rows=553, qt=1.55) |
| Report0166 | todo | Ontbrekende gegevens installaties V&W-WVB (rows=125, qt=1.57) |
| Report0159 | todo | Ontbrekende gegevens installaties VMHS (rows=1, qt=1.58) |
| Report0165 | todo | Ontbrekende gegevens installaties V&W-WO (rows=337, qt=1.58) |
| Report0199 | rewritten | Seinbrug is een punt (rows=292, qt=1.59) |
| Report0182 | todo | Teletransmissieverbinding (TT) ODF zonder enige HoortBij-relatie naar een KabelnetToegang (rows=58, qt=1.66) |
| Report0185 | rewritten | IP Netwerkelementen hebben dezelfde locatie als hun Bijhorende legacy object van type IP (rows=52, qt=1.66) |
| Report0162 | todo | Ontbrekende gegevens installaties TOV (rows=783, qt=1.71) |
| Report0160 | todo | Ontbrekende gegevens installaties Telematica (rows=300, qt=1.74) |
| Report0192 | rewritten | Overzicht van het aantal Bezoekt-relaties per bron- en doelassettype (rows=20, qt=1.85) |
| Report0065 | todo | [EM-Infra] [ontbrekende gegevens] installaties VMHS (rows=9, qt=2.09) |
| Report0174 | already-compatible | Assets van bepaalde assettypes hebben een unieke naam (rows=25295, qt=2.18) |
| Report0211 | rewritten | Dubbele niet-gerichte relatie tussen assets (rows=284, qt=2.22) |
| Report0064 | todo | [EM-Infra] [ontbrekende gegevens] installaties Telematica (rows=979, qt=2.26) |
| Report0067 | todo | [EM-Infra] [ontbrekende gegevens] installaties TOV (rows=2837, qt=2.26) |
| Report0072 | todo | [EM-Infra] [ontbrekende gegevens] installaties EW West-Vlaanderen (rows=561, qt=2.5) |
| Report0168 | todo | Ontbrekende gegevens installaties EW Overige (rows=1127, qt=2.73) |
| Report0120 | todo | Niet-verweven OTL-assets hebben alsnog een naampad. (rows=147100, qt=3.71) |
| Report0122 | todo | Netwerkpoorten hebben een naam (rows=604, qt=4.5) |
| Report0073 | todo | [EM-Infra] [ontbrekende gegevens] installaties Overige (rows=17128, qt=4.51) |
| Report0157 | todo | Assets zonder geometrie gelinkt aan TV-Proximus Trafiroad (dossier: HVV.089; bestek: 2017-R3-043) (rows=2541, qt=5.12) |
| Report0181 | todo | Wetenschappelijke notaties komen niet voor (rows=8, qt=5.9) |
| Report0044 | todo | Ingevulde deprecated attributen (rows=42503, qt=6.03) |
| Report0156 | todo | Assets met dubbele Betrokkene-relatie naar dezelfe rol (rows=27292, qt=6.23) |
| Report0057 | todo | Er zijn geen attributen met de waarde -99999.99 (indicatie voor lege waarde). (rows=1, qt=6.32) |
| Report0110 | todo | Geometrie is geldig: Open Geospatial Consortium standaard (rows=957, qt=6.51) |
| Report0148 | todo | Dubbele bomen (Antwerpen) (rows=10, qt=7.03) |
| Report0147 | todo | Dubbele bomen (Vlaams-Brabant) (rows=134, qt=9.67) |
| Report0047 | todo | Wanneer een BitumineuzeLaag geometrisch op een Onderbouw ligt, dan zijn deze assets verbonden door een LigtOp relatie van BitumineuzeLaag naar Onderbouw. (rows=3439, qt=10.8) |
| Report0048 | todo | BitumineuzeLaag heeft steeds een LigtOp relatie naar een Onderbouw. Wanneer niet aan deze voorwaarde voldaan is, geeft dit rapport een aantal suggesties voor Onderbouwen adhv de geometrie. (rows=1565, qt=12.65) |
| Report0062 | todo | Failover assets (rows=24822, qt=13.36) |
| Report0039 | todo | LED rapport Yanick Lathuy (rows=105696, qt=15.46) |
| Report0149 | todo | Dubbele bomen (Limburg) (rows=13554, qt=19.5) |
| Report0146 | todo | Dubbele bomen (Oost-Vlaanderen) (rows=1350, qt=22.31) |
| Report0145 | todo | Dubbele bomen (West-Vlaanderen) (rows=1758, qt=30.12) |
| Report0152 | todo | Dubbele Straatkolken (Vlaams-Brabant) (rows=260, qt=38.85) |
| Report0154 | todo | Dubbele Straatkolken (Limburg) (rows=726, qt=49.27) |
| Report0150 | todo | Dubbele Straatkolken (West-Vlaanderen) (rows=196, qt=63.46) |
| Report0123 | todo | Geometrie is geldig: realistische grootte (rows=7, qt=68.11) |
| Report0151 | todo | Dubbele Straatkolken (Oost-Vlaanderen) (rows=692, qt=80.08) |
| Report0153 | todo | Dubbele Straatkolken (Antwerpen) (rows=686, qt=84.62) |
| Report0104 | todo | Dubbele EAN nummers over legacy en OTL assets (rows=559, qt=None) |
| Report0134 | todo | Overlappende gebouwen (rows=120, qt=None) |
| Report0158 | todo | EAN-opzoeklijst (rows=5368, qt=None) |
