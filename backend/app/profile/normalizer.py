"""
Yojana Saathi - Deterministic Profile Normalizer
================================================
Deterministic normalization rules for profile facts extracted from natural language or forms.
Handles:
- Indian currency normalization (Lakhs, Thousands, Crores, ₹ / Rs symbols)
- Land measurement normalization (acres, ac, hectares)
- Age normalization
- Canonical categorical mappings (occupation, state, gender, marital status)
- Strict ambiguity detection (numbers without units or vague contexts)
"""

import re
from datetime import datetime
import math
import unicodedata
from typing import Any, Optional, Tuple


# Known canonical Indian States and UTs
KNOWN_STATES = {
    "andhra pradesh": "Andhra Pradesh",
    "arunachal pradesh": "Arunachal Pradesh",
    "assam": "Assam",
    "bihar": "Bihar",
    "chhattisgarh": "Chhattisgarh",
    "goa": "Goa",
    "gujarat": "Gujarat",
    "haryana": "Haryana",
    "himachal pradesh": "Himachal Pradesh",
    "jharkhand": "Jharkhand",
    "karnataka": "Karnataka",
    "kerala": "Kerala",
    "madhya pradesh": "Madhya Pradesh",
    "maharashtra": "Maharashtra",
    "manipur": "Manipur",
    "meghalaya": "Meghalaya",
    "mizoram": "Mizoram",
    "nagaland": "Nagaland",
    "odisha": "Odisha",
    "punjab": "Punjab",
    "rajasthan": "Rajasthan",
    "sikkim": "Sikkim",
    "tamil nadu": "Tamil Nadu",
    "telangana": "Telangana",
    "tripura": "Tripura",
    "uttar pradesh": "Uttar Pradesh",
    "uttarakhand": "Uttarakhand",
    "west bengal": "West Bengal",
    "delhi": "Delhi",
    "jammu and kashmir": "Jammu and Kashmir",
    "ladakh": "Ladakh",
}

# Permitted occupation canonical mappings
OCCUPATION_MAP = {
    "farmer": "farmer",
    "farming": "farmer",
    "agriculture": "farmer",
    "agriculturist": "farmer",
    "cultivator": "farmer",
    "kisan": "farmer",
    "rythu": "farmer",
    "laborer": "laborer",
    "labourer": "laborer",
    "agricultural labourer": "agricultural_laborer",
    "agricultural laborer": "agricultural_laborer",
    "daily wage worker": "daily_wage_worker",
    "artisan": "artisan",
    "weaver": "weaver",
    "student": "student",
    "unemployed": "unemployed",
}

# Canonical gender mappings
GENDER_MAP = {
    "male": "male",
    "m": "male",
    "man": "male",
    "boy": "male",
    "female": "female",
    "f": "female",
    "woman": "female",
    "girl": "female",
    "transgender": "transgender",
    "other": "other",
}



