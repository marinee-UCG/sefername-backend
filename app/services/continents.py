"""Which continent a port is on, for the continent milestones.

By the port's country (ISO 3166 alpha-2). Countries on two continents are split where it matters at sea:
Turkey's ports in Thrace (the European side of Istanbul, Tekirdag) are Europe, the rest Asia; Russia's
ports east of the Urals (the Pacific coast) are Asia. Egypt is Africa (Suez and Port Said included).
Island states go with the continent their region is counted with: the Caribbean with North America,
the Pacific islands with Oceania.
"""

CONTINENTS = ("europe", "asia", "africa", "north_america", "south_america", "oceania", "antarctica")

_COUNTRIES = {
    "europe": (
        "AD AL AT AX BA BE BG BY CH CY CZ DE DK EE ES FI FO FR GB GG GI GR HR HU IE IM IS IT JE LI LT LU LV "
        "MC MD ME MK MT NL NO PL PT RO RS RU SE SI SJ SK SM UA VA XK"
    ),
    "asia": (
        "AE AF AM AZ BD BH BN BT CC CN CX GE HK ID IL IN IO IQ IR JO JP KG KH KP KR KW KZ LA LB LK MM MN MO "
        "MV MY NP OM PH PK PS QA SA SG SY TH TJ TL TM TR TW UZ VN YE"
    ),
    "africa": (
        "AO BF BI BJ BW CD CF CG CI CM CV DJ DZ EG EH ER ET GA GH GM GN GQ GW KE KM LR LS LY MA MG ML MR MU "
        "MW MZ NA NE NG RE RW SC SD SH SL SN SO SS ST SZ TD TG TN TZ UG YT ZA ZM ZW"
    ),
    "north_america": (
        "AG AI AW BB BL BM BQ BS BZ CA CR CU CW DM DO GD GL GP GT HN HT JM KN KY LC MF MQ MS MX NI PA PM PR "
        "SV SX TC TT US VC VG VI"
    ),
    "south_america": "AR BO BR CL CO EC FK GF GY PE PY SR UY VE",
    "oceania": "AS AU CK FJ FM GU KI MH MP NC NF NR NU NZ PF PG PN PW SB TK TO TV UM VU WF WS",
    "antarctica": "AQ BV GS HM TF",
}
CONTINENT_BY_COUNTRY = {code: continent for continent, codes in _COUNTRIES.items() for code in codes.split()}

# Russia east of this longitude is Asia (the Urals are near 60 E; every Russian port past them is Pacific,
# Chukotka's past the date line too)
RUSSIA_ASIA_FROM_LON = 60.0


def _in_thrace(lat: float, lon: float) -> bool:
    """Turkey's European part around the Sea of Marmara: north of it and west of the Bosphorus."""
    return lat > 40.9 and lon < 28.98


def continent_of(port) -> str | None:
    """The continent key of a port (anything with country_code, lat, lon); None for an unknown country."""
    continent = CONTINENT_BY_COUNTRY.get((port.country_code or "").upper())
    if port.country_code == "TR" and _in_thrace(port.lat, port.lon):
        return "europe"
    if port.country_code == "RU" and (port.lon >= RUSSIA_ASIA_FROM_LON or port.lon < -160):
        return "asia"
    return continent
