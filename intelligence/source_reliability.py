from schemas.source import SourceAuthority


SOURCE_RELIABILITY = {
    SourceAuthority.MANUFACTURER_TECHNICAL: 0.98,
    SourceAuthority.MANUFACTURER_WEBSITE: 0.94,
    SourceAuthority.OFFICIAL_CATALOG: 0.91,
    SourceAuthority.INTERNAL_DATABASE: 0.86,
    SourceAuthority.SUPPLIER: 0.78,
    SourceAuthority.DISTRIBUTOR: 0.70,
    SourceAuthority.THIRD_PARTY: 0.50,
    SourceAuthority.UNKNOWN: 0.65,
}


def get_source_reliability(authority) -> float:
    try:
        if not isinstance(authority, SourceAuthority):
            authority = SourceAuthority(str(authority))
    except ValueError:
        authority = SourceAuthority.UNKNOWN

    return SOURCE_RELIABILITY.get(authority, 0.65)
