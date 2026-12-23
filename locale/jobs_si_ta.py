"""Sinhala and Tamil for Phase 5: alerts, reminders, emails and browser notifications. Merged by
scripts/build_translations.py; terms follow docs/glossary.md."""

TR: dict[str, tuple[str, str]] = {
    "You will no longer get event emails.": ("ඔබට තවදුරටත් වැඩසටහන් ඊමේල් නොලැබේ.", "இனி உங்களுக்கு நிகழ்வு மின்னஞ்சல்கள் வராது."),
    "New food near you: %(food)s": ("ඔබ අසල නව ආහාර: %(food)s", "உங்கள் அருகில் புதிய உணவு: %(food)s"),
    "%(qty)s %(unit)s in %(area)s, %(district)s. Request it before it is gone.": (
        "%(area)s, %(district)s හි %(unit)s %(qty)sක්. අවසන් වීමට පෙර ඉල්ලන්න.",
        "%(area)s, %(district)s இல் %(qty)s %(unit)s. தீர்வதற்குள் கோரவும்.",
    ),
    "%(who)s is waiting for your answer": ("%(who)s ඔබගේ පිළිතුර බලාපොරොත්තුවෙන් සිටී", "%(who)s உங்கள் பதிலுக்காகக் காத்திருக்கிறார்"),
    "%(qty)s %(unit)s of %(food)s is held for them until you accept or decline.": (
        "ඔබ පිළිගන්නා හෝ ප්‍රතික්ෂේප කරන තුරු %(food)s %(unit)s %(qty)sක් ඔවුන් වෙනුවෙන් වෙන් කර ඇත.",
        "நீங்கள் ஏற்கும் அல்லது நிராகரிக்கும் வரை %(food)s %(qty)s %(unit)s அவர்களுக்காக ஒதுக்கப்பட்டுள்ளது.",
    ),
    "Collect your food soon": ("ඔබගේ ආහාර ඉක්මනින් ලබා ගන්න", "உங்கள் உணவை விரைவில் பெறவும்"),
    "%(food)s expires in less than an hour. Arrange the pickup with the donor now.": (
        "%(food)s පැයකටත් අඩු කාලයකින් කල් ඉකුත් වේ. දැන්ම දායකයා සමඟ ලබා ගැනීම සකස් කරන්න.",
        "%(food)s ஒரு மணி நேரத்துக்குள் காலாவதியாகும். இப்போதே நன்கொடையாளருடன் எடுத்தலை ஏற்பாடு செய்யவும்.",
    ),
    "Your event starts in an hour": ("ඔබගේ වැඩසටහන පැයකින් ආරම්භ වේ", "உங்கள் நிகழ்வு ஒரு மணி நேரத்தில் தொடங்கும்"),
    "Your event is starting": ("ඔබගේ වැඩසටහන දැන් ආරම්භ වේ", "உங்கள் நிகழ்வு இப்போது தொடங்குகிறது"),
    "%(event)s at %(place)s.": ("%(place)s හි %(event)s.", "%(place)s இல் %(event)s."),
    "Turn off on this device": ("මෙම උපාංගයේ නවත්වන්න", "இந்தச் சாதனத்தில் அணைக்கவும்"),
    "Turn on for this device": ("මෙම උපාංගය සඳහා සක්‍රිය කරන්න", "இந்தச் சாதனத்துக்கு இயக்கவும்"),
    "Notifications are blocked for this site in your browser settings.": (
        "ඔබගේ බ්‍රවුසර සැකසුම්වල මෙම වෙබ් අඩවියට දැනුම්දීම් අවහිර කර ඇත.",
        "உங்கள் உலாவி அமைப்புகளில் இந்தத் தளத்துக்கு அறிவிப்புகள் தடுக்கப்பட்டுள்ளன.",
    ),
    "This browser cannot show notifications. On iPhone, add the site to your home screen first.": (
        "මෙම බ්‍රවුසරයට දැනුම්දීම් පෙන්විය නොහැක. iPhone හි, පළමුව වෙබ් අඩවිය ඔබගේ මුල් තිරයට එක් කරන්න.",
        "இந்த உலாவியால் அறிவிப்புகளைக் காட்ட முடியாது. iPhone இல், முதலில் தளத்தை முகப்புத் திரையில் சேர்க்கவும்.",
    ),
    "Browser notifications": ("බ්‍රවුසර දැනුම්දීම්", "உலாவி அறிவிப்புகள்"),
    "Get your notifications on this device even when the site is closed. Each phone or computer is turned on separately.": (
        "වෙබ් අඩවිය වසා ඇති විටද මෙම උපාංගයේ ඔබගේ දැනුම්දීම් ලබාගන්න. සෑම දුරකථනයක්ම හෝ පරිගණකයක්ම වෙන වෙනම සක්‍රිය කළ යුතුය.",
        "தளம் மூடியிருக்கும்போதும் இந்தச் சாதனத்தில் அறிவிப்புகளைப் பெறவும். ஒவ்வொரு கைபேசியையும் கணினியையும் தனித்தனியாக இயக்க வேண்டும்.",
    ),
    "Open Sharing Excess": ("Sharing Excess විවෘත කරන්න", "Sharing Excess ஐத் திறக்கவும்"),
    "You get this email because of your account on Sharing Excess.": (
        "Sharing Excess හි ඔබගේ ගිණුම නිසා ඔබට මෙම ඊමේල් ලැබේ.",
        "Sharing Excess இல் உள்ள உங்கள் கணக்கின் காரணமாக இந்த மின்னஞ்சல் உங்களுக்கு வருகிறது.",
    ),
    "Choose which emails you get": ("ඔබට ලැබෙන ඊමේල් තෝරන්න", "நீங்கள் பெறும் மின்னஞ்சல்களைத் தேர்ந்தெடுக்கவும்"),
    "Sharing Excess · Handovers completed: %(total)s": (
        "Sharing Excess · සම්පූර්ණ කළ භාරදීම්: %(total)s",
        "Sharing Excess · நிறைவுற்ற ஒப்படைப்புகள்: %(total)s",
    ),
    "Thank you, %(name)s": ("ස්තුතියි, %(name)s", "நன்றி, %(name)s"),
    "Handovers completed last week: %(total)s. Thank you for sharing with people nearby.": (
        "පසුගිය සතියේ සම්පූර්ණ කළ භාරදීම්: %(total)s. අසල සිටින අය සමඟ බෙදාගැනීම ගැන ඔබට ස්තුතියි.",
        "கடந்த வாரம் நிறைவுற்ற ஒப்படைப்புகள்: %(total)s. அருகிலுள்ளவர்களுடன் பகிர்ந்ததற்கு நன்றி.",
    ),
    "Open your dashboard": ("ඔබගේ උපකරණ පුවරුව විවෘත කරන්න", "உங்கள் கட்டுப்பாட்டுப் பலகையைத் திறக்கவும்"),
    "Photos (optional)": ("ඡායාරූප (අත්‍යවශ්‍ය නොවේ)", "புகைப்படங்கள் (விருப்பத்தேர்வு)"),
    "Up to 3. They are made smaller and location data is removed.": (
        "3ක් දක්වා. ඒවා කුඩා කර ස්ථාන දත්ත ඉවත් කෙරේ.",
        "3 வரை. அவை சிறிதாக்கப்பட்டு இருப்பிடத் தரவு அகற்றப்படும்.",
    ),
    "An event can have up to %(count)s photos.": (
        "වැඩසටහනකට ඡායාරූප %(count)sක් දක්වා තිබිය හැක.",
        "ஒரு நிகழ்வுக்கு %(count)s புகைப்படங்கள் வரை இருக்கலாம்.",
    ),
    "Photo %(n)s of the event": ("වැඩසටහනේ ඡායාරූපය %(n)s", "நிகழ்வின் புகைப்படம் %(n)s"),
    "browser subscription": ("බ්‍රවුසර දායකත්වය", "உலாவிச் சந்தா"),
    "browser subscriptions": ("බ්‍රවුසර දායකත්ව", "உலாவிச் சந்தாக்கள்"),
}

