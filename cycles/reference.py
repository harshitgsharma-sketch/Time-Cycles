"""Static reference dates used across areas. Sources noted per list."""

# NBER US business cycle peaks and troughs (year-month), from the NBER chronology.
NBER = [
    ("1857-06", "1858-12"), ("1860-10", "1861-06"), ("1865-04", "1867-12"), ("1869-06", "1870-12"),
    ("1873-10", "1879-03"), ("1882-03", "1885-05"), ("1887-03", "1888-04"), ("1890-07", "1891-05"),
    ("1893-01", "1894-06"), ("1895-12", "1897-06"), ("1899-06", "1900-12"), ("1902-09", "1904-08"),
    ("1907-05", "1908-06"), ("1910-01", "1912-01"), ("1913-01", "1914-12"), ("1918-08", "1919-03"),
    ("1920-01", "1921-07"), ("1923-05", "1924-07"), ("1926-10", "1927-11"), ("1929-08", "1933-03"),
    ("1937-05", "1938-06"), ("1945-02", "1945-10"), ("1948-11", "1949-10"), ("1953-07", "1954-05"),
    ("1957-08", "1958-04"), ("1960-04", "1961-02"), ("1969-12", "1970-11"), ("1973-11", "1975-03"),
    ("1980-01", "1980-07"), ("1981-07", "1982-11"), ("1990-07", "1991-03"), ("2001-03", "2001-11"),
    ("2007-12", "2009-06"), ("2020-02", "2020-04"),
]
NBER_FIRST_TROUGH = "1854-12"

# Systemic banking crises (start year), Laeven & Valencia (2018) database, for countries
# with BIS credit-gap data (BIS 2-letter codes).
BANKING_CRISES = {
    "US": [1988, 2007], "GB": [2007], "JP": [1997], "IN": [1993], "CN": [1998],
    "AR": [1980, 1989, 1995, 2001], "AT": [2008], "BE": [2008], "BR": [1990, 1994], "CL": [1976, 1981],
    "CO": [1982, 1998], "CZ": [1996], "DK": [2008], "FI": [1991], "FR": [2008], "DE": [2008], "GR": [2008],
    "HU": [1991, 2008], "ID": [1997], "IE": [2008], "IT": [2008], "KR": [1997], "LU": [2008], "MY": [1997],
    "MX": [1981, 1994], "NL": [2008], "NO": [1991], "PL": [1992], "PT": [2008], "RU": [1998, 2008],
    "ES": [1977, 2008], "SE": [1991, 2008], "CH": [2008], "TH": [1983, 1997], "TR": [1982, 2000],
}

# Strauss & Howe "turnings" for the Anglo-American saeculum (as dated by the authors).
TURNINGS = [
    ("Awakening", 1727, 1746, "Great Awakening"), ("Unraveling", 1746, 1773, "French & Indian War era"),
    ("Crisis", 1773, 1794, "American Revolution"),
    ("High", 1794, 1822, "Era of Good Feelings"), ("Awakening", 1822, 1844, "Transcendental Awakening"),
    ("Unraveling", 1844, 1860, "Mexican War & sectionalism"), ("Crisis", 1860, 1865, "Civil War"),
    ("High", 1865, 1886, "Reconstruction & Gilded Age"), ("Awakening", 1886, 1908, "Third Great Awakening"),
    ("Unraveling", 1908, 1929, "WWI & Prohibition"), ("Crisis", 1929, 1946, "Depression & WWII"),
    ("High", 1946, 1964, "American High"), ("Awakening", 1964, 1984, "Consciousness Revolution"),
    ("Unraveling", 1984, 2008, "Culture wars & bubbles"), ("Crisis", 2008, 2030, "Millennial Crisis (projected end)"),
]

# Leading economy / reserve-currency issuer eras (approximate, as commonly cited, e.g. Chinn & Frankel; Dalio).
HEGEMONS = [
    ("Portugal", 1450, 1530), ("Spain", 1530, 1640), ("Netherlands", 1640, 1720),
    ("France", 1720, 1815), ("United Kingdom", 1815, 1920), ("United States", 1920, 2026),
]

# Modelski's "global wars" that opened each long cycle of world leadership.
MODELSKI_WARS = [
    ("Italian & Indian Ocean wars", 1494), ("Dutch-Spanish wars", 1580), ("Wars of the Grand Alliance", 1688),
    ("Revolutionary & Napoleonic wars", 1792), ("World Wars I & II", 1914),
]

# Kondratiev long-wave turning points as commonly dated from US long rates and prices (rough).
KWAVE = [
    ("Upwave", 1896, 1920), ("Downwave", 1920, 1946), ("Upwave", 1946, 1981), ("Downwave", 1981, 2020),
]

# BIS 2-letter economy codes -> names.
BIS_NAMES = {
    "AR": "Argentina", "AT": "Austria", "AU": "Australia", "BE": "Belgium", "BR": "Brazil", "CA": "Canada", "CH": "Switzerland",
    "CL": "Chile", "CN": "China", "CO": "Colombia", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "ES": "Spain", "FI": "Finland",
    "FR": "France", "GB": "United Kingdom", "GR": "Greece", "HK": "Hong Kong", "HU": "Hungary", "ID": "Indonesia", "IE": "Ireland",
    "IL": "Israel", "IN": "India", "IT": "Italy", "JP": "Japan", "KR": "South Korea", "LU": "Luxembourg", "MX": "Mexico", "MY": "Malaysia",
    "NL": "Netherlands", "NO": "Norway", "NZ": "New Zealand", "PL": "Poland", "PT": "Portugal", "RU": "Russia", "SA": "Saudi Arabia",
    "SE": "Sweden", "SG": "Singapore", "TH": "Thailand", "TR": "Türkiye", "US": "United States", "XM": "Euro area", "ZA": "South Africa",
}