KNOWN_STATES.update({
    "telengana": "Telangana", "telangna": "Telangana", "తెలంగాణ": "Telangana", "తెలంగాణలో": "Telangana", "తెలంగాణ నుంచి": "Telangana",
    "तेलंगाना": "Telangana", "आंध्र प्रदेश": "Andhra Pradesh", "ఆంధ్ర ప్రదేశ్": "Andhra Pradesh", "ఆంధ్రప్రదేశ్": "Andhra Pradesh", "ఆంధ్రప్రదేశ్‌లో": "Andhra Pradesh",
    "tamilnadu": "Tamil Nadu", "orissa": "Odisha", "andaman and nicobar islands": "Andaman and Nicobar Islands",
    "chandigarh": "Chandigarh", "puducherry": "Puducherry", "lakshadweep": "Lakshadweep",
    "dadra and nagar haveli and daman and diu": "Dadra and Nagar Haveli and Daman and Diu",
})
STATE_CODES = {
    "ap": "Andhra Pradesh", "ar": "Arunachal Pradesh", "as": "Assam", "br": "Bihar",
    "cg": "Chhattisgarh", "ga": "Goa", "gj": "Gujarat", "hr": "Haryana", "hp": "Himachal Pradesh",
    "jh": "Jharkhand", "ka": "Karnataka", "kl": "Kerala", "mp": "Madhya Pradesh", "mh": "Maharashtra",
    "mn": "Manipur", "ml": "Meghalaya", "mz": "Mizoram", "nl": "Nagaland", "od": "Odisha",
    "pb": "Punjab", "rj": "Rajasthan", "sk": "Sikkim", "tn": "Tamil Nadu", "ts": "Telangana",
    "tg": "Telangana", "tr": "Tripura", "up": "Uttar Pradesh", "uk": "Uttarakhand",
    "wb": "West Bengal", "dl": "Delhi", "jk": "Jammu and Kashmir", "la": "Ladakh",
}
OCCUPATION_MAP.update({
    "kheti": "farmer", "kisaan": "farmer", "किसान": "farmer", "రైతు": "farmer",
    "daily wage": "daily_wage_worker", "housewife": "homemaker", "homemaker": "homemaker",
    "teacher": "teacher", "business": "business", "shopkeeper": "shopkeeper",
    **{word: word for word in ("driver", "tailor", "carpenter", "plumber", "electrician", "mason",
                               "vendor", "cook", "mechanic", "fisherman", "nurse", "cleaner", "maid")},
    "labour": "laborer", "labour work": "laborer", "coolie": "daily_wage_worker", "mazdoor": "laborer",
    "i sew clothes": "tailor", "stitching clothes": "tailor", "i stitch clothes": "tailor",
    "i work in a shop": "shop_worker", "i run a shop": "shopkeeper", "i have a shop": "shopkeeper",
    "ghar ka kaam": "homemaker", "ghar ka kam": "homemaker", "i take care of the house": "homemaker",
    "i grow crops": "farmer", "i work on a farm": "agricultural_laborer",
    "i don't work": "unemployed", "no job": "unemployed", "self employed": "self_employed",
    "government job": "central_or_state_govt_employee", "govt employee": "central_or_state_govt_employee",
    "private job": "private_employee", "government employee": "central_or_state_govt_employee",
    "income tax payer": "income_tax_payer", "pensioner": "pensioner",
})
GENDER_MAP.update({"mahila": "female", "aurat": "female", "purush": "male", "महिला": "female", "पुरुष": "male", "మహిళ": "female", "పురుషుడు": "male"})
BOOLEAN_FIELDS = {
    "is_bpl", "land_ownership", "active_cultivation_status", "cultivates_land",
    "mgnrega_or_eshram_or_pmjay_cardholder", "cultivates_notified_crop", "widow_status", "pregnancy_or_lactation_status",
    "facing_violence_or_abuse_flag", "co_borrower_legal_heir", "twins_or_triplets_in_second_birth",
}
INCOME_FIELDS = {"annual_income_inr", "annual_family_income_inr"}
LAND_FIELDS = {"land_acres", "land_holding_acres"}
AGE_FIELDS = {"age", "girl_child_age", "groom_age"}
DATE_FIELDS = {"land_record_date", "lmp_date"}

