"""Sinhala and Tamil for the Django form and password messages people see on the site (Django ships no Sinhala
catalogue and an incomplete Tamil one). Merged by scripts/build_translations.py; keys are Django's exact msgids."""

TR: dict[str, tuple[str, str]] = {
    "This field is required.": ("මෙම කොටස පිරවිය යුතුයි.", "இந்தப் புலம் தேவை."),
    "Enter a valid email address.": ("වලංගු ඊමේල් ලිපිනයක් ඇතුළත් කරන්න.", "சரியான மின்னஞ்சல் முகவரியை உள்ளிடவும்."),
    "Enter a valid value.": ("වලංගු අගයක් ඇතුළත් කරන්න.", "சரியான மதிப்பை உள்ளிடவும்."),
    "Enter a number.": ("අංකයක් ඇතුළත් කරන්න.", "ஒரு எண்ணை உள்ளிடவும்."),
    "Enter a whole number.": ("පූර්ණ සංඛ්‍යාවක් ඇතුළත් කරන්න.", "முழு எண்ணை உள்ளிடவும்."),
    "Select a valid choice. That choice is not one of the available choices.": (
        "වලංගු විකල්පයක් තෝරන්න. එම විකල්පය ලැයිස්තුවේ නැත.",
        "சரியான தேர்வைத் தேர்ந்தெடுக்கவும். அந்தத் தேர்வு பட்டியலில் இல்லை.",
    ),
    "Select a valid choice. %(value)s is not one of the available choices.": (
        "වලංගු විකල්පයක් තෝරන්න. %(value)s ලැයිස්තුවේ නැත.",
        "சரியான தேர்வைத் தேர்ந்தெடுக்கவும். %(value)s பட்டியலில் இல்லை.",
    ),
    "Null characters are not allowed.": ("ශුන්‍ය අක්ෂර භාවිත කළ නොහැක.", "வெற்று எழுத்துகள் அனுமதிக்கப்படாது."),
    "The two password fields didn’t match.": ("මුරපද දෙක එකිනෙකට නොගැළපේ.", "இரண்டு கடவுச்சொற்களும் பொருந்தவில்லை."),
    "Your old password was entered incorrectly. Please enter it again.": (
        "ඔබගේ පැරණි මුරපදය වැරදියි. කරුණාකර නැවත ඇතුළත් කරන්න.",
        "உங்கள் பழைய கடவுச்சொல் தவறு. மீண்டும் உள்ளிடவும்.",
    ),
    "The password is too similar to the %(verbose_name)s.": (
        "මුරපදය %(verbose_name)s ට බොහෝ සමානයි.",
        "கடவுச்சொல் %(verbose_name)s உடன் மிகவும் ஒத்திருக்கிறது.",
    ),
    "Your password can’t be too similar to your other personal information.": (
        "ඔබගේ මුරපදය ඔබගේ අනෙක් පුද්ගලික තොරතුරුවලට බොහෝ සමාන විය නොහැක.",
        "உங்கள் கடவுச்சொல் உங்கள் பிற தனிப்பட்ட தகவல்களுடன் மிகவும் ஒத்திருக்கக் கூடாது.",
    ),
    "This password is too common.": ("මෙම මුරපදය ඉතා සුලභයි.", "இந்தக் கடவுச்சொல் மிகவும் பொதுவானது."),
    "Your password can’t be a commonly used password.": (
        "ඔබගේ මුරපදය බහුලව භාවිත වන එකක් විය නොහැක.",
        "உங்கள் கடவுச்சொல் பொதுவாகப் பயன்படுத்தப்படுவதாக இருக்கக் கூடாது.",
    ),
    "This password is entirely numeric.": ("මෙම මුරපදය සම්පූර්ණයෙන්ම ඉලක්කම්.", "இந்தக் கடவுச்சொல் முழுவதும் எண்களாக உள்ளது."),
    "Your password can’t be entirely numeric.": (
        "ඔබගේ මුරපදය ඉලක්කම් පමණක් විය නොහැක.",
        "உங்கள் கடவுச்சொல் எண்கள் மட்டுமாக இருக்கக் கூடாது.",
    ),
}

PLURALS: dict[str, tuple[tuple[str, str], tuple[str, str]]] = {
    "This password is too short. It must contain at least %d character.": (
        ("මෙම මුරපදය ඉතා කෙටියි. අවම වශයෙන් අක්ෂර %dක් තිබිය යුතුයි.", "මෙම මුරපදය ඉතා කෙටියි. අවම වශයෙන් අක්ෂර %dක් තිබිය යුතුයි."),
        (
            "இந்தக் கடவுச்சொல் மிகவும் சிறியது. குறைந்தது %d எழுத்து இருக்க வேண்டும்.",
            "இந்தக் கடவுச்சொல் மிகவும் சிறியது. குறைந்தது %d எழுத்துகள் இருக்க வேண்டும்.",
        ),
    ),
    "Your password must contain at least %(min_length)d character.": (
        ("ඔබගේ මුරපදයේ අවම වශයෙන් අක්ෂර %(min_length)dක් තිබිය යුතුයි.", "ඔබගේ මුරපදයේ අවම වශයෙන් අක්ෂර %(min_length)dක් තිබිය යුතුයි."),
        (
            "உங்கள் கடவுச்சொல்லில் குறைந்தது %(min_length)d எழுத்து இருக்க வேண்டும்.",
            "உங்கள் கடவுச்சொல்லில் குறைந்தது %(min_length)d எழுத்துகள் இருக்க வேண்டும்.",
        ),
    ),
    "Ensure this value has at most %(limit_value)d character (it has %(show_value)d).": (
        (
            "උපරිම අක්ෂර %(limit_value)dක් පමණි (දැනට %(show_value)d).",
            "උපරිම අක්ෂර %(limit_value)dක් පමණි (දැනට %(show_value)d).",
        ),
        (
            "அதிகபட்சம் %(limit_value)d எழுத்து மட்டும் (இப்போது %(show_value)d).",
            "அதிகபட்சம் %(limit_value)d எழுத்துகள் மட்டும் (இப்போது %(show_value)d).",
        ),
    ),
}
