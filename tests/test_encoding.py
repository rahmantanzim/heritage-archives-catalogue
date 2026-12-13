"""Tests for Bijoy detection and conversion.

Every Bijoy example below comes from a real Heritage Archives catalogue.
"""

import pytest

from ha_catalogue.encoding import is_bijoy, normalize, to_unicode

# --- Detection ---


@pytest.mark.parametrize(
    "text",
    [
        "Kv‡e`yj Bmjvg, evsjv‡`‡ki cÖkvmwbK ms¯‹vi I cybwe©b¨vm 1947-2017, 2019|",
        "AvRKvj",
        "duvKv",  # ফাঁকা ("empty"), found inside a poster ID cell
        "RyjvB-AvM÷, 2019",
    ],
)
def test_detects_bijoy(text):
    assert is_bijoy(text)


@pytest.mark.parametrize(
    "text",
    [
        "The Muslim Family Laws Ordinance, 1961 (Ordinance VIII of 1961)-C-2",
        "Calcutta Review J. 2013 (also see 404.5)",
        "Shureswar (1396)",
        "Bangladesh in Maps, University of Dacca, Dacca Bangladesh.",
        "USIS 2034",
        "বিলু কবীর, বাংলাদেশের জেলা নামকরণের ইতিহাস, ঢাকা: গতিধারা, ২০১০।",
        "",
        "   ",
        "243.3211",
    ],
)
def test_leaves_english_and_unicode_alone(text):
    assert not is_bijoy(text)


# --- Conversion ---


@pytest.mark.parametrize(
    ("bijoy", "expected"),
    [
        ("Kv‡e`yj Bmjvg", "কাবেদুল ইসলাম"),
        ("gvbwP‡Î †Kgb Avgvi evsjv‡`k", "মানচিত্রে কেমন আমার বাংলাদেশ"),
        ("Avey mvC` †PŠayix", "আবু সাঈদ চৌধুরী"),
        # Reph (র্) cases the library alone gets wrong
        ("wbe©vPb", "নির্বাচন"),
        ("cybwe©b¨vm", "পুনর্বিন্যাস"),
        ("Awc©Z", "অর্পিত"),
        ("evwl©Kx", "বার্ষিকী"),
        ("Kg©x", "কর্মী"),
        ("ag©", "ধর্ম"),  # reph at the end used to crash the library
        # Characters the library maps wrongly
        ("iÿYv‡eÿY", "রক্ষণাবেক্ষণ"),
        ("byiæj", "নুরুল"),
        ("AvšÍR©vwZK", "আন্তর্জাতিক"),
        ("mxgvšÍ", "সীমান্ত"),
    ],
)
def test_converts_bijoy(bijoy, expected):
    assert to_unicode(bijoy) == expected


def test_normalize_converts_and_keeps_original():
    result = normalize("  Kv‡e`yj   Bmjvg ")
    assert result.text == "কাবেদুল ইসলাম"
    assert result.converted
    assert result.original == "  Kv‡e`yj   Bmjvg "
    assert result.error is None


def test_normalize_passes_english_through():
    result = normalize(" The Police Act, 1861 ")
    assert result.text == "The Police Act, 1861"
    assert not result.converted


