from config import Config


def validate_number_password(text: str) -> tuple[bool, str]:
    """
    Validate numeric PIN: must be digits only and exact 4 digits.
    """
    cleaned = text.strip()
    if not cleaned.isdigit() or len(cleaned) != Config.NUMBER_PIN_LENGTH:
        return False, (
            f"❌ നമ്പർ പാസ്‌വേർഡ് ആണെങ്കിൽ കൃത്യമായി <b>{Config.NUMBER_PIN_LENGTH} അക്കം</b> മാത്രമേ പാടുള്ളൂ "
            f"(ഉദാഹരണം: <code>1984</code>). വീണ്ടും ശ്രമിക്കുക:"
        )
    return True, cleaned


def validate_letter_password(text: str) -> tuple[bool, str]:
    """
    Validate letter/name password: up to 8 characters max, no spaces.
    """
    cleaned = text.strip()
    if not cleaned or len(cleaned) > Config.LETTER_PASS_MAX_LENGTH:
        return False, (
            f"❌ ലെറ്റർ/പേര് പാസ്‌വേർഡ് ആണെങ്കിൽ <b>പരമാവധി {Config.LETTER_PASS_MAX_LENGTH} അക്ഷരം</b> വരെയാണ് അനുവദിക്കുന്നത്. "
            f"{Config.LETTER_PASS_MAX_LENGTH}-ൽ കൂടാതെ ഒരു പാസ്‌വേർഡ് അയക്കുക:"
        )
    if " " in cleaned:
        return False, "❌ പാസ്‌വേർഡിൽ സ്പേസ് (space) പാടില്ല. സ്പേസ് ഇല്ലാതെ ഒരു പേരോ വാക്കോ അയക്കുക:"
    return True, cleaned


def validate_nominee_name(text: str) -> tuple[bool, str]:
    """
    Validate nominee name input when setting up nominee.
    """
    cleaned = " ".join(text.strip().split())
    if not cleaned or len(cleaned) < 2:
        return False, "❌ ശരിയായ ഒരു നോമിനിയുടെ പേര് ടൈപ്പ് ചെയ്ത് അയക്കുക:"
    return True, cleaned


def check_nominee_match(user_input: str, saved_nominee: str) -> bool:
    """
    Check spelling only (case-insensitive) between user input and saved nominee name.
    """
    normalized_input = " ".join(user_input.strip().lower().split())
    normalized_saved = " ".join(saved_nominee.strip().lower().split())
    return normalized_input == normalized_saved