# The same choices drive the buttons and interpretation of typed replies.
CHOICES = {
    "gender": {"Female": "female", "Male": "male", "Transgender": "transgender", "Other": "other"},
    "residence_type": {"Village": "rural", "Town or city": "urban"},
    "occupation": {s.title(): v for s, v in OCCUPATION_MAP.items() if s in
                   {"farmer", "daily wage worker", "student", "homemaker", "unemployed", "weaver"}},
    "occupation_type": {
        "Landowner": "landowner", "Joint owner": "joint_landowner", "I farm my own land": "landowning_farmer",
        "Tenant farmer": "tenant_farmer", "Registered tenant with lease": "registered_tenant_farmer_with_lease_deed",
        "Verbal lease": "oral_lessee", "Dairy or fishery worker": "dairy_or_fishery_worker",
        "SHG or JLG member": "shg_or_jlg_member", "None of these": "other",
    },
    "land_or_tenancy_status": {"Owner": "landowner", "Tenant": "tenant_farmer", "Sharecropper": "sharecropper", "Neither": "other"},
    "community": {"SC": "sc", "ST": "st", "BC": "bc", "EBC": "ebc", "General": "general", "Minority": "minority"},
    "category": {"Senior citizen (57+)": "senior_citizen_57_plus", "Widow": "widow", "Person with a disability": "disabled",
                 "Single woman": "single_woman", "Weaver": "weaver", "Toddy tapper": "toddy_tapper",
                 "Beedi worker": "beedi_worker", "AIDS, dialysis or filaria patient": "aids_dialysis_filaria_patient",
                 "None of these": "other"},
    "guardian_relationship": {"Parent": "parent", "Legal guardian": "legal_guardian", "Neither": "other"},
    "farmer_id_status": {"Yes": "registered", "No": "not_registered"},
    "land_verification_source": {"Yes": "bhu_bharati_portal", "No": "not_verified"},
    "crop_season": {"Kharif": "kharif", "Rabi": "rabi", "Other": "other"},
    "enrollment_type": {"Yes": "voluntary", "No": "compulsory"},
    "marriage_status": {"Upcoming": "pending", "Recently married": "recently_completed",
                        "Married earlier": "married", "Unmarried": "unmarried", "Widowed": "widowed", "Divorced": "divorced"},
    "delivery_location_type": {"Government hospital or PHC": "government_hospital_or_phc",
                               "Private hospital": "private_hospital", "Home": "home", "Other": "other"},
}
SYNONYMS = {
    "gender": GENDER_MAP,
    "residence_type": {"city": "urban", "town": "urban", "gaon": "rural", "गाँव": "rural", "గ్రామం": "rural"},
    "community": {"scheduled caste": "sc", "scheduled tribe": "st", "obc": "bc", "sc/st": "sc_st"},
    "category": {"senior citizen": "senior_citizen_57_plus", "widowed": "widow"},
    "occupation_type": {"owner": "landowner", "tenant": "tenant_farmer", "land owner": "landowner",
                        "i own the land and farm it myself": "landowning_farmer",
                        "i own and farm my land": "landowning_farmer", "i rent the land": "tenant_farmer"},
    "land_or_tenancy_status": {"land owner": "landowner", "i own it": "landowner", "i own the land": "landowner",
                                "i rent it": "tenant_farmer", "i rent the land": "tenant_farmer",
                                "tenant farmer": "tenant_farmer", "i share the crop": "sharecropper"},
    "guardian_relationship": {"mother": "mother", "father": "father", "mom": "mother", "dad": "father", "माँ": "mother", "पिता": "father", "తల్లి": "mother", "తండ్రి": "father"},
    "farmer_id_status": {"active": "registered", "unregistered": "not_registered"},
    "land_verification_source": {"bhu bharati": "bhu_bharati_portal", "bhu bharathi": "bhu_bharati_portal"},
    "marriage_status": {"no plans": "unmarried", "single": "unmarried", "widow": "widowed", "not married": "unmarried",
                        "just married": "recently_completed", "getting married": "pending", "separated": "separated"},
    "delivery_location_type": {"government": "government_hospital_or_phc", "govt hospital": "government_hospital_or_phc",
                               "government hospital": "government_hospital_or_phc", "phc": "government_hospital_or_phc",
                               "private": "private_hospital"},
}


def clean_text(val):
    text = str(val).strip().casefold().replace("’", "'").rstrip(".!। ")
    return " ".join("".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text).split())


SMALL = {word: n for n, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
)}
SMALL.update({word: n * 10 for n, word in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)})
for words in ("शून्य एक दो तीन चार पांच छह सात आठ नौ दस", "సున్నా ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది పది",
              "shunya ek do teen char paanch chhe saat aath nau das"):
    SMALL.update({word: n for n, word in enumerate(words.split())})
