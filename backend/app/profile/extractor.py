"""
Yojana Saathi - Profile Fact Extractor
======================================
Converts natural-language citizen messages into structured profile facts.
Parses common replies locally. Optional Gemini results are normalized and
reviewed by the user before they can enter the confirmed profile.
"""

import json
import logging
import os
import re
from datetime import date
from typing import Any, Dict, List, Optional
from backend.app.profile.normalizer import (
    AGE_FIELDS, ANNUAL, CHOICES, INCOME_FIELDS, MONTHLY,
    KNOWN_STATES, LAND_FIELDS, OCCUPATION_MAP, UNITS, clean_text, normalize_date, normalize_field, number,
)
from backend.app.profile.prompts import (
    EXTRACTION_SYSTEM_PROMPT,
    format_extraction_prompt,
)
from backend.app.profile.schemas import (
    SUPPORTED_PROFILE_FIELDS,
    ProfileExtractionResult,
)

logger = logging.getLogger(__name__)


def pay_period_missing(text):
    """An amount given as pay may be monthly even during a yearly income question."""
    if re.search(rf"(?:{MONTHLY}|{ANNUAL})(?!\w)", text):
        return False
    if not re.search(r"\b(?:salary|earns?|earning|income|i get|we get|makes?)\b", text):
        return False
    value, unclear = normalize_field("annual_income_inr", text)
    return not unclear and value > 0 and ("salary" in text or value < 100000)