# --- Mixed cells and library crashes ---


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # English sections stay English; Bijoy sections are converted.
        (
            "Anual Report 2010-11, kgwPZv nvmcvZvj wj:, XvKv|",
            "Anual Report 2010-11, শমচিতা হাসপাতাল লি:, ঢাকা।",
        ),
        (
            "Sharif Uddin Ahmed (Editor), XvKv: MÖš’cwÄ, Dhaka: Asiatic Society",
            "Sharif Uddin Ahmed (Editor), ঢাকা: গ্রন্থপঞ্জি, Dhaka: Asiatic Society",
        ),
        # A label like "(S)" is kept.
        ("(S) evgbWv½v eûgyLx RbKj¨vY msN", "(S) বামনডাঙ্গা বহুমুখী জনকল্যাণ সংঘ"),
        # An English name with Bijoy right after it, no comma between
        # (catalogue 190-242, row 413; 37-130, item 47/238).
        (
            "Madan Gopal Saha (m¤úv.), evsjv‡`k K…wl M‡elYv Bbw÷wUDU, 2017|",
            "Madan Gopal Saha (সম্পা.), বাংলাদেশ কৃষি গবেষণা ইনস্টিটিউট, ২০১৭।",
        ),
        (
            "United Insurance Company Ltd., 1993. (wPÎKg©)",
            "United Insurance Company Ltd., ১৯৯৩. (চিত্রকর্ম)",
        ),
        # One English-looking word is not enough: "Ges" is এবং.
        ("wkÿv Ges M‡elYv", "শিক্ষা এবং গবেষণা"),
        # Cross-references stay in English.
        ("evsjv GKv‡Wgx, 2002| see 400.13 (93)", "বাংলা একাডেমী, ২০০২। see 400.13 (93)"),
    ],
)
def test_normalize_converts_only_bijoy_sections(raw, expected):
    assert normalize(raw).text == expected


@pytest.mark.parametrize(
    ("bijoy", "expected"),
    [
        ("GKz‡k", "একুশে"),  # used to crash the library (short string)
        ("QzwUi w`‡b", "ছুটির দিনে"),
        ("Ag‡j›`y †`", "অমলেন্দু দে"),
    ],
)
def test_short_strings_do_not_crash(bijoy, expected):
    assert to_unicode(bijoy) == expected


def test_source_typo_is_reported_not_guessed():
    # The typist put a reph after ং, which has no consonant to attach to.
    result = normalize("MYgva¨‡g evsjv‡`‡ki gyw³hy× (cÂwes©kwZ LÛ)")
    assert result.error is not None
    assert not result.converted


# --- Patterns found by the hand-checked evaluation (data/eval/) ---


@pytest.mark.parametrize(
    ("bijoy", "expected"),
    [
        # Í after any letter is ত (the library gave ত্ম)
        ("gy¯Ívdv", "মুস্তাফা"),
        ("cvwK¯Ívb", "পাকিস্তান"),
        ("cÖ¯ÍvweZ", "প্রস্তাবিত"),
        # ø is ল below the letter (the library gave স্ন)
        ("cjøx", "পল্লী"),
        ("Kzwgjøv", "কুমিল্লা"),
        ("Avãyjøvn", "আব্দুল্লাহ"),
        ("WvweøD", "ডাব্লিউ"),
        # ª¨ is ্র then ্য (the library gave বর্য)
        ("eª¨v‡K", "ব্র্যাকে"),
    ],
)
def test_converts_patterns_found_by_evaluation(bijoy, expected):
    assert to_unicode(bijoy) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("cÖwkÿY, 1995, RDRS.", "প্রশিক্ষণ, ১৯৯৫, RDRS."),
        ("TMSS evZ©v el©-1", "TMSS বার্তা বর্ষ-১"),
        # Short capitals are Bengali in Bijoy: GK = এক
        ("GK wbe©vPb", "এক নির্বাচন"),
    ],
)
def test_keeps_english_acronyms_inside_bijoy(raw, expected):
    assert normalize(raw).text == expected


@pytest.mark.parametrize(
    "text",
    [
        "PhD",  # catalogue 82, degree column
        "Najma JesminChowdhury",  # 36 PC biography index: the space is missing
    ],
)
def test_english_with_a_capital_inside_a_word_is_not_bijoy(text):
    assert not is_bijoy(text)
    assert normalize(text).text == text


@pytest.mark.parametrize("text", ["AvRKvj", "XvKv wek^we`¨vjq", "KvwiZvm|"])
def test_bijoy_with_capitals_inside_words_is_still_detected(text):
    assert is_bijoy(text)