SMALL.update({"half": .5, "dedh": 1.5, "डेढ़": 1.5, "ढाई": 2.5, "dhai": 2.5, "ఒక": 1})
SCALES = {
    **dict.fromkeys("hundred सौ".split(), 100),
    **dict.fromkeys("k thousand thousands hazar hazaar हजार हज़ार వేలు వేల".split(), 1000),
    **dict.fromkeys("l lakh lakhs lac lacs लाख లక్ష లక్షలు".split(), 100000),
    **dict.fromkeys("cr crore crores करोड़ కోట్లు".split(), 10000000),
}
UNITS = r"acres?|ac|ekad|ekars?|एकड़|ఎకరాలు|hectares?|ha|guntas?|cents?"
MONTHLY = r"monthly|p\.?m\.?|(?:per |a |each |every |/\s*)?month|a month|mahina|mahine|महीना|महीने|मासिक|నెలకు"
ANNUAL = r"annual(?:ly)?|yearly|(?:per |a |each |every |/\s*)?year|p\.?a\.?|सालाना|సంవత్సరానికి"


def number(text):
    """Read a complete quantity. Never take the first digits from a larger reply."""
    text = re.sub(r"^(?:about|around|approx(?:imately)?|nearly|roughly|लगभग)\s+", "", text)
    text = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", text)
    text = re.sub(r"(?<=\d)(?=[a-z])", " ", text)
    text = text.replace("½", " and half").replace("and a half", "and half")
    if text.startswith("a half"):
        text = text[2:]
    tokens = text.split()
    total = part = 0
    last = None
    scale_limit = math.inf
    for t in tokens:
        if t == "and" and last is not None and last != "and":
            last = "and"
            continue
        if t in SCALES:
            scale = SCALES[t]
            if not part or scale >= scale_limit or last in ("scale", "and", "hundred"):
                return None
            if scale == 100:
                part *= scale
                last = "hundred"
            else:
                total += part * scale
                scale_limit = scale
                part = 0
                last = "scale"
            continue
        if t in SMALL:
            n = SMALL[t]
        elif re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)(?:\.\d+)?|\.\d+", t):
            n = float(t.replace(",", ""))
        elif t in ("1/2", "1/4", "3/4"):
            n = {"1/2": .5, "1/4": .25, "3/4": .75}[t]
        else:
            return None
        if last == "digit" and not (n < 1 or (t in SMALL and 0 < n < 10 and part % 100 in range(20, 100, 10))):
            return None
        if last == "and" and part % 100 and n >= 1:
            return None
        part += n
        last = "digit"
    value = total + part
    return value if last not in (None, "and") and math.isfinite(value) else None


def normalize_income(val: Any) -> Tuple[Optional[float], bool]:
    if val is None:
        return None, False
    s = clean_text(val)
    if s in {"nothing", "no income", "none", "nil", "zero", "i don't earn", "i have no income", "we have no income"}:
        return 0.0, False
    monthly = re.search(rf"(?:{MONTHLY})(?!\w)", s)
    yearly = re.search(rf"(?:{ANNUAL})(?!\w)", s)
    if monthly and yearly:
        return None, True
    s = re.sub(rf"(?:{MONTHLY}|{ANNUAL})(?!\w)", " ", s)
    s = re.sub(r"₹|\brs\.?|\binr|rupees?|रुपये|రూపాయలు|/-$", " ", s)
    s = re.sub(r"^(?:(?:my|our|i|we|family|income|salary|is|earns?|earning|makes?|of|get|actual|total|about)\s+)+", "", s.strip())
    amount = number(s.strip())
    if amount is None or (0 < amount <= 20 and not (monthly or yearly or re.search(r"₹|rupees?|rs\.?", clean_text(val)))):
        return None, True
    amount *= 12 if monthly else 1
    return (round(float(amount), 2), False) if amount < 1e15 else (None, True)