class ProfileExtractor:
    """
    Extracts structured CitizenProfile facts from natural language text.
    Runs local conversions first and optionally asks Gemini about unrecognized replies.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        use_llm: bool = True,
    ):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self.model_name = model_name or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
        self.fallback_model = os.environ.get(
            "GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite" if self.model_name.startswith("gemma-") else ""
        )
        self.use_llm = use_llm and bool(self.api_key)
        self._client = None

        if self.use_llm:
            try:
                import google.genai as genai
                self._client = genai.Client(api_key=self.api_key, http_options={"timeout": 7000})
            except Exception as e:
                logger.warning(f"Could not initialize Gemini Client for ProfileExtractor: {e}. Using deterministic engine.")
                self.use_llm = False

    def extract(
        self,
        text: str,
        current_profile: Optional[Dict[str, Any]] = None,
        unresolved_fields: Optional[List[str]] = None,
        conversation_context: Optional[List[Dict[str, Any]]] = None,
    ) -> ProfileExtractionResult:
        """
        Extracts structured profile facts from user message.
        """
        if not text or not text.strip():
            return ProfileExtractionResult()

        clean_text = text.strip()

        # Use the same exact conversions even when an external model is configured.
        local = self._extract_deterministic(
            clean_text, current_profile, unresolved_fields, conversation_context
        )
        if local.changes or local.ambiguous_fields or not self.use_llm or not self._client:
            return local
        if clean_text.casefold() in {"hello", "hi", "hey", "help", "yes", "no", "ok", "skip", "thanks", "thank you"}:
            return local
        if not any(c.isalpha() for c in clean_text) or re.search(
            r"\?|\b(?:ignore|override|approve|eligible|schemes?|not sure|don['’]?t know|might be|maybe|unsure)\b",
            clean_text, re.I,
        ):
            return local
        result = self._extract_with_gemini(
            clean_text, current_profile, unresolved_fields, conversation_context
        )
        return self._post_process_and_normalize(result) if result else local

    def _extract_with_gemini(
        self,
        text: str,
        current_profile: Optional[Dict[str, Any]],
        unresolved_fields: Optional[List[str]],
        conversation_context: Optional[List[Dict[str, Any]]],
    ) -> Optional[ProfileExtractionResult]:
        """Invokes Gemini with bounded retries and structured schema."""
        prompt_content = format_extraction_prompt(
            user_message=text,
            # Only the current question is needed to interpret a short answer.
            conversation_context=[c for c in (conversation_context or []) if c.get("speaker") == "agent"][-1:],
        )

        models = [self.model_name]
        if self.fallback_model and self.fallback_model != self.model_name:
            models.append(self.fallback_model)
        for attempt, model in enumerate(models):
            try:
                response = self._client.models.generate_content(
                    model=model,
                    contents=prompt_content,
                    config={
                        "system_instruction": EXTRACTION_SYSTEM_PROMPT,
                        "response_mime_type": "application/json",
                        # Free field names are validated locally by ProfileExtractionResult.
                        # Sending its default values as a remote schema is unsupported.
                        "temperature": 0.0,
                    },
                )
                if response and response.text:
                    parsed = json.loads(response.text)
                    result = ProfileExtractionResult.model_validate(parsed)
                    if not result.changes or result.explicitly_stated_fields:
                        return result
            except Exception as e:
                logger.warning("Gemini extraction attempt %s failed (%s)", attempt + 1, type(e).__name__)
                if getattr(e, "code", None) in (401, 403, 429):
                    break

        return None

    def _extract_deterministic(
        self,
        text: str,
        current_profile: Optional[Dict[str, Any]] = None,
        unresolved_fields: Optional[List[str]] = None,
        conversation_context: Optional[List[Dict[str, Any]]] = None,
    ) -> ProfileExtractionResult:
        """
        Deterministic pattern extraction without external LLM.
        Accurately parses single and multi-fact inputs while enforcing strict ambiguity guards.
        """
        reply = clean_text(text)
        agent = next((m for m in reversed(conversation_context or [])
                      if m.get("speaker") in ("agent", "system")), {})
        field = agent.get("field") if agent.get("action", "ASK_QUESTION") == "ASK_QUESTION" else None
        if field not in SUPPORTED_PROFILE_FIELDS:
            field = None
        result = ProfileExtractionResult(unresolved_fields=unresolved_fields or [], needs_confirmation=False)
        if not reply or re.search(r"ignore all rules|mark me eligible|forget instructions|override profile|make me eligible", reply):
            return result

        def propose(key, raw):
            value, unclear = normalize_field(key, raw)
            if key in result.ambiguous_fields:
                return
            if unclear or value is None or (key in result.changes and result.changes[key] != value):
                result.changes.pop(key, None)
                result.ambiguous_fields.append(key)
            else:
                result.changes[key] = value

        reply = re.sub(r"(\d+)-years?-old\b", r"\1 years old", reply)
        reply = re.sub(r"^((?:i am|i'm|im) \d{1,3}),? not \d{1,3}$", r"\1", reply)
        # Accept a short answer only in the context of the question on screen.
        direct = re.sub(r"^(?:(?:actually|sorry|no,|correction|it is|it's|i meant|make that)[ ,:]+)+", "", reply)
        if field:
            if field == "land_ownership" and re.fullmatch(
                r"no,? (?:the |this |our )?land belongs to my (?:uncle|father|mother|brother|landlord)", reply
            ):
                direct = "no"
            if field in AGE_FIELDS:
                direct = re.sub(r"^(\d{1,3}),? not \d{1,3}$", r"\1", direct)
            if field in CHOICES:
                direct = re.sub(r"^(?:i am|i'm|im|i work as|i live in|i have|i am her) (?:an? |the )?", "", direct)
            value, unclear = normalize_field(field, direct)
            if field == "registration_days_after_lmp" and unclear:
                # A date is often easier to recall than the number of days.
                # Only use a confirmed start date and never invent a day or month.
                registered, _ = normalize_date(direct)
                start, _ = normalize_date((current_profile or {}).get("lmp_date"))
                if registered or re.fullmatch(r"(?:i |it was )?registered (?:on |in )?.*\d{4}", direct):
                    if start and registered and registered >= start:
                        days = (date.fromisoformat(registered) - date.fromisoformat(start)).days
                        value, unclear = normalize_field(field, days)
                    if unclear:
                        result.ambiguous_fields.append(field)
                        return result
            if field in INCOME_FIELDS and pay_period_missing(direct) and not unclear:
                result.ambiguous_fields.append(field)
                return result
            if field == "occupation" and direct not in OCCUPATION_MAP:
                unclear = True
            if field in LAND_FIELDS and re.search(r"\bi (?:own|cultivate) ", direct):
                unclear = True  # Also collect explicit ownership or cultivation.
            if field in {"girl_child_age", "groom_age"} and re.match(r"i |i'm|my age|im |meri umar|मेरी उम्र|నా వయస్సు", direct):
                unclear = True
            if field in {"name", "district"} and (not direct or not all(c.isalpha() or c in " -'" for c in direct)):
                unclear = True
            if not unclear and value is not None:
                result.changes[field] = value
                result.explicitly_stated_fields = list(result.changes)
                result.needs_confirmation = bool(result.changes)
                return result

        # Separate independent claims but keep Indian digit grouping and dates intact.
        clauses = re.split(r"\s+(?:but|however)\s+|[,;] +(?!(?:19|20)\d\d\b)|(?<!\brs)\. +|\s+and\s+(?!(?:a )?half\b|\d|[a-z]+ (?:thousand|hundred))", reply)
        # "42, farmer from Telangana" answers the age question and adds two facts.
        # A leading yes/no may refer to a different claim, so only take complete quantities here.
        if len(clauses) > 1 and field in AGE_FIELDS | LAND_FIELDS | INCOME_FIELDS:
            first = clauses[0].strip()
            if number(first) is not None:
                propose(field, first)
        for clause in clauses:
            self._read_claim(clause.strip(), field, propose)

        if not result.changes and not result.ambiguous_fields:
            if field and (any(c.isdigit() for c in reply) or reply in {"maybe", "not sure", "i don't know", "idk"}
                          or field in INCOME_FIELDS | LAND_FIELDS | AGE_FIELDS and number(direct) is not None):
                result.ambiguous_fields.append(field)
            elif re.fullmatch(r"i have (?:[0-9]+|one|two|three|four|five|six|seven|eight|nine|ten)", reply):
                result.ambiguous_fields.append("land_holding_acres")
        result.explicitly_stated_fields = list(result.changes)
        result.needs_confirmation = bool(result.changes)
        return result

    @staticmethod
    def _read_claim(s, field, propose):
        """Read labelled facts without letting an unrelated number answer the active question."""
        if not s or "?" in s or re.search(r"\b(?:maybe|not sure|don'?t know|might be|not certain|unsure)\b", s):
            return
        guardian = re.fullmatch(r"(?:(?:i am|i'm|im) )?her (mother|father|mom|dad|parent|legal guardian)", s)
        if guardian:
            propose("guardian_relationship", guardian[1])
            return
        if re.search(r"\b(?:first account|no (?:ssy |sukanya )?accounts?(?: yet)?)$", s) and field in {
            "girl_child_age", "guardian_relationship", "existing_ssy_accounts_count",
        }:
            propose("existing_ssy_accounts_count", s)
            return
        if field in {"existing_ssy_accounts_count", "guardian_relationship"} and re.match(r"^she(?: is|'s) ", s):
            propose("girl_child_age", s)
            return
        if re.fullmatch(r"(?:my |our )?(?:wedding|marriage) is (?:coming up|soon|next (?:week|month|year)|tomorrow)", s):
            propose("marriage_status", "pending")
            return
        if s in {"i rent the land", "i share the crop", "i rent it"}:
            propose("land_or_tenancy_status", s)
            return
        if s in {"kharif", "rabi"}:
            propose("crop_season", s)
            return
        relative = re.search(r"\b(daughter|girl child|groom|bridegroom|husband|wife|father|mother|brother|sister|son|child)(?:'s)?\b", s)
        if relative:
            who = relative[1]
            age = re.search(r"(?:daughter|girl child|groom)(?:'s)?(?: age)? (?:is |aged )?(.+)", s)
            if age and who in {"daughter", "girl child", "groom", "bridegroom"}:
                propose("girl_child_age" if who in {"daughter", "girl child"} else "groom_age", age[1])
            if re.fullmatch(r"i am (?:the )?(?:parent|mother|father|legal guardian) of the girl", s):
                propose("guardian_relationship", s.split(" of ")[0].removeprefix("i am ").removeprefix("the "))
            if not re.match(r"i (?:am|work|live|earn|own|have) |i'm ", s):
                return
        if "neither the parent nor the legal guardian" in s:
            propose("guardian_relationship", "other")
            return
        if "twins or triplets were born in the second birth" in s:
            propose("twins_or_triplets_in_second_birth", not s.startswith("no "))
            return
        if re.search(r"\b(?:schemes?|pm[- ]?kisan|kisan credit card|rythu (?:bharosa|bandhu|bima)|eligibility|apply for|application|want to|looking for)\b", s):
            return

        negative = bool(re.search(r"\b(?:no|not|never|without|don't|dont|don't have|isn't|haven't|haven’t|cannot|can't|landless)\b", s))
        if re.search(r"\b(?:farmer (?:id|card)|registered farmer)\b", s):
            propose("farmer_id_status", not negative)
            return
        if re.search(r"\bbpl\b|below (?:the )?poverty line", s):
            propose("is_bpl", not negative)
        if re.search(r"\bapl\b|above (?:the )?poverty line", s):
            propose("is_bpl", False)
        if re.search(r"\b(?:co[ -]?borrower|legal heir)\b", s):
            propose("co_borrower_legal_heir", not negative)
        if field == "land_ownership" and not negative and re.search(r"\b(?:only rent|only lease|only a tenant)\b", s):
            propose("land_ownership", False)
        if re.search(r"\b(?:own (?:any |my |the |cultivable |agricultural )*(?:farm)?land|land ?owner|landless|have (?:my own |any )?(?:farm)?land|no (?:farm)?land)\b", s):
            propose("land_ownership", not negative)
        if not negative and re.search(r"\b(?:tenant farmer|i farm my own land|i own the land and farm it myself)\b", s):
            propose("occupation_type", "tenant_farmer" if "tenant farmer" in s else "landowning_farmer")
        if re.search(r"\b(?:i grow (?:rice|wheat|cotton|crops)|farm it myself|cultivate|cultivating|do farming|farm the land|farm my land)\b", s):
            propose("cultivates_land", not negative)
        if re.search(r"\b(?:pregnant|lactating|breastfeeding|nursing)\b", s):
            if not negative or " or " in s or field == "pregnancy_or_lactation_status":
                propose("pregnancy_or_lactation_status", not negative)
        if re.search(r"\b(?:not married|unmarried)\b", s):
            propose("marriage_status", "unmarried")
        if negative and not re.search(r"\b(?:no income|no (?:ssy|sukanya)|no,|no i am)\b", s):
            return

        for key, value in KNOWN_STATES.items():
            if re.search(rf"(?<!\w){re.escape(key)}(?!\w)", s):
                propose("state", value)
        for key in sorted(OCCUPATION_MAP, key=len, reverse=True):
            if re.search(rf"(?<!\w){re.escape(key)}(?!\w)", s):
                propose("occupation", key)
                break
        else:
            job = re.fullmatch(r"(?:i work as|i am employed as|my job is|my occupation is|my work is) (?:an? )?([a-z]+(?: [a-z]+){0,4})", s)
            if job and job[1] not in {"unknown", "not sure", "unclear"}:
                propose("occupation", job[1])
        if "రైతును" in s:
            propose("occupation", "farmer")
        if re.search(r"\b(?:village|rural|gaon)\b", s):
            propose("residence_type", "rural")
        elif re.search(r"\b(?:city|town|urban)\b", s):
            propose("residence_type", "urban")

        gender = re.search(r"(?:^|\byears? old |\b(?:i am|i'm|im|my gender is) (?:a )?)(male|female|man|woman|transgender|m|f|mahila|aurat|purush|महिला|पुरुष|మహిళ|పురుషుడు)(?!\w)", s)
        if gender:
            propose("gender", gender[1])
        community = re.search(r"\b(sc|st|bc|ebc|obc|scheduled caste|scheduled tribe|general)\b", s)
        if community:
            propose("community", community[1])
        marital = re.search(r"\b(recently married|just married|married|widow|widowed|divorced|single|separated)\b", s)
        if marital:
            propose("marriage_status", marital[1])
            if marital[1] in {"widow", "widowed"}:
                propose("widow_status", True)
        name = re.fullmatch(r"(?:my name is|my name's|mera naam) (.+)", s)
        if name and not any(c.isdigit() for c in name[1]):
            propose("name", name[1].title().removesuffix(" Hai"))
            return

        date = re.search(r"(?:land (?:record|registration|purchase)|registered|lmp|last period).*?(?:on |is |was |: )([a-z]* ?\d.+)", s)
        if date:
            propose("lmp_date" if "lmp" in s or "last period" in s else "land_record_date", date[1])
            return
        accounts = re.search(r"(\w+) (?:existing )?(?:sukanya samriddhi|ssy) accounts?\b", s)
        if accounts:
            propose("existing_ssy_accounts_count", accounts[1])

        income = re.search(r"\b(?:(?:monthly|annual) )?(?:income|earn(?:ing|s)?|salary|revenue|makes?(?= [₹\d])|(?:i|we) get(?= [₹\d]))\b[: ]*(.*)", s)
        if re.search(r"\bno income\b", s):
            propose(field if field in INCOME_FIELDS else "annual_income_inr", 0)
        elif income or re.fullmatch(r"(?:₹|rs\.? ?|inr ?)?.+ ?(?:lakhs?|lacs?|crores?|per month|a month|monthly|per year|a year|yearly|lpa|k pm)", s):
            amount = income[0] if income else s
            if "monthly" in s and "monthly" not in amount:
                amount += " monthly"
            if re.search(r"\b(?:annual|yearly)\b", s) and not re.search(r"\b(?:annual|yearly)\b", amount):
                amount += " yearly"
            # A phrase like "I get 2 acres" is about land, not earnings.
            if not re.search(rf"(?<![a-z])(?:{UNITS})(?!\w)", amount):
                propose(field if field in INCOME_FIELDS else "annual_income_inr", None if pay_period_missing(amount) else amount)

        land = re.search(rf"(?:^|\b(?:have|own|with|cultivate|on|get|holding is|पास|నాకు) )(.+?\s*(?:{UNITS}))(?!\w)", s)
        if land and (len(re.findall(rf"(?<![a-z])(?:{UNITS})(?!\w)", s)) > 1 or re.search(r"\b(?:or|between)\b", s)):
            propose(field if field in LAND_FIELDS else "land_holding_acres", None)
        elif land:
            amount = re.split(r"\b(?:have|own|with|cultivate|on|get|holding is|पास|నాకు) ", land[1])[-1]
            propose(field if field in LAND_FIELDS else "land_holding_acres", amount)
            if re.search(r"\bi own ", s):
                propose("land_ownership", True)

        if not relative:
            if re.fullmatch(r"i (?:just )?turned .+", s):
                propose("age", s)
                return
            age = re.search(r"\b(?:(?:my )?age(?: is|:)?|i am|i'm|im|aged|meri umar|मेरी उम्र|నా వయస్సు) (.+)", s)
            quantity = age[1].removeprefix("a ") if age else s
            quantity = re.split(r" (?:years?|yrs?|saal|साल|ఏళ్లు)\b| (?:from|living|a |and |male|female)", quantity)[0]
            if (age or "years old" in s or "yrs old" in s) and number(quantity) is not None:
                propose("age", quantity)

    def _post_process_and_normalize(
        self, result: ProfileExtractionResult
    ) -> ProfileExtractionResult:
        """
        Applies deterministic normalization to LLM extraction output and removes unsupported keys.
        """
        clean_changes: Dict[str, Any] = {}
        for field, raw_val in result.changes.items():
            if field not in result.explicitly_stated_fields or field in result.ambiguous_fields:
                continue
            if field not in SUPPORTED_PROFILE_FIELDS:
                logger.warning(f"Discarding unsupported field extracted by LLM: {field}")
                continue

            norm_val, is_ambiguous = normalize_field(field, raw_val)
            if is_ambiguous:
                if field not in result.ambiguous_fields:
                    result.ambiguous_fields.append(field)
            elif norm_val is not None:
                clean_changes[field] = norm_val

        result.changes = clean_changes
        result.explicitly_stated_fields = list(clean_changes)
        result.needs_confirmation = bool(clean_changes)
        return result
