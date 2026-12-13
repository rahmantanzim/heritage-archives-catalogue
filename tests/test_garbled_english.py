"""English that was wrongly turned into Bengali letters (catalogue 256)."""

import pytest

from ha_catalogue.garbled_english import recover_english


@pytest.mark.parametrize(
    ("garbled", "english"),
    [
        ("ঘবংঃষব ঘওউঙ", "Nestle NIDO"),
        ("জধলংযধযর টহরাবৎংরঃু", "Rajshahi University"),
        ("ঈযধশসধ, গধৎসধ, ধহফ ঞৎরঢ়ঁৎধ", "Chakma, Marma, and Tripura"),
        ("কঁধষধ খঁসঢ়ঁৎ ঈড়হাবহঃরড়হ ঈবহঃবৎ", "Kuala Lumpur Convention Center"),
        # The converter moved "w" after the next letter; we move it back.
        ("ঝযড়রিহম ঃযব ঈড়ঁহঃৎু ঃড় রঃং চবড়ঢ়ষব", "Showing the Country to its People"),
        ("ঘবংিঢ়ধঢ়বৎ", "Newspaper"),
        # Digits were converted too.
        ("৩ৎফ অৎঃ ঊীযরনরঃরড়হ", "3rd Art Exhibition"),
        # A doubled ু was "zz" (found by the evaluation)
        ("গ.অ. জধুুধয়ঁব", "M.A. Razzaque"),
        # Short words: recognised by a common English word or a month.
        ("ঞযব উধরষু ঝঃধৎ", "The Daily Star"),
        ("২৭-ঔঁষ-০৮", "27-Jul-08"),
        # Capitals: অ (A) inside a word
        ("টঝঅওউ", "USAID"),
        ("অখজউ", "ALRD"),
    ],
)
def test_recovers_english(garbled, english):
    assert recover_english(garbled) == english


@pytest.mark.parametrize(
    "bengali",
    [
        "রাজশাহী",
        "ফুটবল",
        "বিবাহ",
        "চারুকলা বিভাগ, রা. বি.",
        "শিশু অধিকার কমিশন",
        "বিলু কবীর, বাংলাদেশের জেলা নামকরণের ইতিহাস, ঢাকা: গতিধারা, ২০১০।",
        "১৯৭১",
        # Real English next to real Bengali: the Bengali is real (leaflets, 37-130).
        "Art and Artist অভিধান",
        "(S) ধরলা: 17th Installation Ceremony",
        "15ই June 2013",
        # Real Bengali whose reversed letters look like English
        # ("Wv. iynyj nK", "10 Ryb, 05", "eB Drme", "jyrdi ingvb", "Drme").
        "ডা. রুহুল হক",  # catalogue 256
        "ডা; রুহুল হক",
        "১০ জুন, ০৫",
        "বই উৎসব",
        "লুৎফর রহমান",  # catalogue 180
        "উৎসব",
        "করুন",
        "এবং",
        "গণকবর",
        "টকটক",
        # Bengali digits alone are not garbled English.
        "SOC ২১০৭",
    ],
)
def test_leaves_real_bengali_alone(bengali):
    assert recover_english(bengali) is None


def test_ignores_plain_english():
    assert recover_english("Rajshahi University") is None