def normalize_land_acres(val: Any) -> Tuple[Optional[float], bool]:
    if val is None:
        return None, False
    s = clean_text(val)
    s = re.sub(r"^(?:i (?:have|own|cultivate)|about|around)\s+", "", s)
    match = re.fullmatch(rf"(.+?)\s*({UNITS})(?: of (?:agricultural )?land)?", s)
    if not match and not re.fullmatch(r"\d+(?:\.\d+)?", s):
        return None, True
    amount = number(match[1].strip() if match else s)
    if amount is None:
        return None, True
    unit = match[2] if match else ""
    if unit.startswith("h"):
        amount = round(amount * 2.47105, 2)
    elif unit.startswith("gunta"):
        amount /= 40
    elif unit.startswith("cent"):
        amount /= 100
    return (float(amount), False) if amount < 1e15 else (None, True)


def normalize_age(val):
    if val is None:
        return None, False
    s = re.sub(r"^i (?:just )?turned (.+?)(?: (?:today|yesterday|last (?:month|week)))?$", r"\1", clean_text(val))
    s = re.sub(r"^(?:(?:my )?age(?: is|:)?|i am|i'm|im|aged|meri umar(?: hai)?|मेरी उम्र|నా వయస్సు)\s*", "", s)
    s = re.sub(r"\s*(?:years?|yrs?|yo|y/o|saal|साल|वर्ष|ఏళ్లు|సంవత్సరాలు)(?: old| hai| है)?$", "", s)
    n = number(s)
    return (int(n), False) if n is not None and n <= 125 and n == int(n) else (None, True)


