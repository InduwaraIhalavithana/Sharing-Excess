"""Sinhala and Tamil translations of the django-allauth strings that Sharing Excess shows.

allauth ships no Sinhala or Tamil catalogue, so these are merged into locale/{si,ta}/LC_MESSAGES/django.po by
`scripts/build_translations.py`. Keys are allauth's exact English msgids (with msgctxt as "ctx\x04msgid").
Terms follow docs/glossary.md. Strings for features the site does not use (usernames, phone sign-in, passkeys,
security keys, social accounts) are left out on purpose.
"""

TR: dict[str, tuple[str, str]] = {
    "This account is currently inactive.": ("මෙම ගිණුම දැනට අක්‍රියයි.", "இந்தக் கணக்கு தற்போது செயலில் இல்லை."),
    "You cannot remove your primary email address.": (
        "ඔබගේ ප්‍රධාන ඊමේල් ලිපිනය ඉවත් කළ නොහැක.",
        "உங்கள் முதன்மை மின்னஞ்சல் முகவரியை நீக்க முடியாது.",
    ),
    "This email address is already associated with this account.": (
        "මෙම ඊමේල් ලිපිනය දැනටමත් මෙම ගිණුමට සම්බන්ධයි.",
        "இந்த மின்னஞ்சல் முகவரி ஏற்கனவே இந்தக் கணக்குடன் இணைக்கப்பட்டுள்ளது.",
    ),
    "The email address and/or password you specified are not correct.": (
        "ඔබ ඇතුළත් කළ ඊමේල් ලිපිනය හෝ මුරපදය නිවැරදි නැත.",
        "நீங்கள் உள்ளிட்ட மின்னஞ்சல் முகவரி அல்லது கடவுச்சொல் சரியில்லை.",
    ),
    "A user is already registered with this email address.": (
        "මෙම ඊමේල් ලිපිනයෙන් දැනටමත් ගිණුමක් ලියාපදිංචි කර ඇත.",
        "இந்த மின்னஞ்சல் முகவரியில் ஏற்கனவே ஒரு கணக்கு பதிவு செய்யப்பட்டுள்ளது.",
    ),
    "Please type your current password.": (
        "කරුණාකර ඔබගේ වත්මන් මුරපදය ඇතුළත් කරන්න.",
        "தயவுசெய்து உங்கள் தற்போதைய கடவுச்சொல்லை உள்ளிடவும்.",
    ),
    "Incorrect code.": ("කේතය වැරදියි.", "குறியீடு தவறானது."),
    "Incorrect password.": ("මුරපදය වැරදියි.", "கடவுச்சொல் தவறானது."),
    "Invalid or expired key.": ("යතුර වලංගු නැත, නැතහොත් කල් ඉකුත් වී ඇත.", "திறவுகோல் செல்லாதது அல்லது காலாவதியானது."),
    "Invalid login.": ("පිවිසීම වලංගු නැත.", "உள்நுழைவு செல்லாதது."),
    "The password reset token was invalid.": ("මුරපදය යළි සැකසීමේ සබැඳිය වලංගු නැත.", "கடவுச்சொல் மீட்டமைப்பு இணைப்பு செல்லாதது."),
    "You cannot add more than %d email addresses.": (
        "ඔබට ඊමේල් ලිපින %dකට වඩා එක් කළ නොහැක.",
        "நீங்கள் %d மின்னஞ்சல் முகவரிகளுக்கு மேல் சேர்க்க முடியாது.",
    ),
    "Too many failed login attempts. Try again later.": (
        "අසාර්ථක පිවිසුම් උත්සාහ වැඩියි. පසුව නැවත උත්සාහ කරන්න.",
        "தோல்வியுற்ற உள்நுழைவு முயற்சிகள் அதிகம். பின்னர் மீண்டும் முயற்சிக்கவும்.",
    ),
    "The email address is not assigned to any user account.": (
        "මෙම ඊමේල් ලිපිනය කිසිදු ගිණුමකට අයත් නැත.",
        "இந்த மின்னஞ்சல் முகவரி எந்தக் கணக்கிற்கும் உரியதல்ல.",
    ),
    "Your primary email address must be verified.": (
        "ඔබගේ ප්‍රධාන ඊමේල් ලිපිනය සත්‍යාපනය කළ යුතුයි.",
        "உங்கள் முதன்மை மின்னஞ்சல் முகவரி சரிபார்க்கப்பட வேண்டும்.",
    ),
    "Please select only one.": ("කරුණාකර එකක් පමණක් තෝරන්න.", "தயவுசெய்து ஒன்றை மட்டும் தேர்ந்தெடுக்கவும்."),
    "The new value must be different from the current one.": (
        "නව අගය වත්මන් අගයට වඩා වෙනස් විය යුතුයි.",
        "புதிய மதிப்பு தற்போதையதிலிருந்து வேறுபட வேண்டும்.",
    ),
    "Be patient, you are sending too many requests.": (
        "මඳක් ඉවසන්න, ඔබ ඉල්ලීම් වැඩි ගණනක් යවමින් සිටී.",
        "சற்றுப் பொறுங்கள், நீங்கள் அதிகமான கோரிக்கைகளை அனுப்புகிறீர்கள்.",
    ),
    "Use your password": ("ඔබගේ මුරපදය භාවිත කරන්න", "உங்கள் கடவுச்சொல்லைப் பயன்படுத்தவும்"),
    "Send me a sign-in code": ("මට පිවිසුම් කේතයක් එවන්න", "எனக்கு உள்நுழைவுக் குறியீட்டை அனுப்பவும்"),
    "Use authenticator app or code": ("සත්‍යාපන යෙදුම හෝ කේතයක් භාවිත කරන්න", "அங்கீகரிப்புச் செயலி அல்லது குறியீட்டைப் பயன்படுத்தவும்"),
    "Accounts": ("ගිණුම්", "கணக்குகள்"),
    "Email": ("ඊමේල්", "மின்னஞ்சல்"),
    "Email address": ("ඊමේල් ලිපිනය", "மின்னஞ்சல் முகவரி"),
    "Forgot your password?": ("මුරපදය අමතකද?", "கடவுச்சொல்லை மறந்துவிட்டீர்களா?"),
    "You must type the same password each time.": (
        "දෙවරම එකම මුරපදය ඇතුළත් කළ යුතුයි.",
        "இரண்டு முறையும் அதே கடவுச்சொல்லை உள்ளிட வேண்டும்.",
    ),
    "Password": ("මුරපදය", "கடவுச்சொல்"),
    "Remember Me": ("මාව මතක තබාගන්න", "என்னை நினைவில் வைக்கவும்"),
    "Email (again)": ("ඊමේල් (නැවත)", "மின்னஞ்சல் (மீண்டும்)"),
    "Email address confirmation": ("ඊමේල් ලිපිනය තහවුරු කිරීම", "மின்னஞ்சல் முகவரி உறுதிப்படுத்தல்"),
    "Email (optional)": ("ඊමේල් (අත්‍යවශ්‍ය නැත)", "மின்னஞ்சல் (விருப்பத்தேர்வு)"),
    "You must type the same email each time.": (
        "දෙවරම එකම ඊමේල් ලිපිනය ඇතුළත් කළ යුතුයි.",
        "இரண்டு முறையும் அதே மின்னஞ்சலை உள்ளிட வேண்டும்.",
    ),
    "Password (again)": ("මුරපදය (නැවත)", "கடவுச்சொல் (மீண்டும்)"),
    "Current Password": ("වත්මන් මුරපදය", "தற்போதைய கடவுச்சொல்"),
    "New Password": ("නව මුරපදය", "புதிய கடவுச்சொல்"),
    "New Password (again)": ("නව මුරපදය (නැවත)", "புதிய கடவுச்சொல் (மீண்டும்)"),
    "Code": ("කේතය", "குறியீடு"),
    "user": ("පරිශීලකයා", "பயனர்"),
    "email address": ("ඊමේල් ලිපිනය", "மின்னஞ்சல் முகவரி"),
    "verified": ("සත්‍යාපිතයි", "சரிபார்க்கப்பட்டது"),
    "primary": ("ප්‍රධාන", "முதன்மை"),
    "email addresses": ("ඊමේල් ලිපින", "மின்னஞ்சல் முகவரிகள்"),
    "created": ("සෑදූ දිනය", "உருவாக்கப்பட்டது"),
    "sent": ("යවන ලදී", "அனுப்பப்பட்டது"),
    "key": ("යතුර", "திறவுகோல்"),
    "email confirmation": ("ඊමේල් තහවුරු කිරීම", "மின்னஞ்சல் உறுதிப்படுத்தல்"),
    "email confirmations": ("ඊමේල් තහවුරු කිරීම්", "மின்னஞ்சல் உறுதிப்படுத்தல்கள்"),
    "You cannot add an email address to an account protected by two-factor authentication.": (
        "ද්විපියවර පිවිසුමෙන් ආරක්ෂිත ගිණුමකට ඊමේල් ලිපිනයක් එක් කළ නොහැක.",
        "இரு-படி உள்நுழைவால் பாதுகாக்கப்பட்ட கணக்கில் மின்னஞ்சல் முகவரியைச் சேர்க்க முடியாது.",
    ),
    "You cannot deactivate two-factor authentication.": (
        "ඔබට ද්විපියවර පිවිසුම අක්‍රිය කළ නොහැක.",
        "இரு-படி உள்நுழைவை நீங்கள் முடக்க முடியாது.",
    ),
    "You cannot generate recovery codes without having two-factor authentication enabled.": (
        "ද්විපියවර පිවිසුම ක්‍රියාත්මක නොකර ප්‍රතිසාධන කේත සෑදිය නොහැක.",
        "இரு-படி உள்நுழைவை இயக்காமல் மீட்புக் குறியீடுகளை உருவாக்க முடியாது.",
    ),
    "You cannot activate two-factor authentication until you have verified your email address.": (
        "ඔබගේ ඊමේල් ලිපිනය සත්‍යාපනය කරන තුරු ද්විපියවර පිවිසුම ක්‍රියාත්මක කළ නොහැක.",
        "உங்கள் மின்னஞ்சல் முகவரியைச் சரிபார்க்கும் வரை இரு-படி உள்நுழைவை இயக்க முடியாது.",
    ),
    "MFA": ("ද්විපියවර පිවිසුම", "இரு-படி உள்நுழைவு"),
    "Recovery codes": ("ප්‍රතිසාධන කේත", "மீட்புக் குறியீடுகள்"),
    "TOTP Authenticator": ("සත්‍යාපන යෙදුම", "அங்கீகரிப்புச் செயலி"),
    "Authenticator code": ("සත්‍යාපන යෙදුමේ කේතය", "அங்கீகரிப்புச் செயலியின் குறியீடு"),
    "Cancel": ("අවලංගු කරන්න", "ரத்து செய்யவும்"),
    "Account Inactive": ("ගිණුම අක්‍රියයි", "கணக்கு செயலில் இல்லை"),
    "This account is inactive.": ("මෙම ගිණුම අක්‍රියයි.", "இந்தக் கணக்கு செயலில் இல்லை."),
    "We've sent a code to %(recipient)s. The code expires shortly, so please enter it soon.": (
        "අපි %(recipient)s වෙත කේතයක් එව්වා. එය ඉක්මනින් කල් ඉකුත් වන නිසා වහාම ඇතුළත් කරන්න.",
        "%(recipient)s க்கு ஒரு குறியீட்டை அனுப்பியுள்ளோம். அது விரைவில் காலாவதியாகும், எனவே உடனே உள்ளிடவும்.",
    ),
    "Confirm": ("තහවුරු කරන්න", "உறுதிப்படுத்தவும்"),
    "Request new code": ("නව කේතයක් ඉල්ලන්න", "புதிய குறியீட்டைக் கோரவும்"),
    "Confirm Access": ("ප්‍රවේශය තහවුරු කරන්න", "அணுகலை உறுதிப்படுத்தவும்"),
    "Please reauthenticate to safeguard your account.": (
        "ඔබගේ ගිණුම ආරක්ෂා කිරීමට කරුණාකර නැවත තහවුරු කරන්න.",
        "உங்கள் கணக்கைப் பாதுகாக்க மீண்டும் உறுதிப்படுத்தவும்.",
    ),
    "Alternative options": ("වෙනත් ක්‍රම", "மாற்று வழிகள்"),
    "Email Verification": ("ඊමේල් සත්‍යාපනය", "மின்னஞ்சல் சரிபார்ப்பு"),
    "Enter Email Verification Code": ("ඊමේල් සත්‍යාපන කේතය ඇතුළත් කරන්න", "மின்னஞ்சல் சரிபார்ப்புக் குறியீட்டை உள்ளிடவும்"),
    "Use a different email address": ("වෙනත් ඊමේල් ලිපිනයක් භාවිත කරන්න", "வேறு மின்னஞ்சல் முகவரியைப் பயன்படுத்தவும்"),
    "Sign In": ("පිවිසෙන්න", "உள்நுழையவும்"),
    "Enter Sign-In Code": ("පිවිසුම් කේතය ඇතුළත් කරන්න", "உள்நுழைவுக் குறியீட்டை உள்ளிடவும்"),
    "Password Reset": ("මුරපදය යළි සැකසීම", "கடவுச்சொல் மீட்டமைப்பு"),
    "Enter Password Reset Code": ("මුරපදය යළි සැකසීමේ කේතය ඇතුළත් කරන්න", "கடவுச்சொல் மீட்டமைப்புக் குறியீட்டை உள்ளிடவும்"),
    "Email Addresses": ("ඊමේල් ලිපින", "மின்னஞ்சல் முகவரிகள்"),
    "The following email addresses are associated with your account:": (
        "ඔබගේ ගිණුමට සම්බන්ධ ඊමේල් ලිපින:",
        "உங்கள் கணக்குடன் இணைக்கப்பட்ட மின்னஞ்சல் முகவரிகள்:",
    ),
    "Verified": ("සත්‍යාපිතයි", "சரிபார்க்கப்பட்டது"),
    "Unverified": ("සත්‍යාපනය කර නැත", "சரிபார்க்கப்படவில்லை"),
    "Primary": ("ප්‍රධාන", "முதன்மை"),
    "Make Primary": ("ප්‍රධාන කරන්න", "முதன்மையாக்கவும்"),
    "Re-send Verification": ("සත්‍යාපනය නැවත යවන්න", "சரிபார்ப்பை மீண்டும் அனுப்பவும்"),
    "Remove": ("ඉවත් කරන්න", "நீக்கவும்"),
    "Add Email Address": ("ඊමේල් ලිපිනයක් එක් කරන්න", "மின்னஞ்சல் முகவரியைச் சேர்க்கவும்"),
    "Add Email": ("ඊමේල් එක් කරන්න", "மின்னஞ்சலைச் சேர்க்கவும்"),
    "Do you really want to remove the selected email address?": (
        "තෝරාගත් ඊමේල් ලිපිනය ඇත්තටම ඉවත් කරන්නද?",
        "தேர்ந்தெடுத்த மின்னஞ்சல் முகவரியை உண்மையில் நீக்கவா?",
    ),
    "You are receiving this email because you or someone else tried to signup for an\naccount using email address:\n\n%(email)s\n\nHowever, an account using that email address already exists.  In case you have\nforgotten about this, please use the password forgotten procedure to recover\nyour account:\n\n%(password_reset_url)s": (
        "ඔබ හෝ වෙනත් අයෙක් පහත ඊමේල් ලිපිනයෙන් ගිණුමක් සෑදීමට උත්සාහ කළ නිසා ඔබට මෙම ඊමේල් පණිවිඩය ලැබේ:\n\n%(email)s\n\nනමුත් එම ඊමේල් ලිපිනයෙන් ගිණුමක් දැනටමත් ඇත. ඔබට එය අමතක වී ඇත්නම්, මුරපදය යළි සකසා ඔබගේ ගිණුමට පිවිසෙන්න:\n\n%(password_reset_url)s",
        "நீங்கள் அல்லது வேறொருவர் பின்வரும் மின்னஞ்சல் முகவரியில் கணக்கு உருவாக்க முயன்றதால் இந்த மின்னஞ்சல் உங்களுக்கு வருகிறது:\n\n%(email)s\n\nஆனால் அந்த முகவரியில் ஏற்கனவே ஒரு கணக்கு உள்ளது. அதை மறந்துவிட்டிருந்தால், கடவுச்சொல்லை மீட்டமைத்து உங்கள் கணக்கிற்குத் திரும்பவும்:\n\n%(password_reset_url)s",
    ),
    "Account Already Exists": ("ගිණුම දැනටමත් ඇත", "கணக்கு ஏற்கனவே உள்ளது"),
    "Hello from %(site_name)s!": ("%(site_name)s වෙතින් ආයුබෝවන්!", "%(site_name)s இலிருந்து வணக்கம்!"),
    "Thank you for using %(site_name)s!\n%(site_domain)s": (
        "%(site_name)s භාවිත කිරීම ගැන ස්තූතියි!\n%(site_domain)s",
        "%(site_name)s ஐப் பயன்படுத்தியதற்கு நன்றி!\n%(site_domain)s",
    ),
    "You are receiving this mail because the following change was made to your account:": (
        "ඔබගේ ගිණුමේ පහත වෙනස සිදු කළ නිසා ඔබට මෙම ඊමේල් පණිවිඩය ලැබේ:",
        "உங்கள் கணக்கில் பின்வரும் மாற்றம் செய்யப்பட்டதால் இந்த மின்னஞ்சல் உங்களுக்கு வருகிறது:",
    ),
    "If you do not recognize this change then please take proper security precautions immediately. The change to your account originates from:\n\n- IP address: %(ip)s\n- Browser: %(user_agent)s\n- Date: %(timestamp)s": (
        "ඔබ මෙම වෙනස හඳුනා නොගන්නේ නම්, වහාම ආරක්ෂක පියවර ගන්න. වෙනස සිදු වූයේ:\n\n- IP ලිපිනය: %(ip)s\n- බ්‍රවුසරය: %(user_agent)s\n- දිනය: %(timestamp)s",
        "இந்த மாற்றத்தை நீங்கள் அறியவில்லை என்றால், உடனே பாதுகாப்பு நடவடிக்கை எடுக்கவும். மாற்றம் வந்த இடம்:\n\n- IP முகவரி: %(ip)s\n- உலாவி: %(user_agent)s\n- தேதி: %(timestamp)s",
    ),
    "Your email has been changed from %(from_email)s to %(to_email)s.": (
        "ඔබගේ ඊමේල් ලිපිනය %(from_email)s සිට %(to_email)s ලෙස වෙනස් කර ඇත.",
        "உங்கள் மின்னஞ்சல் %(from_email)s இலிருந்து %(to_email)s ஆக மாற்றப்பட்டது.",
    ),
    "Email Changed": ("ඊමේල් ලිපිනය වෙනස් විය", "மின்னஞ்சல் மாற்றப்பட்டது"),
    "Your email has been confirmed.": ("ඔබගේ ඊමේල් ලිපිනය තහවුරු විය.", "உங்கள் மின்னஞ்சல் உறுதிப்படுத்தப்பட்டது."),
    "Email Confirmation": ("ඊමේල් තහවුරු කිරීම", "மின்னஞ்சல் உறுதிப்படுத்தல்"),
    "You're receiving this email because user %(user_display)s has given your email address to register an account on %(site_domain)s.": (
        "%(user_display)s %(site_domain)s හි ගිණුමක් ලියාපදිංචි කිරීමට ඔබගේ ඊමේල් ලිපිනය ලබා දුන් නිසා ඔබට මෙම පණිවිඩය ලැබේ.",
        "%(user_display)s %(site_domain)s இல் கணக்கைப் பதிவு செய்ய உங்கள் மின்னஞ்சல் முகவரியைக் கொடுத்ததால் இந்த மின்னஞ்சல் உங்களுக்கு வருகிறது.",
    ),
    "Your email verification code is listed below. Please enter it in your open browser window.": (
        "ඔබගේ ඊමේල් සත්‍යාපන කේතය පහත ඇත. එය ඔබ විවෘත කර ඇති බ්‍රවුසර කවුළුවේ ඇතුළත් කරන්න.",
        "உங்கள் மின்னஞ்சல் சரிபார்ப்புக் குறியீடு கீழே உள்ளது. திறந்திருக்கும் உலாவிச் சாளரத்தில் அதை உள்ளிடவும்.",
    ),
    "To confirm this is correct, go to %(activate_url)s": (
        "මෙය නිවැරදි බව තහවුරු කිරීමට %(activate_url)s වෙත යන්න",
        "இது சரி என்று உறுதிப்படுத்த %(activate_url)s க்குச் செல்லவும்",
    ),
    "Please Confirm Your Email Address": (
        "කරුණාකර ඔබගේ ඊමේල් ලිපිනය තහවුරු කරන්න",
        "தயவுசெய்து உங்கள் மின்னஞ்சல் முகவரியை உறுதிப்படுத்தவும்",
    ),
    "Email address %(deleted_email)s has been removed from your account.": (
        "%(deleted_email)s ඊමේල් ලිපිනය ඔබගේ ගිණුමෙන් ඉවත් කර ඇත.",
        "%(deleted_email)s மின்னஞ்சல் முகவரி உங்கள் கணக்கிலிருந்து நீக்கப்பட்டது.",
    ),
    "Email Removed": ("ඊමේල් ලිපිනය ඉවත් කළා", "மின்னஞ்சல் நீக்கப்பட்டது"),
    "Your sign-in code is listed below. Please enter it in your open browser window.": (
        "ඔබගේ පිවිසුම් කේතය පහත ඇත. එය ඔබ විවෘත කර ඇති බ්‍රවුසර කවුළුවේ ඇතුළත් කරන්න.",
        "உங்கள் உள்நுழைவுக் குறியீடு கீழே உள்ளது. திறந்திருக்கும் உலாவிச் சாளரத்தில் அதை உள்ளிடவும்.",
    ),
    "This mail can be safely ignored if you did not initiate this action.": (
        "මෙය ඔබ ආරම්භ නොකළේ නම්, මෙම ඊමේල් පණිවිඩය නොසලකා හරින්න.",
        "இதை நீங்கள் தொடங்கவில்லை என்றால் இந்த மின்னஞ்சலைப் புறக்கணிக்கலாம்.",
    ),
    "Sign-In Code": ("පිවිසුම් කේතය", "உள்நுழைவுக் குறியீடு"),
    "Your password has been changed.": ("ඔබගේ මුරපදය වෙනස් කර ඇත.", "உங்கள் கடவுச்சொல் மாற்றப்பட்டது."),
    "Password Changed": ("මුරපදය වෙනස් විය", "கடவுச்சொல் மாற்றப்பட்டது"),
    "Your password reset code is listed below. Please enter it in your open browser window.": (
        "ඔබගේ මුරපදය යළි සැකසීමේ කේතය පහත ඇත. එය ඔබ විවෘත කර ඇති බ්‍රවුසර කවුළුවේ ඇතුළත් කරන්න.",
        "உங்கள் கடவுச்சொல் மீட்டமைப்புக் குறியீடு கீழே உள்ளது. திறந்திருக்கும் உலாவிச் சாளரத்தில் அதை உள்ளிடவும்.",
    ),
    "Password Reset Code": ("මුරපදය යළි සැකසීමේ කේතය", "கடவுச்சொல் மீட்டமைப்புக் குறியீடு"),
    "You're receiving this email because you or someone else has requested a password reset for your user account.\nIt can be safely ignored if you did not request a password reset. Click the link below to reset your password.": (
        "ඔබ හෝ වෙනත් අයෙක් ඔබගේ ගිණුමේ මුරපදය යළි සැකසීමට ඉල්ලූ නිසා ඔබට මෙම පණිවිඩය ලැබේ.\nඔබ එය ඉල්ලුවේ නැත්නම් මෙය නොසලකා හරින්න. මුරපදය යළි සැකසීමට පහත සබැඳිය ක්ලික් කරන්න.",
        "நீங்கள் அல்லது வேறொருவர் உங்கள் கணக்கின் கடவுச்சொல்லை மீட்டமைக்கக் கோரியதால் இந்த மின்னஞ்சல் வருகிறது.\nநீங்கள் கோரவில்லை என்றால் இதைப் புறக்கணிக்கலாம். கடவுச்சொல்லை மீட்டமைக்கக் கீழே உள்ள இணைப்பைக் கிளிக் செய்யவும்.",
    ),
    "Password Reset Email": ("මුරපදය යළි සැකසීමේ ඊමේල්", "கடவுச்சொல் மீட்டமைப்பு மின்னஞ்சல்"),
    "Your password has been reset.": ("ඔබගේ මුරපදය යළි සකසා ඇත.", "உங்கள் கடவுச்சொல் மீட்டமைக்கப்பட்டது."),
    "Your password has been set.": ("ඔබගේ මුරපදය සකසා ඇත.", "உங்கள் கடவுச்சொல் அமைக்கப்பட்டது."),
    "Password Set": ("මුරපදය සකසා ඇත", "கடவுச்சொல் அமைக்கப்பட்டது"),
    "You are receiving this email because you, or someone else, tried to access an account with email %(email)s. However, we do not have any record of such an account in our database.": (
        "ඔබ හෝ වෙනත් අයෙක් %(email)s ඊමේල් ලිපිනයෙන් ගිණුමකට පිවිසීමට උත්සාහ කළ නිසා ඔබට මෙම පණිවිඩය ලැබේ. නමුත් එවැනි ගිණුමක් අපගේ වාර්තාවල නැත.",
        "நீங்கள் அல்லது வேறொருவர் %(email)s மின்னஞ்சலில் உள்ள கணக்கை அணுக முயன்றதால் இந்த மின்னஞ்சல் வருகிறது. ஆனால் அப்படி ஒரு கணக்கு எங்கள் பதிவுகளில் இல்லை.",
    ),
    "If it was you, you can sign up for an account using the link below.": (
        "එය ඔබ නම්, පහත සබැඳියෙන් ගිණුමක් සඳහා ලියාපදිංචි විය හැක.",
        "அது நீங்கள் என்றால், கீழே உள்ள இணைப்பில் கணக்கிற்குப் பதிவு செய்யலாம்.",
    ),
    "Unknown Account": ("නොදන්නා ගිණුම", "அறியப்படாத கணக்கு"),
    "Email Address": ("ඊමේල් ලිපිනය", "மின்னஞ்சல் முகவரி"),
    "Current email": ("වත්මන් ඊමේල් ලිපිනය", "தற்போதைய மின்னஞ்சல்"),
    "Changing to": ("වෙනස් කරන්නේ", "மாற்றப்படுவது"),
    "Your email address is still pending verification.": (
        "ඔබගේ ඊමේල් ලිපිනය තවමත් සත්‍යාපනය වෙමින් පවතී.",
        "உங்கள் மின்னஞ்சல் முகவரி இன்னும் சரிபார்ப்புக்குக் காத்திருக்கிறது.",
    ),
    "Cancel Change": ("වෙනස අවලංගු කරන්න", "மாற்றத்தை ரத்து செய்யவும்"),
    "Change to": ("මෙයට වෙනස් කරන්න", "இதற்கு மாற்றவும்"),
    "Change Email": ("ඊමේල් ලිපිනය වෙනස් කරන්න", "மின்னஞ்சலை மாற்றவும்"),
    "Confirm Email Address": ("ඊමේල් ලිපිනය තහවුරු කරන්න", "மின்னஞ்சல் முகவரியை உறுதிப்படுத்தவும்"),
    'Please confirm that <a href="mailto:%(email)s">%(email)s</a> is an email address for user %(user_display)s.': (
        '<a href="mailto:%(email)s">%(email)s</a> යනු %(user_display)s ගේ ඊමේල් ලිපිනය බව තහවුරු කරන්න.',
        '<a href="mailto:%(email)s">%(email)s</a> என்பது %(user_display)s இன் மின்னஞ்சல் முகவரி என்று உறுதிப்படுத்தவும்.',
    ),
    "Unable to confirm %(email)s because it is already confirmed by a different account.": (
        "%(email)s වෙනත් ගිණුමකින් දැනටමත් තහවුරු කර ඇති නිසා එය තහවුරු කළ නොහැක.",
        "%(email)s ஏற்கனவே வேறொரு கணக்கால் உறுதிப்படுத்தப்பட்டுள்ளதால் அதை உறுதிப்படுத்த முடியாது.",
    ),
    'This email confirmation link expired or is invalid. Please <a href="%(email_url)s">issue a new email confirmation request</a>.': (
        'මෙම තහවුරු කිරීමේ සබැඳිය කල් ඉකුත් වී හෝ වලංගු නැත. කරුණාකර <a href="%(email_url)s">නව තහවුරු කිරීමේ ඉල්ලීමක් යවන්න</a>.',
        'இந்த உறுதிப்படுத்தல் இணைப்பு காலாவதியானது அல்லது செல்லாதது. தயவுசெய்து <a href="%(email_url)s">புதிய உறுதிப்படுத்தல் கோரிக்கையை அனுப்பவும்</a>.',
    ),
    "If you have not created an account yet, then please %(link)ssign up%(end_link)s first.": (
        "ඔබට තවම ගිණුමක් නැත්නම්, පළමුව %(link)sලියාපදිංචි වන්න%(end_link)s.",
        "இன்னும் கணக்கு இல்லையென்றால், முதலில் %(link)sபதிவு செய்யவும்%(end_link)s.",
    ),
    "Sign Out": ("පිටවන්න", "வெளியேறவும்"),
    "Are you sure you want to sign out?": ("ඔබට ඇත්තටම පිටවීමට අවශ්‍යද?", "நிச்சயமாக வெளியேற விரும்புகிறீர்களா?"),
    "You cannot remove your primary email address (%(email)s).": (
        "ඔබගේ ප්‍රධාන ඊමේල් ලිපිනය (%(email)s) ඉවත් කළ නොහැක.",
        "உங்கள் முதன்மை மின்னஞ்சல் முகவரியை (%(email)s) நீக்க முடியாது.",
    ),
    "Confirmation email sent to %(email)s.": (
        "තහවුරු කිරීමේ ඊමේල් පණිවිඩය %(email)s වෙත යවන ලදී.",
        "உறுதிப்படுத்தல் மின்னஞ்சல் %(email)s க்கு அனுப்பப்பட்டது.",
    ),
    "You have confirmed %(email)s.": ("ඔබ %(email)s තහවුරු කළා.", "நீங்கள் %(email)s ஐ உறுதிப்படுத்தினீர்கள்."),
    "Removed email address %(email)s.": ("%(email)s ඊමේල් ලිපිනය ඉවත් කළා.", "%(email)s மின்னஞ்சல் முகவரி நீக்கப்பட்டது."),
    "Successfully signed in as %(name)s.": ("%(name)s ලෙස පිවිසුණා.", "%(name)s ஆக உள்நுழைந்தீர்கள்."),
    "You have signed out.": ("ඔබ පිටවුණා.", "நீங்கள் வெளியேறினீர்கள்."),
    "A sign-in code has been sent to %(recipient)s.": (
        "පිවිසුම් කේතයක් %(recipient)s වෙත යවන ලදී.",
        "உள்நுழைவுக் குறியீடு %(recipient)s க்கு அனுப்பப்பட்டது.",
    ),
    "Password successfully changed.": ("මුරපදය වෙනස් කළා.", "கடவுச்சொல் மாற்றப்பட்டது."),
    "Password successfully set.": ("මුරපදය සැකසුවා.", "கடவுச்சொல் அமைக்கப்பட்டது."),
    "Primary email address set.": ("ප්‍රධාන ඊමේල් ලිපිනය සැකසුවා.", "முதன்மை மின்னஞ்சல் முகவரி அமைக்கப்பட்டது."),
    "Change Password": ("මුරපදය වෙනස් කරන්න", "கடவுச்சொல்லை மாற்றவும்"),
    "Forgotten your password? Enter your email address below, and we'll send you an email allowing you to reset it.": (
        "මුරපදය අමතකද? ඔබගේ ඊමේල් ලිපිනය ඇතුළත් කරන්න; එය යළි සැකසීමට අපි ඊමේල් පණිවිඩයක් එවන්නෙමු.",
        "கடவுச்சொல்லை மறந்துவிட்டீர்களா? உங்கள் மின்னஞ்சல் முகவரியை உள்ளிடவும்; அதை மீட்டமைக்க ஒரு மின்னஞ்சல் அனுப்புவோம்.",
    ),
    "Reset My Password": ("මගේ මුරපදය යළි සකසන්න", "என் கடவுச்சொல்லை மீட்டமைக்கவும்"),
    "Please contact us if you have any trouble resetting your password.": (
        "මුරපදය යළි සැකසීමේ ගැටලුවක් ඇත්නම් අප අමතන්න.",
        "கடவுச்சொல்லை மீட்டமைப்பதில் சிக்கல் இருந்தால் எங்களைத் தொடர்புகொள்ளவும்.",
    ),
    "We have sent you an email. If you have not received it please check your spam folder. Otherwise contact us if you do not receive it in a few minutes.": (
        "අපි ඔබට ඊමේල් පණිවිඩයක් එව්වා. එය නොලැබුණේ නම් spam ෆෝල්ඩරය පරීක්ෂා කරන්න. මිනිත්තු කිහිපයකින් නොලැබුණොත් අප අමතන්න.",
        "உங்களுக்கு ஒரு மின்னஞ்சல் அனுப்பியுள்ளோம். கிடைக்கவில்லை என்றால் spam கோப்புறையைப் பார்க்கவும். சில நிமிடங்களில் கிடைக்கவில்லை என்றால் எங்களைத் தொடர்புகொள்ளவும்.",
    ),
    "Bad Token": ("වලංගු නොවන සබැඳිය", "செல்லாத இணைப்பு"),
    'The password reset link was invalid, possibly because it has already been used.  Please request a <a href="%(passwd_reset_url)s">new password reset</a>.': (
        'මුරපදය යළි සැකසීමේ සබැඳිය වලංගු නැත; එය දැනටමත් භාවිත කර තිබිය හැක. කරුණාකර <a href="%(passwd_reset_url)s">නව සබැඳියක් ඉල්ලන්න</a>.',
        'கடவுச்சொல் மீட்டமைப்பு இணைப்பு செல்லாதது; ஏற்கனவே பயன்படுத்தப்பட்டிருக்கலாம். தயவுசெய்து <a href="%(passwd_reset_url)s">புதிய இணைப்பைக் கோரவும்</a>.',
    ),
    "Your password is now changed.": ("ඔබගේ මුරපදය දැන් වෙනස් කර ඇත.", "உங்கள் கடவுச்சொல் இப்போது மாற்றப்பட்டது."),
    "Set Password": ("මුරපදය සකසන්න", "கடவுச்சொல்லை அமைக்கவும்"),
    "Enter your password:": ("ඔබගේ මුරපදය ඇතුළත් කරන්න:", "உங்கள் கடவுச்சொல்லை உள்ளிடவும்:"),
    "You will receive a special code for a password-free sign-in.": (
        "මුරපදයක් නැතිව පිවිසීමට ඔබට විශේෂ කේතයක් ලැබේ.",
        "கடவுச்சொல் இல்லாமல் உள்நுழைய உங்களுக்கு ஒரு சிறப்புக் குறியீடு கிடைக்கும்.",
    ),
    "Request Code": ("කේතයක් ඉල්ලන්න", "குறியீட்டைக் கோரவும்"),
    "Other sign-in options": ("වෙනත් පිවිසුම් ක්‍රම", "பிற உள்நுழைவு வழிகள்"),
    "Signup": ("ලියාපදිංචිය", "பதிவு"),
    "Sign Up": ("ලියාපදිංචි වන්න", "பதிவு செய்யவும்"),
    "Already have an account? Then please %(link)ssign in%(end_link)s.": (
        "දැනටමත් ගිණුමක් තිබේද? එසේ නම් %(link)sපිවිසෙන්න%(end_link)s.",
        "ஏற்கனவே கணக்கு உள்ளதா? அப்படியானால் %(link)sஉள்நுழையவும்%(end_link)s.",
    ),
    "Sign Up Closed": ("ලියාපදිංචිය වසා ඇත", "பதிவு மூடப்பட்டுள்ளது"),
    "We are sorry, but the sign up is currently closed.": (
        "කණගාටුයි, ලියාපදිංචිය දැනට වසා ඇත.",
        "மன்னிக்கவும், பதிவு தற்போது மூடப்பட்டுள்ளது.",
    ),
    "Note": ("සටහන", "குறிப்பு"),
    "You are already logged in as %(user_display)s.": (
        "ඔබ දැනටමත් %(user_display)s ලෙස පිවිස ඇත.",
        "நீங்கள் ஏற்கனவே %(user_display)s ஆக உள்நுழைந்துள்ளீர்கள்.",
    ),
    "Warning:": ("අවවාදයයි:", "எச்சரிக்கை:"),
    "You currently do not have any email address set up. You should really add an email address so you can receive notifications, reset your password, etc.": (
        "ඔබට දැනට ඊමේල් ලිපිනයක් නැත. දැනුම්දීම් ලබා ගැනීමට සහ මුරපදය යළි සැකසීමට ඊමේල් ලිපිනයක් එක් කරන්න.",
        "உங்களிடம் தற்போது மின்னஞ்சல் முகவரி இல்லை. அறிவிப்புகளைப் பெறவும் கடவுச்சொல்லை மீட்டமைக்கவும் ஒரு மின்னஞ்சல் முகவரியைச் சேர்க்கவும்.",
    ),
    "Verify Your Email Address": ("ඔබගේ ඊමේල් ලිපිනය සත්‍යාපනය කරන්න", "உங்கள் மின்னஞ்சல் முகவரியைச் சரிபார்க்கவும்"),
    "We have sent an email to you for verification. Follow the link provided to finalize the signup process. If you do not see the verification email in your main inbox, check your spam folder. Please contact us if you do not receive the verification email within a few minutes.": (
        "සත්‍යාපනය සඳහා අපි ඔබට ඊමේල් පණිවිඩයක් එව්වා. ලියාපදිංචිය අවසන් කිරීමට එහි ඇති සබැඳිය අනුගමනය කරන්න. එය ප්‍රධාන inbox එකේ නැත්නම් spam ෆෝල්ඩරය පරීක්ෂා කරන්න. මිනිත්තු කිහිපයකින් නොලැබුණොත් අප අමතන්න.",
        "சரிபார்ப்புக்காக உங்களுக்கு ஒரு மின்னஞ்சல் அனுப்பியுள்ளோம். பதிவை முடிக்க அதில் உள்ள இணைப்பைப் பின்பற்றவும். முதன்மை inbox இல் இல்லை என்றால் spam கோப்புறையைப் பார்க்கவும். சில நிமிடங்களில் கிடைக்கவில்லை என்றால் எங்களைத் தொடர்புகொள்ளவும்.",
    ),
    "This part of the site requires us to verify that\nyou are who you claim to be. For this purpose, we require that you\nverify ownership of your email address. ": (
        "වෙබ් අඩවියේ මෙම කොටසට පිවිසීමට ඔබ කවුදැයි අපට තහවුරු කළ යුතුයි. ඒ සඳහා ඔබගේ ඊමේල් ලිපිනය ඔබගේ බව සත්‍යාපනය කරන්න. ",
        "தளத்தின் இந்தப் பகுதிக்கு நீங்கள் யார் என்பதை உறுதிப்படுத்த வேண்டும். அதற்காக உங்கள் மின்னஞ்சல் முகவரி உங்களுடையது என்பதைச் சரிபார்க்கவும். ",
    ),
    "We have sent an email to you for\nverification. Please click on the link inside that email. If you do not see the verification email in your main inbox, check your spam folder. Otherwise\ncontact us if you do not receive it within a few minutes.": (
        "සත්‍යාපනය සඳහා අපි ඔබට ඊමේල් පණිවිඩයක් එව්වා. එහි ඇති සබැඳිය ක්ලික් කරන්න. එය ප්‍රධාන inbox එකේ නැත්නම් spam ෆෝල්ඩරය පරීක්ෂා කරන්න. මිනිත්තු කිහිපයකින් නොලැබුණොත් අප අමතන්න.",
        "சரிபார்ப்புக்காக உங்களுக்கு ஒரு மின்னஞ்சல் அனுப்பியுள்ளோம். அதில் உள்ள இணைப்பைக் கிளிக் செய்யவும். முதன்மை inbox இல் இல்லை என்றால் spam கோப்புறையைப் பார்க்கவும். சில நிமிடங்களில் கிடைக்கவில்லை என்றால் எங்களைத் தொடர்புகொள்ளவும்.",
    ),
    '<strong>Note:</strong> you can still <a href="%(email_url)s">change your email address</a>.': (
        '<strong>සටහන:</strong> ඔබට තවමත් <a href="%(email_url)s">ඊමේල් ලිපිනය වෙනස් කළ හැක</a>.',
        '<strong>குறிப்பு:</strong> நீங்கள் இன்னும் <a href="%(email_url)s">மின்னஞ்சல் முகவரியை மாற்றலாம்</a>.',
    ),
    "Two-Factor Authentication": ("ද්විපියවර පිවිසුම", "இரு-படி உள்நுழைவு"),
    "Your account is protected by two-factor authentication. Please enter an authenticator code:": (
        "ඔබගේ ගිණුම ද්විපියවර පිවිසුමෙන් ආරක්ෂිතයි. කරුණාකර සත්‍යාපන යෙදුමේ කේතය ඇතුළත් කරන්න:",
        "உங்கள் கணக்கு இரு-படி உள்நுழைவால் பாதுகாக்கப்பட்டுள்ளது. அங்கீகரிப்புச் செயலியின் குறியீட்டை உள்ளிடவும்:",
    ),
    "A new set of Two-Factor Authentication recovery codes has been generated.": (
        "ද්විපියවර පිවිසුම සඳහා නව ප්‍රතිසාධන කේත කට්ටලයක් සෑදුවා.",
        "இரு-படி உள்நுழைவுக்கான புதிய மீட்புக் குறியீடுகள் உருவாக்கப்பட்டன.",
    ),
    "New Recovery Codes Generated": ("නව ප්‍රතිසාධන කේත සෑදුවා", "புதிய மீட்புக் குறியீடுகள் உருவாக்கப்பட்டன"),
    "Authenticator app activated.": ("සත්‍යාපන යෙදුම ක්‍රියාත්මක කළා.", "அங்கீகரிப்புச் செயலி இயக்கப்பட்டது."),
    "Authenticator App Activated": ("සත්‍යාපන යෙදුම ක්‍රියාත්මකයි", "அங்கீகரிப்புச் செயலி இயக்கப்பட்டது"),
    "Authenticator app deactivated.": ("සත්‍යාපන යෙදුම අක්‍රිය කළා.", "அங்கீகரிப்புச் செயலி முடக்கப்பட்டது."),
    "Authenticator App Deactivated": ("සත්‍යාපන යෙදුම අක්‍රියයි", "அங்கீகரிப்புச் செயலி முடக்கப்பட்டது"),
    "Authenticator App": ("සත්‍යාපන යෙදුම", "அங்கீகரிப்புச் செயலி"),
    "Authentication using an authenticator app is active.": (
        "සත්‍යාපන යෙදුමෙන් පිවිසීම ක්‍රියාත්මකයි.",
        "அங்கீகரிப்புச் செயலி மூலம் உள்நுழைவு இயக்கத்தில் உள்ளது.",
    ),
    "An authenticator app is not active.": ("සත්‍යාපන යෙදුමක් ක්‍රියාත්මක නැත.", "அங்கீகரிப்புச் செயலி இயக்கத்தில் இல்லை."),
    "Deactivate": ("අක්‍රිය කරන්න", "முடக்கவும்"),
    "Activate": ("ක්‍රියාත්මක කරන්න", "இயக்கவும்"),
    "Manage": ("කළමනාකරණය", "நிர்வகிக்கவும்"),
    "Add": ("එක් කරන්න", "சேர்க்கவும்"),
    "Recovery Codes": ("ප්‍රතිසාධන කේත", "மீட்புக் குறியீடுகள்"),
    "There is %(unused_count)s out of %(total_count)s recovery codes available.": (
        "ප්‍රතිසාධන කේත %(total_count)sන් %(unused_count)sක් භාවිතයට ඇත.",
        "%(total_count)s மீட்புக் குறியீடுகளில் %(unused_count)s கிடைக்கின்றன.",
    ),
    "No recovery codes set up.": ("ප්‍රතිසාධන කේත සකසා නැත.", "மீட்புக் குறியீடுகள் அமைக்கப்படவில்லை."),
    "View": ("බලන්න", "பார்க்கவும்"),
    "Download": ("බාගන්න", "பதிவிறக்கவும்"),
    "Generate": ("සාදන්න", "உருவாக்கவும்"),
    "A new set of recovery codes has been generated.": (
        "නව ප්‍රතිසාධන කේත කට්ටලයක් සෑදුවා.",
        "புதிய மீட்புக் குறியீடுகள் உருவாக்கப்பட்டன.",
    ),
    "Enter an authenticator code:": ("සත්‍යාපන යෙදුමේ කේතය ඇතුළත් කරන්න:", "அங்கீகரிப்புச் செயலியின் குறியீட்டை உள்ளிடவும்:"),
    "You are about to generate a new set of recovery codes for your account.": (
        "ඔබ ඔබගේ ගිණුම සඳහා නව ප්‍රතිසාධන කේත කට්ටලයක් සෑදීමට යයි.",
        "உங்கள் கணக்கிற்குப் புதிய மீட்புக் குறியீடுகளை உருவாக்கப் போகிறீர்கள்.",
    ),
    "This action will invalidate your existing codes.": (
        "මෙයින් ඔබගේ පවතින කේත අවලංගු වේ.",
        "இது உங்கள் தற்போதைய குறியீடுகளைச் செல்லாததாக்கும்.",
    ),
    "Are you sure?": ("ඔබට විශ්වාසද?", "உறுதியாக உள்ளீர்களா?"),
    "Unused codes": ("භාවිත නොකළ කේත", "பயன்படுத்தாத குறியீடுகள்"),
    "Download codes": ("කේත බාගන්න", "குறியீடுகளைப் பதிவிறக்கவும்"),
    "Generate new codes": ("නව කේත සාදන්න", "புதிய குறியீடுகளை உருவாக்கவும்"),
    "I have saved my recovery codes": ("මම මගේ ප්‍රතිසාධන කේත සුරක්ෂිතව තබා ගත්තා", "என் மீட்புக் குறியீடுகளைச் சேமித்துவிட்டேன்"),
    "Activate Authenticator App": ("සත්‍යාපන යෙදුම ක්‍රියාත්මක කරන්න", "அங்கீகரிப்புச் செயலியை இயக்கவும்"),
    "To protect your account with two-factor authentication, scan the QR code below with your authenticator app. Then, input the verification code generated by the app below.": (
        "ද්විපියවර පිවිසුමෙන් ඔබගේ ගිණුම ආරක්ෂා කිරීමට, පහත QR කේතය ඔබගේ සත්‍යාපන යෙදුමෙන් ස්කෑන් කරන්න. ඉන්පසු යෙදුම පෙන්වන කේතය පහත ඇතුළත් කරන්න.",
        "இரு-படி உள்நுழைவால் உங்கள் கணக்கைப் பாதுகாக்க, கீழே உள்ள QR குறியீட்டை உங்கள் அங்கீகரிப்புச் செயலியால் ஸ்கேன் செய்யவும். பின்னர் செயலி காட்டும் குறியீட்டைக் கீழே உள்ளிடவும்.",
    ),
    "Authenticator secret": ("සත්‍යාපන යෙදුමේ රහස් යතුර", "அங்கீகரிப்புச் செயலியின் இரகசியத் திறவுகோல்"),
    "You can store this secret and use it to reinstall your authenticator app at a later time.": (
        "පසුව සත්‍යාපන යෙදුම නැවත ස්ථාපනය කිරීමට මෙම රහස් යතුර සුරක්ෂිතව තබා ගත හැක.",
        "பின்னர் அங்கீகரிப்புச் செயலியை மீண்டும் நிறுவ இந்த இரகசியத் திறவுகோலைச் சேமித்து வைக்கலாம்.",
    ),
    "Deactivate Authenticator App": ("සත්‍යාපන යෙදුම අක්‍රිය කරන්න", "அங்கீகரிப்புச் செயலியை முடக்கவும்"),
    "You are about to deactivate authenticator app based authentication. Are you sure?": (
        "ඔබ සත්‍යාපන යෙදුමෙන් පිවිසීම අක්‍රිය කිරීමට යයි. ඔබට විශ්වාසද?",
        "அங்கீகரிப்புச் செயலி மூலம் உள்நுழைவை முடக்கப் போகிறீர்கள். உறுதியாக உள்ளீர்களா?",
    ),
    "Trust this Browser?": ("මෙම බ්‍රවුසරය විශ්වාස කරන්නද?", "இந்த உலாவியை நம்பவா?"),
    "If you choose to trust this browser, you will not be asked for a verification code the next time you sign in.": (
        "මෙම බ්‍රවුසරය විශ්වාස කළොත්, ඊළඟ වර පිවිසෙන විට සත්‍යාපන කේතයක් නොඉල්ලයි.",
        "இந்த உலாவியை நம்பினால், அடுத்த முறை உள்நுழையும்போது சரிபார்ப்புக் குறியீடு கேட்கப்படாது.",
    ),
    "Trust for %(period)s": ("%(period)s විශ්වාස කරන්න", "%(period)s நம்பவும்"),
    "Don't Trust": ("විශ්වාස නොකරන්න", "நம்ப வேண்டாம்"),
}

# Plural strings: msgid -> ((si singular, si plural), (ta singular, ta plural))
PLURALS: dict[str, tuple[tuple[str, str], tuple[str, str]]] = {
    "There is %(unused_count)s out of %(total_count)s recovery codes available.": (
        (
            "ප්‍රතිසාධන කේත %(total_count)sන් %(unused_count)sක් භාවිතයට ඇත.",
            "ප්‍රතිසාධන කේත %(total_count)sන් %(unused_count)sක් භාවිතයට ඇත.",
        ),
        (
            "%(total_count)s மீட்புக் குறியீடுகளில் %(unused_count)s கிடைக்கிறது.",
            "%(total_count)s மீட்புக் குறியீடுகளில் %(unused_count)s கிடைக்கின்றன.",
        ),
    ),
}

# Context-specific strings: (msgctxt, msgid) -> (si, ta)
CONTEXT: dict[tuple[str, str], tuple[str, str]] = {
    ("field label", "Login"): ("පිවිසුම", "உள்நுழைவு"),
}