# Changes and removals that people waiting on food or an event are told about.
TR.update(
    {
        "An event you joined has changed": ("ඔබ එක්වූ වැඩසටහනක් වෙනස් වී ඇත", "நீங்கள் இணைந்த நிகழ்வு மாற்றப்பட்டுள்ளது"),
        "%(event)s. Check the new time and place.": (
            "%(event)s. නව වේලාව සහ ස්ථානය බලන්න.",
            "%(event)s. புதிய நேரத்தையும் இடத்தையும் பாருங்கள்.",
        ),
        "The pickup details changed": ("ලබා ගැනීමේ විස්තර වෙනස් වී ඇත", "எடுத்தல் விவரங்கள் மாற்றப்பட்டுள்ளன"),
        "%(food)s. Open your request to see the new address and time.": (
            "%(food)s. නව ලිපිනය සහ වේලාව බැලීමට ඔබගේ ඉල්ලීම විවෘත කරන්න.",
            "%(food)s. புதிய முகவரியையும் நேரத்தையும் பார்க்க உங்கள் கோரிக்கையைத் திறக்கவும்.",
        ),
        "Food you asked for was removed": ("ඔබ ඉල්ලූ ආහාර ඉවත් කර ඇත", "நீங்கள் கோரிய உணவு அகற்றப்பட்டது"),
        "The admin removed %(food)s, so your request has ended.": (
            "පරිපාලක %(food)s ඉවත් කළ බැවින් ඔබගේ ඉල්ලීම අවසන් විය.",
            "நிர்வாகி %(food)s ஐ அகற்றியதால் உங்கள் கோரிக்கை முடிவடைந்தது.",
        ),
        "This person can no longer receive food. Please decline the request.": (
            "මෙම පුද්ගලයාට තවදුරටත් ආහාර ලබාගත නොහැක. කරුණාකර ඉල්ලීම ප්‍රතික්ෂේප කරන්න.",
            "இந்த நபரால் இனி உணவைப் பெற முடியாது. கோரிக்கையை நிராகரிக்கவும்.",
        ),
        "This event has already taken place, so its date cannot be changed.": (
            "මෙම වැඩසටහන දැනටමත් පවත්වා ඇති බැවින් එහි දිනය වෙනස් කළ නොහැක.",
            "இந்த நிகழ்வு ஏற்கனவே நடந்துவிட்டதால் அதன் தேதியை மாற்ற முடியாது.",
        ),
    }
)