def normalize_date(val):
    s = re.sub(r"(\d)(?:st|nd|rd|th)\b", r"\1", clean_text(val))
    s = re.sub(r"^(?:(?:it was |land was |i )?registered (?:on )?|on |the )+", "", s)
    s = re.sub(r"(?<=\d) of ", " ", s)
    s = re.sub(r"[,./ -]+", " ", s).replace("sept ", "sep ")
    for fmt in ("%Y %m %d", "%d %m %Y", "%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
        try:
            date = datetime.strptime(s, fmt).date()
            if date > datetime.now().date():
                return None, True
            return date.isoformat(), False
        except ValueError:
            continue
    return None, True


def normalize_state(val):
    s = clean_text(val)
    s = re.sub(r"^(?:i am from|i'm from|i live in|from|my state is|in)\s+", "", s)
    state = KNOWN_STATES.get(s) or STATE_CODES.get(s.replace(".", ""))
    return state, state is None


def normalize_occupation(val):
    s = clean_text(val)
    return OCCUPATION_MAP.get(s, s), False


def normalize_boolean(val):
    s = clean_text(val).replace(",", "")
    if s in {"true", "yes", "y", "1", "yeah", "yep", "yes i do", "yes i am", "yes it is", "i do", "i have", "i am", "yes i have",
             "haan", "ha", "han", "ji haan", "हाँ", "हां", "जी हाँ", "है", "అవును", "ఉంది", "avunu"}:
        return True, False
    if s in {"false", "no", "n", "0", "nope", "never", "i don't", "i do not", "i'm not", "no i don't", "no i do not", "not at all", "no i am not",
             "nahi", "nahin", "नहीं", "नही", "नहीं है", "లేదు", "కాదు", "ledu", "kaadu"}:
        return False, False
    return None, True


def normalize_field(field_name: str, value: Any) -> Tuple[Any, bool]:
    if value is None or isinstance(value, (list, dict)):
        return None, True
    s = clean_text(value)
    if s in {"", "unknown", "not sure", "i don't know", "skip", "idk", "maybe", "n/a"}:
        return None, True
    if field_name in INCOME_FIELDS:
        return normalize_income(value)
    if field_name in LAND_FIELDS:
        # The question supplies acres when someone replies with just a quantity.
        quantity = number(re.sub(r"^i (?:have|own|cultivate) ", "", s))
        return normalize_land_acres(value if quantity is None else quantity)
    if field_name == "girl_child_age":
        s = re.sub(r"^(?:she|my daughter|the girl)(?: is now| is|'s) ", "", s)
        months = re.fullmatch(r"(.+?) (?:months?|महीने|महीने की|నెలలు)(?: old)?", s)
        if months:
            n = number(months[1])
            return (int(n // 12), False) if n is not None and n < 1500 and n == int(n) else (None, True)
        return normalize_age(s)
    if field_name in AGE_FIELDS:
        return normalize_age(value)
    if field_name in DATE_FIELDS:
        return normalize_date(value)
    if field_name == "existing_ssy_accounts_count":
        if re.fullmatch(r"(?:not yet|none yet|first time|no(?: (?:ssy|sukanya(?: samriddhi)?))? accounts?(?: yet)?|(?:this (?:is|would be|will be) )?(?:our |my |her )?first account)", s):
            return 0, False
        s = re.sub(r"^(?:we have |i have )?(?:just |only )?", "", s)
        s = re.sub(r"\s*accounts?$", "", s)
        n = 0 if s in ("none", "no", "nil") else number(s)
        return (int(n), False) if n is not None and n == int(n) and n <= 10000 else (None, True)
    if field_name == "registration_days_after_lmp":
        s = re.sub(r"^(?:(?:i |it was )?registered )?(?:after |in )?", "", s)
        if re.fullmatch(r"(?:19|20)\d\d", s):
            return None, True  # A year by itself is not a duration.
        s = re.sub(r" (?:later|afterwards)$", "", s)
        weeks = re.fullmatch(r"(.+?)\s*(?:weeks?|हफ्ते|వారాలు)", s)
        n = number(weeks[1] if weeks else re.sub(r"\s*(?:days?|दिन|రోజులు)$", "", s))
        if weeks and n is not None:
            n *= 7
        return (int(n), False) if n is not None and n == int(n) and n <= 10000 else (None, True)
    if field_name == "state":
        return normalize_state(value)
    if field_name == "land_ownership":
        if re.fullmatch(r"(?:yes,? )?(?:it|the land)(?: is|'s) (?:registered )?in my name", s):
            return True, False
        if re.fullmatch(r"(?:no,? )?(?:it|the land)(?: is|'s) (?:not in my name|in my (?:father|mother|uncle|brother)'s name)", s):
            return False, False
    if field_name == "farmer_id_status":
        if re.fullmatch(r"(?:yes,? )?i (?:got|received|have) (?:it|one|mine)(?: last (?:year|month|week)| in \d{4})?", s):
            return "registered", False
        if s in {"not yet", "i haven't got it yet", "i don't have one", "i haven't applied yet"}:
            return "not_registered", False
    if field_name == "co_borrower_legal_heir":
        signer = re.fullmatch(r"(?:yes,? )?my (?:son|daughter|legal heir|co-borrower) (can|will|cannot|can't|won't) (?:co-?)?sign(?: (?:the )?(?:papers|application|loan))?(?: with me)?", s)
        if signer:
            return signer[1] in {"can", "will"}, False
    if field_name in BOOLEAN_FIELDS:
        return normalize_boolean(value)
    if field_name == "guardian_relationship":
        s = re.sub(r"^(?:her|the girl's) ", "", s)
    if field_name in CHOICES:
        if not isinstance(value, (str, bool)):
            return None, True
        choices = CHOICES[field_name]
        if "Yes" in choices:
            flag, unclear = normalize_boolean(value)
            if not unclear:
                return choices["Yes" if flag else "No"], False
        for label, canonical in choices.items():
            if s in (label.casefold(), canonical, canonical.replace("_", " ")):
                return canonical, False
        if s in SYNONYMS.get(field_name, {}):
            return SYNONYMS[field_name][s], False
        if field_name == "occupation" and isinstance(value, str) and not any(c.isdigit() for c in s):
            return normalize_occupation(value)
        return None, True
    return (value.strip(), False) if isinstance(value, str) else (None, True)
