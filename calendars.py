"""Public holidays in European countries. National holidays only: regional ones are not included."""
from datetime import date, timedelta
from functools import lru_cache


def easter(year, orthodox=False):
    if orthodox:   # Julian calendar, 13 days behind until 2099
        a, b, c = year % 19, year % 7, year % 4
        d = (19 * a + 15) % 30
        n = 114 + d + (2 * c + 4 * b - d + 34) % 7
        return date(year, n // 31, n % 31 + 1) + timedelta(13)
    a, b, k = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    n = (32 + 2 * (b % 4) + 2 * (k // 4) - h - k % 4) % 7
    m = (a + 11 * h + 22 * n) // 451
    return date(year, (h + n - 7 * m + 114) // 31, (h + n - 7 * m + 114) % 31 + 1)


def on(rule, year):
    """The date a rule gives in a year, or None."""
    if rule[0] in "EO":
        return easter(year, rule[0] == "O") + timedelta(int(rule[1:]))
    if len(rule) == 10:
        return date.fromisoformat(rule) if rule[:4] == str(year) else None
    d = date(year, int(rule[:2]), int(rule[3:5]))
    return d + timedelta((int(rule[6]) - d.weekday()) % 7) if ">" in rule else d


@lru_cache(maxsize=None)
def holidays(country, year):
    """{"2026-12-25": "Christmas Day", ...}. Empty for no country."""
    out = {}
    for item in CALENDARS[country][1].split("|") if country in CALENDARS else ():
        rule, name = item.split(" ", 1)
        rule, _, span = rule.partition("@")
        first, _, last = span.partition("-")
        if int(first or 0) <= year <= int(last or 9999):
            d = on(rule, year)
            if d:
                d = d.isoformat()
                out[d] = out[d] + ", " + name if d in out else name
    return out


# Rules: "MM-DD", "E+1" (days from Easter), "O+1" (from Orthodox Easter), "MM-DD>0" (first Monday on or after),
# or one full date. "@2024-" or "@-2023" limits the years. Dates follow the python "holidays" library, 2020-2045.
CALENDARS = {
    'AT': ('Austria', (
        "01-01 New Year's Day|01-06 Epiphany|E+1 Easter Monday|05-01 Labour Day|E+39 Ascension Day|"
        "E+50 Whit Monday|E+60 Corpus Christi|08-15 Assumption Day|10-26 National Day|11-01 All Saints' Day|"
        "12-08 Immaculate Conception|12-25 Christmas Day|12-26 Saint Stephen's Day")),
    'BE': ('Belgium', (
        "01-01 New Year's Day|E+1 Easter Monday|05-01 Labour Day|E+39 Ascension Day|E+50 Whit Monday|"
        "07-21 National Day|08-15 Assumption Day|11-01 All Saints' Day|11-11 Armistice Day|"
        '12-25 Christmas Day')),
    'BG': ('Bulgaria', (
        "01-01 New Year's Day|2023-01-02 New Year's Day (observed)|2026-01-02 Day off|"
        "2034-01-02 New Year's Day (observed)|2040-01-02 New Year's Day (observed)|"
        "2045-01-02 New Year's Day (observed)|2022-01-03 New Year's Day (observed)|"
        "2028-01-03 New Year's Day (observed)|2033-01-03 New Year's Day (observed)|"
        "2039-01-03 New Year's Day (observed)|03-03 Liberation Day|2024-03-04 Liberation Day (observed)|"
        '2030-03-04 Liberation Day (observed)|2041-03-04 Liberation Day (observed)|'
        '2029-03-05 Liberation Day (observed)|2035-03-05 Liberation Day (observed)|'
        '2040-03-05 Liberation Day (observed)|O-2 Good Friday|O-1 Holy Saturday|O+0 Easter|O+1 Easter|'
        "05-01 Labour Day and International Workers' Solidarity Day|"
        "2022-05-02 Labour Day and International Workers' Solidarity Day (observed)|"
        "2033-05-02 Labour Day and International Workers' Solidarity Day (observed)|"
        "2039-05-02 Labour Day and International Workers' Solidarity Day (observed)|"
        "2044-05-02 Labour Day and International Workers' Solidarity Day (observed)|"
        "2038-05-03 Labour Day and International Workers' Solidarity Day (observed)|"
        "2021-05-04 Labour Day and International Workers' Solidarity Day (observed)|"
        "2027-05-04 Labour Day and International Workers' Solidarity Day (observed)|"
        "2032-05-04 Labour Day and International Workers' Solidarity Day (observed)|"
        "05-06 Saint George's Day, Day of the Bulgarian Army|"
        "2029-05-07 Saint George's Day, Day of the Bulgarian Army (observed)|"
        "2035-05-07 Saint George's Day, Day of the Bulgarian Army (observed)|"
        "2023-05-08 Saint George's Day, Day of the Bulgarian Army (observed)|"
        "2028-05-08 Saint George's Day, Day of the Bulgarian Army (observed)|"
        "2034-05-08 Saint George's Day, Day of the Bulgarian Army (observed)|"
        "2040-05-08 Saint George's Day, Day of the Bulgarian Army (observed)|"
        "2045-05-08 Saint George's Day, Day of the Bulgarian Army (observed)|"
        '05-24@2021- Day of Slavonic Alphabet, Bulgarian Enlightenment and Culture|'
        '2020-05-25 Day of Bulgarian Enlightenment and Culture and Slavonic Alphabet (observed)|'
        '2026-05-25 Day of Slavonic Alphabet, Bulgarian Enlightenment and Culture (observed)|'
        '2037-05-25 Day of Slavonic Alphabet, Bulgarian Enlightenment and Culture (observed)|'
        '2043-05-25 Day of Slavonic Alphabet, Bulgarian Enlightenment and Culture (observed)|'
        '2025-05-26 Day of Slavonic Alphabet, Bulgarian Enlightenment and Culture (observed)|'
        '2031-05-26 Day of Slavonic Alphabet, Bulgarian Enlightenment and Culture (observed)|'
        '2036-05-26 Day of Slavonic Alphabet, Bulgarian Enlightenment and Culture (observed)|'
        '2042-05-26 Day of Slavonic Alphabet, Bulgarian Enlightenment and Culture (observed)|'
        '09-06 Unification Day|2020-09-07 Unification Day (observed)|2026-09-07 Unification Day (observed)|'
        '2037-09-07 Unification Day (observed)|2043-09-07 Unification Day (observed)|'
        '2025-09-08 Unification Day (observed)|2031-09-08 Unification Day (observed)|'
        '2036-09-08 Unification Day (observed)|2042-09-08 Unification Day (observed)|09-22 Independence Day|'
        '2024-09-23 Independence Day (observed)|2030-09-23 Independence Day (observed)|'
        '2041-09-23 Independence Day (observed)|2029-09-24 Independence Day (observed)|'
        '2035-09-24 Independence Day (observed)|2040-09-24 Independence Day (observed)|12-24 Christmas Eve|'
        '12-25 Christmas Day|12-26 Christmas Day|2021-12-27 Christmas Day (observed)|'
        '2022-12-27 Christmas Eve (observed)|2023-12-27 Christmas Eve (observed)|'
        '2027-12-27 Christmas Day (observed)|2028-12-27 Christmas Eve (observed)|'
        '2032-12-27 Christmas Day (observed)|2033-12-27 Christmas Eve (observed)|'
        '2034-12-27 Christmas Eve (observed)|2038-12-27 Christmas Day (observed)|'
        '2039-12-27 Christmas Eve (observed)|2044-12-27 Christmas Eve (observed)|'
        '2045-12-27 Christmas Eve (observed)|2020-12-28 Christmas Day (observed)|'
        '2021-12-28 Christmas Day (observed)|2022-12-28 Christmas Day (observed)|'
        '2026-12-28 Christmas Day (observed)|2027-12-28 Christmas Day (observed)|'
        '2032-12-28 Christmas Day (observed)|2033-12-28 Christmas Day (observed)|'
        '2037-12-28 Christmas Day (observed)|2038-12-28 Christmas Day (observed)|'
        '2039-12-28 Christmas Day (observed)|2043-12-28 Christmas Day (observed)|'
        '2044-12-28 Christmas Day (observed)|2025-12-31 Day off')),
    'HR': ('Croatia', (
        "01-01 New Year's Day|01-06 Epiphany|E+1 Easter Monday|05-01 Labour Day|05-30 Statehood Day|"
        'E+60 Corpus Christi|06-22 Anti-Fascist Struggle Day|'
        '08-05 Victory and Homeland Thanksgiving Day and Croatian Veterans Day|08-15 Assumption Day|'
        "11-01 All Saints' Day|11-18 Remembrance Day|12-25 Christmas Day|12-26 Saint Stephen's Day")),
    'CY': ('Cyprus', (
        "01-01 New Year's Day|01-06 Epiphany|O-48 Green Monday|03-25 Greek Independence Day|"
        '04-01 Cyprus National Day|O-2 Good Friday|O+1 Easter Monday|05-01 Labour Day|O+50 Whit Monday|'
        '08-15 Dormition of the Mother of God|10-01 Cyprus Independence Day|10-28 Ohi Day|'
        '12-25 Christmas Day|12-26 Day After Christmas')),
    'CZ': ('Czechia', (
        "01-01 Independent Czech State Restoration Day|01-01 New Year's Day|E-2 Good Friday|"
        'E+1 Easter Monday|05-01 Labour Day|05-08 Victory Day|07-05 Saints Cyril and Methodius Day|'
        '07-06 Jan Hus Day|09-28 Statehood Day|10-28 Independent Czechoslovak State Day|'
        "11-17 Struggle for Freedom and Democracy Day and International Students' Day|12-24 Christmas Eve|"
        '12-25 Christmas Day|12-26 Second Day of Christmas')),
    'DK': ('Denmark', (
        "01-01 New Year's Day|E-3 Maundy Thursday|E-2 Good Friday|E+1 Easter Monday|"
        'E+26@-2023 Great Prayer Day|E+39 Ascension Day|E+50 Whit Monday|12-25 Christmas Day|'
        '12-26 Second Day of Christmas')),
    'EE': ('Estonia', (
        "01-01 New Year's Day|02-24 Independence Day|E-2 Good Friday|05-01 May Day|06-23 Victory Day|"
        '06-24 Midsummer Day|08-20 Independence Restoration Day|12-24 Christmas Eve|12-25 Christmas Day|'
        '12-26 Second Day of Christmas')),
    'FI': ('Finland', (
        "01-01 New Year's Day|01-06 Epiphany|E-2 Good Friday|E+1 Easter Monday|05-01 May Day|"
        "E+39 Ascension Day|06-19>4 Midsummer Eve|06-20>5 Midsummer Day|10-31>5 All Saints' Day|"
        '12-06 Independence Day|12-24 Christmas Eve|12-25 Christmas Day|12-26 Second Day of Christmas')),
    'FR': ('France', (
        "01-01 New Year's Day|E+1 Easter Monday|05-01 Labour Day|05-08 Victory Day|E+39 Ascension Day|"
        "E+50 Whit Monday|07-14 National Day|08-15 Assumption Day|11-01 All Saints' Day|11-11 Armistice Day|"
        '12-25 Christmas Day')),
    'DE': ('Germany', (
        "01-01 New Year's Day|E-2 Good Friday|E+1 Easter Monday|05-01 Labour Day|E+39 Ascension Day|"
        'E+50 Whit Monday|10-03 German Unity Day|12-25 Christmas Day|12-26 Second Day of Christmas')),
    'GR': ('Greece', (
        "01-01 New Year's Day|01-06 Epiphany|O-48 Green Monday|03-25 Independence Day|O-2 Good Friday|"
        'O+1 Easter Monday|05-01@-2023 Labour Day|05-01@2025- Labour Day|2022-05-02 Labour Day (observed)|'
        '2033-05-02 Labour Day (observed)|2039-05-02 Labour Day (observed)|2044-05-02 Labour Day (observed)|'
        '2038-05-03 Labour Day (observed)|2021-05-04 Labour Day (observed)|2027-05-04 Labour Day (observed)|'
        '2032-05-04 Labour Day (observed)|2024-05-07 Labour Day|O+50 Whit Monday|'
        '08-15 Dormition of the Mother of God|10-28 Ohi Day|12-25 Christmas Day|'
        '12-26 Glorifying Mother of God')),
    'HU': ('Hungary', (
        "01-01 New Year's Day|2026-01-02 Day off|2022-03-14 Day off|03-15 National Day|E-2 Good Friday|"
        'E+1 Easter Monday|05-01 Labour Day|2025-05-02 Day off|E+50 Whit Monday|2024-08-19 Day off|'
        '08-20 State Foundation Day|2020-08-21 Day off|2026-08-21 Day off|10-23 National Day|'
        "2025-10-24 Day off|2022-10-31 Day off|11-01 All Saints' Day|12-24@2026- Christmas Eve|"
        '2020-12-24 Day off|2021-12-24 Day off|2024-12-24 Day off|2025-12-24 Day off|12-25 Christmas Day|'
        '12-26 Second Day of Christmas|2024-12-27 Day off')),
    'IS': ('Iceland', (
        "01-01 New Year's Day|E-3 Maundy Thursday|E-2 Good Friday|E+1 Easter Monday|"
        '04-19>3 First Day of Summer|05-01 Labour Day|E+39 Ascension Day|E+50 Whit Monday|06-17 National Day|'
        '08-01>0 Commerce Day|12-25 Christmas Day|12-26 Second Day of Christmas')),
    'IE': ('Ireland', (
        "01-01 New Year's Day|2030-02-01 Saint Brigid's Day|2036-02-01 Saint Brigid's Day|"
        "2041-02-01 Saint Brigid's Day|02-01>0@2023-2029 Saint Brigid's Day|"
        "02-01>0@2031-2035 Saint Brigid's Day|02-01>0@2037-2040 Saint Brigid's Day|"
        "02-01>0@2042- Saint Brigid's Day|03-17 Saint Patrick's Day|"
        '2022-03-18 Day of Remembrance and Recognition|E+1 Easter Monday|05-01>0 May Bank Holiday|'
        '06-01>0 June Bank Holiday|08-01>0 August Bank Holiday|10-25>0 October Bank Holiday|'
        "12-25 Christmas Day|12-26 Saint Stephen's Day")),
    'IT': ('Italy', (
        "01-01 New Year's Day|01-06 Epiphany|E+1 Easter Monday|04-25 Liberation Day|05-01 Labour Day|"
        '06-02 Republic Day|08-15 Assumption of Mary Day|'
        "10-04@2026- Saint Francis of Assisi, Patron Saint of Italy|11-01 All Saints' Day|"
        "12-08 Immaculate Conception|12-25 Christmas Day|12-26 Saint Stephen's Day")),
    'LV': ('Latvia', (
        "01-01 New Year's Day|2026-01-02 Day off|E-2 Good Friday|E+1 Easter Monday|"
        '05-01 Constitutional Assembly Convocation Day|05-01 Labour Day|2025-05-02 Day off|'
        '2021-05-03 Day off|05-04 Restoration of Independence Day|2023-05-05 Day off|'
        '2025-05-05 Restoration of Independence Day (observed)|'
        '2031-05-05 Restoration of Independence Day (observed)|'
        '2036-05-05 Restoration of Independence Day (observed)|'
        '2042-05-05 Restoration of Independence Day (observed)|'
        '2024-05-06 Restoration of Independence Day (observed)|'
        '2030-05-06 Restoration of Independence Day (observed)|'
        '2041-05-06 Restoration of Independence Day (observed)|'
        "2023-05-29 Day of the Latvian Ice Hockey Team's Bronze Medal Win at the 2023 IIHF World Championship|"
        '2020-06-22 Day off|2026-06-22 Day off|06-23 Midsummer Eve|06-24 Midsummer Day|2021-06-25 Day off|'
        '2023-07-10 Nationwide Latvian Song and Dance Celebration Final Day|2025-11-17 Day off|'
        '11-18 Republic of Latvia Proclamation Day|2021-11-19 Day off|'
        '2029-11-19 Republic of Latvia Proclamation Day (observed)|'
        '2035-11-19 Republic of Latvia Proclamation Day (observed)|'
        '2040-11-19 Republic of Latvia Proclamation Day (observed)|'
        '2023-11-20 Republic of Latvia Proclamation Day (observed)|'
        '2028-11-20 Republic of Latvia Proclamation Day (observed)|'
        '2034-11-20 Republic of Latvia Proclamation Day (observed)|'
        '2045-11-20 Republic of Latvia Proclamation Day (observed)|2024-12-23 Day off|12-24 Christmas Eve|'
        "12-25 Christmas Day|12-26 Second Day of Christmas|2024-12-30 Day off|12-31 New Year's Eve")),
    'LI': ('Liechtenstein', (
        "01-01 New Year's Day|01-06 Epiphany|02-02 Candlemas|03-19 Saint Joseph's Day|E+1 Easter Monday|"
        '05-01 Labour Day|E+39 Ascension Day|E+50 Whit Monday|E+60 Corpus Christi|08-15 National Day|'
        "09-08 Nativity of Mary|11-01 All Saints' Day|12-08 Immaculate Conception|12-25 Christmas Day|"
        "12-26 Saint Stephen's Day")),
    'LT': ('Lithuania', (
        "01-01 New Year's Day|02-16 Day of Restoration of the State of Lithuania|"
        '03-11 Day of Restoration of Independence of Lithuania|E+1 Easter Monday|'
        "05-01 International Workers' Day|06-24 Day of Dew and Saint John|07-06 Statehood Day|"
        "08-15 Assumption Day|11-01 All Saints' Day|11-02 All Souls' Day|12-24 Christmas Eve|"
        '12-25 Christmas Day|12-26 Second Day of Christmas')),
    'LU': ('Luxembourg', (
        "01-01 New Year's Day|E+1 Easter Monday|05-01 Labour Day|05-09 Europe Day|E+39 Ascension Day|"
        "E+50 Whit Monday|06-23 National Day|08-15 Assumption Day|11-01 All Saints' Day|12-25 Christmas Day|"
        "12-26 Saint Stephen's Day")),
    'MT': ('Malta', (
        "01-01 New Year's Day|02-10 Feast of Saint Paul's Shipwreck|03-19 Feast of Saint Joseph|"
        "03-31 Freedom Day|E-2 Good Friday|05-01 Worker's Day|06-07 Sette Giugno|"
        '06-29 Feast of Saint Peter and Saint Paul|08-15 Feast of the Assumption|09-08 Victory Day|'
        '09-21 Independence Day|12-08 Feast of the Immaculate Conception|12-13 Republic Day|'
        '12-25 Christmas Day')),
    'NL': ('Netherlands', (
        "01-01 New Year's Day|E-2 Good Friday|E+1 Easter Monday|2025-04-26 King's Day|2031-04-26 King's Day|"
        "2036-04-26 King's Day|2042-04-26 King's Day|04-27@-2024 King's Day|04-27@2026-2030 King's Day|"
        "04-27@2032-2035 King's Day|04-27@2037-2041 King's Day|2043-04-27 King's Day|2044-04-27 King's Day|"
        "2045-04-27 King's Day|2020-05-05 Liberation Day|2025-05-05 Liberation Day|2030-05-05 Liberation Day|"
        '2035-05-05 Liberation Day|2040-05-05 Liberation Day|2045-05-05 Liberation Day|E+39 Ascension Day|'
        'E+50 Whit Monday|12-25 Christmas Day|12-26 Second Day of Christmas')),
    'NO': ('Norway', (
        "01-01 New Year's Day|E-3 Maundy Thursday|E-2 Good Friday|E+1 Easter Monday|05-01 Labour Day|"
        'E+39 Ascension Day|05-17 Constitution Day|E+50 Whit Monday|12-25 Christmas Day|'
        '12-26 Second Day of Christmas')),
    'PL': ('Poland', (
        "01-01 New Year's Day|01-06 Epiphany|E+1 Easter Monday|05-01 National Day|"
        '05-03 National Day of the Third of May|E+60 Corpus Christi|08-15 Assumption Day|'
        "11-01 All Saints' Day|11-11 National Independence Day|12-24@2025- Christmas Eve|12-25 Christmas Day|"
        '12-26 Second Day of Christmas')),
    'PT': ('Portugal', (
        "01-01 New Year's Day|E-2 Good Friday|04-25 Freedom Day|05-01 Labour Day|E+60 Corpus Christi|"
        '06-10 Day of Portugal, Camões, and the Portuguese Communities|08-15 Assumption Day|'
        "10-05 Republic Day|11-01 All Saints' Day|12-01 Restoration of Independence Day|"
        '12-08 Immaculate Conception|12-25 Christmas Day')),
    'RO': ('Romania', (
        "01-01 New Year's Day|01-02 New Year's Day|01-06@2024- Epiphany|01-07@2024- Saint John the Baptist|"
        '01-24 Unification of the Romanian Principalities Day|O-2 Good Friday|O+0 Easter|O+1 Easter|'
        "05-01 Labour Day|O+49 Pentecost|06-01 Children's Day|O+50 Pentecost|"
        "08-15 Dormition of the Mother of God|11-30 Saint Andrew's Day|12-01 National Day|"
        '12-25 Christmas Day|12-26 Christmas Day')),
    'SK': ('Slovakia', (
        '01-01 Day of the Establishment of the Slovak Republic|'
        "01-06 Epiphany (Three Kings' Day and Orthodox Christmas)|E-2 Good Friday|E+1 Easter Monday|"
        '05-01 Labour Day|05-08@-2025 Day of Victory over Fascism|05-08@2027- Day of Victory over Fascism|'
        '07-05 Saints Cyril and Methodius Day|08-29 Slovak National Uprising Anniversary|'
        '09-01@-2023 Constitution Day|09-15@-2025 Day of Our Lady of the Seven Sorrows|'
        "09-15@2027- Day of Our Lady of the Seven Sorrows|11-01 All Saints' Day|"
        '11-17@-2024 Struggle for Freedom and Democracy Day|12-24 Christmas Eve|12-25 Christmas Day|'
        '12-26 Second Day of Christmas')),
    'SI': ('Slovenia', (
        "01-01 New Year's Day|01-02 New Year's Day|02-08 Prešeren's Day, the Slovenian Cultural Holiday|"
        'E+1 Easter Monday|04-27 Day of Uprising Against Occupation|05-01 Labour Day|05-02 Labour Day|'
        '06-25 Statehood Day|2023-08-14 Solidarity Day|08-15 Assumption Day|10-31 Reformation Day|'
        '11-01 Day of Remembrance for the Dead|12-25 Christmas Day|12-26 Independence and Unity Day')),
    'ES': ('Spain', (
        "01-01@2024-2033 New Year's Day|01-01@2035-2039 New Year's Day|01-01@2041-2044 New Year's Day|"
        "2020-01-01 New Year's Day|2021-01-01 New Year's Day|2022-01-01 New Year's Day|01-06@-2029 Epiphany|"
        '01-06@2031-2035 Epiphany|01-06@2037-2040 Epiphany|01-06@2042- Epiphany|E-2 Good Friday|'
        '05-01@2023-2032 Labour Day|05-01@2034-2038 Labour Day|05-01@2040-2043 Labour Day|'
        '2020-05-01 Labour Day|2021-05-01 Labour Day|2045-05-01 Labour Day|08-15@2022-2026 Assumption Day|'
        '08-15@2028-2031 Assumption Day|08-15@2033-2037 Assumption Day|08-15@2039- Assumption Day|'
        '2020-08-15 Assumption Day|10-12@-2024 National Day|10-12@2026-2030 National Day|'
        '10-12@2032-2035 National Day|10-12@2037-2041 National Day|2043-10-12 National Day|'
        "2044-10-12 National Day|2045-10-12 National Day|11-01@2021-2025 All Saints' Day|"
        "11-01@2027-2036 All Saints' Day|11-01@2038-2042 All Saints' Day|2044-11-01 All Saints' Day|"
        "2045-11-01 All Saints' Day|12-06@2021-2025 Constitution Day|12-06@2027-2036 Constitution Day|"
        '12-06@2038-2042 Constitution Day|2044-12-06 Constitution Day|2045-12-06 Constitution Day|'
        '12-08@-2023 Immaculate Conception|12-08@2025-2029 Immaculate Conception|'
        '12-08@2031-2040 Immaculate Conception|12-08@2042- Immaculate Conception|'
        '12-25@2023-2032 Christmas Day|12-25@2034-2038 Christmas Day|12-25@2040-2043 Christmas Day|'
        '2020-12-25 Christmas Day|2021-12-25 Christmas Day|2045-12-25 Christmas Day')),
    'SE': ('Sweden', (
        "01-01 New Year's Day|01-06 Epiphany|E-2 Good Friday|E+1 Easter Monday|05-01 May Day|"
        "E+39 Ascension Day|06-06 National Day|06-20>5 Midsummer Day|10-31>5 All Saints' Day|"
        '12-25 Christmas Day|12-26 Second Day of Christmas')),
    'CH': ('Switzerland', (
        "01-01 New Year's Day|E+39 Ascension Day|08-01 National Day|12-25 Christmas Day")),
    'GB-EAW': ('United Kingdom (England and Wales)', (
        "01-01 New Year's Day|2023-01-02 New Year's Day (observed)|2034-01-02 New Year's Day (observed)|"
        "2040-01-02 New Year's Day (observed)|2045-01-02 New Year's Day (observed)|"
        "2022-01-03 New Year's Day (observed)|2028-01-03 New Year's Day (observed)|"
        "2033-01-03 New Year's Day (observed)|2039-01-03 New Year's Day (observed)|E-2 Good Friday|"
        'E+1 Easter Monday|05-01>0@2021- May Day|2020-05-08 May Day|2023-05-08 Coronation of Charles III|'
        '05-25>0@2023- Spring Bank Holiday|2020-05-25 Spring Bank Holiday|2021-05-31 Spring Bank Holiday|'
        '2022-06-02 Spring Bank Holiday|2022-06-03 Platinum Jubilee of Elizabeth II|'
        '08-25>0 Late Summer Bank Holiday|2022-09-19 State Funeral of Queen Elizabeth II|12-25 Christmas Day|'
        '12-26 Boxing Day|2021-12-27 Christmas Day (observed)|2022-12-27 Christmas Day (observed)|'
        '2027-12-27 Christmas Day (observed)|2032-12-27 Christmas Day (observed)|'
        '2033-12-27 Christmas Day (observed)|2038-12-27 Christmas Day (observed)|'
        '2039-12-27 Christmas Day (observed)|2044-12-27 Christmas Day (observed)|'
        '2020-12-28 Boxing Day (observed)|2021-12-28 Boxing Day (observed)|2026-12-28 Boxing Day (observed)|'
        '2027-12-28 Boxing Day (observed)|2032-12-28 Boxing Day (observed)|2037-12-28 Boxing Day (observed)|'
        '2038-12-28 Boxing Day (observed)|2043-12-28 Boxing Day (observed)')),
    'GB-NIR': ('United Kingdom (Northern Ireland)', (
        "01-01 New Year's Day|2023-01-02 New Year's Day (observed)|2034-01-02 New Year's Day (observed)|"
        "2040-01-02 New Year's Day (observed)|2045-01-02 New Year's Day (observed)|"
        "2022-01-03 New Year's Day (observed)|2028-01-03 New Year's Day (observed)|"
        "2033-01-03 New Year's Day (observed)|2039-01-03 New Year's Day (observed)|03-17 Saint Patrick's Day|"
        "2024-03-18 Saint Patrick's Day (observed)|2030-03-18 Saint Patrick's Day (observed)|"
        "2041-03-18 Saint Patrick's Day (observed)|2029-03-19 Saint Patrick's Day (observed)|"
        "2035-03-19 Saint Patrick's Day (observed)|2040-03-19 Saint Patrick's Day (observed)|E-2 Good Friday|"
        'E+1 Easter Monday|05-01>0@2021- May Day|2020-05-08 May Day|2023-05-08 Coronation of Charles III|'
        '05-25>0@2023- Spring Bank Holiday|2020-05-25 Spring Bank Holiday|2021-05-31 Spring Bank Holiday|'
        '2022-06-02 Spring Bank Holiday|2022-06-03 Platinum Jubilee of Elizabeth II|'
        '07-12 Battle of the Boyne|2020-07-13 Battle of the Boyne (observed)|'
        '2026-07-13 Battle of the Boyne (observed)|2037-07-13 Battle of the Boyne (observed)|'
        '2043-07-13 Battle of the Boyne (observed)|2025-07-14 Battle of the Boyne (observed)|'
        '2031-07-14 Battle of the Boyne (observed)|2036-07-14 Battle of the Boyne (observed)|'
        '2042-07-14 Battle of the Boyne (observed)|08-25>0 Late Summer Bank Holiday|'
        '2022-09-19 State Funeral of Queen Elizabeth II|12-25 Christmas Day|12-26 Boxing Day|'
        '2021-12-27 Christmas Day (observed)|2022-12-27 Christmas Day (observed)|'
        '2027-12-27 Christmas Day (observed)|2032-12-27 Christmas Day (observed)|'
        '2033-12-27 Christmas Day (observed)|2038-12-27 Christmas Day (observed)|'
        '2039-12-27 Christmas Day (observed)|2044-12-27 Christmas Day (observed)|'
        '2020-12-28 Boxing Day (observed)|2021-12-28 Boxing Day (observed)|2026-12-28 Boxing Day (observed)|'
        '2027-12-28 Boxing Day (observed)|2032-12-28 Boxing Day (observed)|2037-12-28 Boxing Day (observed)|'
        '2038-12-28 Boxing Day (observed)|2043-12-28 Boxing Day (observed)')),
    'GB-SCT': ('United Kingdom (Scotland)', (
        "01-01 New Year's Day|01-02 New Year Holiday|2023-01-02 New Year's Day (observed)|"
        "2034-01-02 New Year's Day (observed)|2040-01-02 New Year's Day (observed)|"
        "2045-01-02 New Year's Day (observed)|2022-01-03 New Year's Day (observed)|"
        "2023-01-03 New Year Holiday (observed)|2028-01-03 New Year's Day (observed)|"
        "2033-01-03 New Year's Day (observed)|2034-01-03 New Year Holiday (observed)|"
        "2039-01-03 New Year's Day (observed)|2040-01-03 New Year Holiday (observed)|"
        '2045-01-03 New Year Holiday (observed)|2021-01-04 New Year Holiday (observed)|'
        '2022-01-04 New Year Holiday (observed)|2027-01-04 New Year Holiday (observed)|'
        '2028-01-04 New Year Holiday (observed)|2033-01-04 New Year Holiday (observed)|'
        '2038-01-04 New Year Holiday (observed)|2039-01-04 New Year Holiday (observed)|'
        '2044-01-04 New Year Holiday (observed)|E-2 Good Friday|05-01>0@2021- May Day|2020-05-08 May Day|'
        '2023-05-08 Coronation of Charles III|05-25>0@2023- Spring Bank Holiday|'
        '2020-05-25 Spring Bank Holiday|2021-05-31 Spring Bank Holiday|2022-06-02 Spring Bank Holiday|'
        '2022-06-03 Platinum Jubilee of Elizabeth II|'
        "2026-06-15 Scotland's participation in the FIFA World Cup final|08-01>0 Summer Bank Holiday|"
        "2022-09-19 State Funeral of Queen Elizabeth II|11-30 Saint Andrew's Day|"
        "2025-12-01 Saint Andrew's Day (observed)|2031-12-01 Saint Andrew's Day (observed)|"
        "2036-12-01 Saint Andrew's Day (observed)|2042-12-01 Saint Andrew's Day (observed)|"
        "2024-12-02 Saint Andrew's Day (observed)|2030-12-02 Saint Andrew's Day (observed)|"
        "2041-12-02 Saint Andrew's Day (observed)|12-25 Christmas Day|12-26 Boxing Day|"
        '2021-12-27 Christmas Day (observed)|2022-12-27 Christmas Day (observed)|'
        '2027-12-27 Christmas Day (observed)|2032-12-27 Christmas Day (observed)|'
        '2033-12-27 Christmas Day (observed)|2038-12-27 Christmas Day (observed)|'
        '2039-12-27 Christmas Day (observed)|2044-12-27 Christmas Day (observed)|'
        '2020-12-28 Boxing Day (observed)|2021-12-28 Boxing Day (observed)|2026-12-28 Boxing Day (observed)|'
        '2027-12-28 Boxing Day (observed)|2032-12-28 Boxing Day (observed)|2037-12-28 Boxing Day (observed)|'
        '2038-12-28 Boxing Day (observed)|2043-12-28 Boxing Day (observed)')),
}