# Confirming an address for event emails.
TR.update(
    {
        "confirmed": ("තහවුරු කළ දිනය", "உறுதிப்படுத்திய நாள்"),
        "confirmation sent": ("තහවුරු කිරීමේ ඊමේල් යැවූ දිනය", "உறுதிப்படுத்தல் அனுப்பப்பட்டது"),
        "Confirm your event emails": ("වැඩසටහන් ඊමේල් තහවුරු කරන්න", "நிகழ்வு மின்னஞ்சல்களை உறுதிப்படுத்தவும்"),
        "Check your email and open the link to confirm. If this address already gets event emails, there is nothing more to do.": (
            "තහවුරු කිරීමට ඔබගේ ඊමේල් බලා සබැඳිය විවෘත කරන්න. මෙම ලිපිනයට දැනටමත් වැඩසටහන් ඊමේල් ලැබේ නම්, තවත් කළ යුතු දෙයක් නැත.",
            "உறுதிப்படுத்த உங்கள் மின்னஞ்சலைப் பார்த்து இணைப்பைத் திறக்கவும். இந்த முகவரிக்கு ஏற்கனவே நிகழ்வு மின்னஞ்சல்கள் வருகின்றன என்றால், வேறு எதுவும் செய்யத் தேவையில்லை.",
        ),
        "That link has expired or is not valid. Subscribe again to get a new one.": (
            "එම සබැඳිය කල් ඉකුත් වී ඇත, නැතහොත් වලංගු නැත. නව සබැඳියක් ලැබීමට නැවත දායක වන්න.",
            "அந்த இணைப்பு காலாவதியாகிவிட்டது அல்லது செல்லாது. புதிய இணைப்பைப் பெற மீண்டும் சந்தா செய்யவும்.",
        ),
        "Confirmed. We will email you when an NGO publishes a new event.": (
            "තහවුරු කළා. රාජ්‍ය නොවන සංවිධානයක් නව වැඩසටහනක් පළ කළ විට අපි ඔබට ඊමේල් කරන්නෙමු.",
            "உறுதிப்படுத்தப்பட்டது. ஒரு அரச சார்பற்ற நிறுவனம் புதிய நிகழ்வை வெளியிடும்போது உங்களுக்கு மின்னஞ்சல் அனுப்புவோம்.",
        ),
        "Send an email to %(email)s when an NGO publishes a new event?": (
            "රාජ්‍ය නොවන සංවිධානයක් නව වැඩසටහනක් පළ කළ විට %(email)s වෙත ඊමේල් කරන්නද?",
            "ஒரு அரச சார்பற்ற நிறுவனம் புதிய நிகழ்வை வெளியிடும்போது %(email)s க்கு மின்னஞ்சல் அனுப்பவா?",
        ),
        "If you did not ask for this, close this page. Nothing will be sent.": (
            "ඔබ මෙය ඉල්ලා නැත්නම්, මෙම පිටුව වසන්න. කිසිවක් නොයවනු ඇත.",
            "நீங்கள் இதைக் கேட்கவில்லை என்றால், இந்தப் பக்கத்தை மூடவும். எதுவும் அனுப்பப்படாது.",
        ),
        "Someone, we hope you, asked for an email from Sharing Excess when an NGO publishes a new event.": (
            "රාජ්‍ය නොවන සංවිධානයක් නව වැඩසටහනක් පළ කළ විට Sharing Excess වෙතින් ඊමේල් ලැබීමට කෙනෙකු (ඔබ යැයි අපි සිතමු) ඉල්ලා ඇත.",
            "ஒரு அரச சார்பற்ற நிறுவனம் புதிய நிகழ்வை வெளியிடும்போது Sharing Excess இலிருந்து மின்னஞ்சல் பெற ஒருவர் (நீங்கள் என நம்புகிறோம்) கேட்டுள்ளார்.",
        ),
        "Open this link and press Confirm:": (
            "මෙම සබැඳිය විවෘත කර තහවුරු කරන්න බොත්තම ඔබන්න:",
            "இந்த இணைப்பைத் திறந்து உறுதிப்படுத்தவும் என்பதை அழுத்தவும்:",
        ),
        "Confirm my email": ("මගේ ඊමේල් තහවුරු කරන්න", "எனது மின்னஞ்சலை உறுதிப்படுத்தவும்"),
        "The link works for %(days)s days. If you did not ask for this, ignore this email and nothing more will be sent.": (
            "සබැඳිය දින %(days)sක් වලංගුයි. ඔබ මෙය ඉල්ලා නැත්නම්, මෙම ඊමේල් නොසලකා හරින්න; තවත් කිසිවක් නොයවනු ඇත.",
            "இணைப்பு %(days)s நாட்களுக்குச் செல்லுபடியாகும். நீங்கள் இதைக் கேட்கவில்லை என்றால், இந்த மின்னஞ்சலைப் புறக்கணிக்கவும்; வேறு எதுவும் அனுப்பப்படாது.",
        ),
        "One email when an NGO publishes a new event. We first send a link to confirm your address. Unsubscribe any time.": (
            "රාජ්‍ය නොවන සංවිධානයක් නව වැඩසටහනක් පළ කළ විට එක් ඊමේල් පණිවිඩයක්. පළමුව ඔබගේ ලිපිනය තහවුරු කිරීමට සබැඳියක් යවමු. ඕනෑම වේලාවක දායකත්වයෙන් ඉවත් විය හැක.",
            "ஒரு அரச சார்பற்ற நிறுவனம் புதிய நிகழ்வை வெளியிடும்போது ஒரு மின்னஞ்சல். முதலில் உங்கள் முகவரியை உறுதிப்படுத்த ஓர் இணைப்பை அனுப்புவோம். எப்போது வேண்டுமானாலும் விலகலாம்.",
        ),
        "Event email addresses: until you unsubscribe. An address that is not confirmed is removed after 7 days.": (
            "වැඩසටහන් ඊමේල් ලිපින: ඔබ දායකත්වය නවත්වන තුරු. තහවුරු නොකළ ලිපිනයක් දින 7කට පසු ඉවත් කෙරේ.",
            "நிகழ்வு மின்னஞ்சல் முகவரிகள்: நீங்கள் விலகும் வரை. உறுதிப்படுத்தப்படாத முகவரி 7 நாட்களுக்குப் பிறகு நீக்கப்படும்.",
        ),
        "Confirm your address once, then get an email for each new event.": (
            "ඔබගේ ලිපිනය එක් වරක් තහවුරු කරන්න; ඉන්පසු සෑම නව වැඩසටහනකටම ඊමේල් ලැබේ.",
            "உங்கள் முகவரியை ஒருமுறை உறுதிப்படுத்துங்கள்; பின்னர் ஒவ்வொரு புதிய நிகழ்வுக்கும் மின்னஞ்சல் வரும்.",
        ),
        "Press the button to start getting them.": (
            "ඒවා ලැබීම ආරම්භ කිරීමට බොත්තම ඔබන්න.",
            "அவற்றைப் பெறத் தொடங்க பொத்தானை அழுத்தவும்.",
        ),
    }
)
