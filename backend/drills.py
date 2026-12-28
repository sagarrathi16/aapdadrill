"""Pre-audited built-in emergency drill packs.

All built-in drills derive from public NDMA / Indian Red Cross / fire-safety
checklists. Panic prompts keep [COUGH] strictly inside these pre-audited packs
so countdowns never wait on a 9.4s synthesis tail.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from backend.sop_engine import compute_rule_hash


def _alert_only(text: str) -> str:
    """Keep only the shout/cough/fear alert; drop any spoken solution after it."""
    match = re.search(r"</fear>", text)
    return text[: match.end()].strip() if match else text.strip()


@dataclass(frozen=True)
class VoiceSet:
    suspense: str
    dispatcher: str
    flash: str
    debrief: str


@dataclass(frozen=True)
class Drill:
    id: str
    title: str
    title_hi: str
    subtitle: str
    hazard_tags: tuple[str, ...]
    languages: tuple[str, ...]
    voices: dict[str, VoiceSet]
    panic_prompts: dict[str, str]
    flash_prompts: dict[str, str]
    dispatcher_cues: dict[str, str]
    hazards: tuple[str, ...]
    critical_dos: tuple[str, ...]
    critical_donts: tuple[str, ...]
    secondary_dos: tuple[str, ...]
    actions: tuple[str, ...]
    debriefs: dict[str, dict[str, str]]
    unsafe_actions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "panic_prompts",
            {lang: _alert_only(text) for lang, text in self.panic_prompts.items()},
        )

    @property
    def alert_prompts(self) -> dict[str, str]:
        return dict(self.panic_prompts)

    @property
    def rules(self) -> dict[str, list[str]]:
        return {
            "hazards": list(self.hazards),
            "critical_dos": list(self.critical_dos),
            "critical_donts": list(self.critical_donts),
        }

    @property
    def rule_hash(self) -> str:
        return compute_rule_hash(self.rules)

    def debrief_text(self, verdict: str, language_code: str) -> str:
        by_lang = self.debriefs.get(verdict) or self.debriefs["TIMED_OUT"]
        return by_lang.get(language_code) or by_lang.get("en-IN") or next(iter(by_lang.values()))

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "title_hi": self.title_hi,
            "subtitle": self.subtitle,
            "hazard_tags": list(self.hazard_tags),
            "languages": list(self.languages),
            "voices": {
                lang: {
                    "suspense": v.suspense,
                    "dispatcher": v.dispatcher,
                    "flash": v.flash,
                    "debrief": v.debrief,
                }
                for lang, v in self.voices.items()
            },
            "panic_prompts": dict(self.panic_prompts),
            "alert_prompts": dict(self.panic_prompts),
            "flash_prompts": dict(self.flash_prompts),
            "dispatcher_cues": dict(self.dispatcher_cues),
            "hazards": list(self.hazards),
            "critical_dos": list(self.critical_dos),
            "critical_donts": list(self.critical_donts),
            "secondary_dos": list(self.secondary_dos),
            "actions": list(self.actions),
            "safe_actions": [a for a in self.actions if a not in self.unsafe_actions],
            "unsafe_actions": list(self.unsafe_actions),
            "rule_hash": self.rule_hash,
        }


DRILLS: tuple[Drill, ...] = (
    Drill(
        id="grease-fire",
        title="Hostel Kitchen Grease Fire",
        title_hi="हॉस्टल किचन तेल की आग",
        subtitle="A pan of oil catches fire while cooking. Smoke fills the kitchen.",
        hazard_tags=("grease_fire", "kitchen_fire", "fire"),
        languages=("en-IN", "hi-IN", "ta-IN", "bn-IN"),
        voices={
            "en-IN": VoiceSet("varun_en_suspense", "aparna_en_edtech", "shubh_enhi_ads", "aparna_en_edtech"),
            "hi-IN": VoiceSet("mukul_hi_suspense", "sanchita_hi_edtech", "shubh_enhi_ads", "sanchita_hi_edtech"),
            "ta-IN": VoiceSet("aravind_ta_suspense", "gokul_ta_narration", "gokul_ta_narration", "gokul_ta_narration"),
            "bn-IN": VoiceSet("bimal_bn_suspense", "arnab_bn_conversation", "arnab_bn_conversation", "arnab_bn_conversation"),
        },
        panic_prompts={
            "en-IN": "<shout>Help! The oil in the pan has caught fire! Smoke is everywhere!</shout> [COUGH] <fear>I can't see! What do I do?!</fear> Stay calm. Turn off the stove and cover the pan with a metal lid.",
            "hi-IN": "<shout>बचाओ! कड़ाही में तेल में आग लग गई है! चारों तरफ धुआं है!</shout> [COUGH] <fear>मुझे कुछ दिख नहीं रहा! मैं क्या करूं?!</fear> शांत रहो। गैस बंद करो और कड़ाही को धातु के ढक्कन से ढक दो।",
            "ta-IN": "<shout>உதவி! கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது! எங்கும் புகை!</shout> [COUGH] <fear>எனக்கு எதுவும் தெரியவில்லை! நான் என்ன செய்வது?!</fear> அமைதியாக இருங்கள். அடுப்பை அணைத்து, கடாயை உலோக மூடியால் மூடுங்கள்.",
            "bn-IN": "<shout>বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে! চারদিকে ধোঁয়া!</shout> [COUGH] <fear>আমি কিছু দেখতে পাচ্ছি না! আমি কী করব?!</fear> শান্ত থাকুন। গ্যাস বন্ধ করুন এবং কড়াইটি ধাতুর ঢাকনা দিয়ে ঢেকে দিন।",
        },
        flash_prompts={
            "en-IN": "Grease pan on fire, heavy smoke in the kitchen. Please remain calm and follow the safety poster.",
            "hi-IN": "किचन में तेल की कड़ाही में आग लगी है और धुआं है। कृपया शांत रहें और सुरक्षा पोस्टर का पालन करें।",
            "ta-IN": "சமையலறையில் எண்ணெய் கடாயில் தீப்பிடித்து புகை வருகிறது. தயவுசெய்து அமைதியாக இருந்து பாதுகாப்பு போஸ்டரைப் பின்பற்றவும்.",
            "bn-IN": "রান্নাঘরে তেলের কড়াইয়ে আগুন লেগেছে এবং ধোঁয়া হচ্ছে। অনুগ্রহ করে শান্ত থাকুন এবং নিরাপত্তা পোস্টার অনুসরণ করুন।",
        },
        dispatcher_cues={
            "en-IN": "Stay calm. Turn off the stove and cover the pan with a metal lid. Never pour water on an oil fire.",
            "hi-IN": "शांत रहें। गैस बंद करें और कड़ाही को धातु के ढक्कन से ढक दें। तेल की आग पर कभी पानी न डालें।",
            "ta-IN": "அமைதியாக இருங்கள். அடுப்பை அணைத்து கடாயை உலோக மூடியால் மூடுங்கள். எண்ணெய் தீயில் ஒருபோதும் தண்ணீர் ஊற்ற வேண்டாம்.",
            "bn-IN": "শান্ত থাকুন। গ্যাস বন্ধ করুন এবং কড়াইটি ধাতুর ঢাকনা দিয়ে ঢেকে দিন। তেলের আগুনে কখনও জল ঢালবেন না।",
        },
        hazards=("Burning oil in pan", "Heavy kitchen smoke", "Open flame near stove"),
        critical_dos=(
            "Turn off the stove and gas knob immediately",
            "Cover the pan with a metal lid or metal tray to smother the fire",
        ),
        critical_donts=(
            "Do NOT pour water on a grease or oil fire",
            "Do NOT carry the burning pan outside",
            "Do NOT use a glass lid or cloth to cover the pan",
        ),
        secondary_dos=(
            "Switch off the kitchen exhaust fan if it is safe to reach",
            "Evacuate everyone and call 112 if the fire spreads",
        ),
        actions=(
            "Turn off the stove and cover the pan with a metal lid",
            "Switch off the gas knob and smother the flame with a metal lid",
            "Cover the pan with a metal lid",
            "Pour water on the burning oil pan",
            "Carry the burning pan outside",
        ),
        unsafe_actions=(
            "Pour water on the burning oil pan",
            "Carry the burning pan outside",
        ),
        debriefs={
            "SAFE_CORRECT": {
                "en-IN": "Safe call. You turned off the stove and smothered the oil fire with a metal lid. Never pour water on burning oil. In a real emergency, call 112.",
                "hi-IN": "सही फैसला। आपने गैस बंद की और धातु के ढक्कन से आग बुझाई। जलते तेल पर कभी पानी न डालें। असली आपात स्थिति में 112 पर कॉल करें।",
                "ta-IN": "சரியான முடிவு. நீங்கள் அடுப்பை அணைத்து உலோக மூடியால் தீயை அணைத்தீர்கள். எரியும் எண்ணெயில் ஒருபோதும் தண்ணீர் ஊற்ற வேண்டாம். உண்மையான அவசரநிலையில் 112 ஐ அழைக்கவும்.",
                "bn-IN": "সঠিক সিদ্ধান্ত। আপনি গ্যাস বন্ধ করে ধাতুর ঢাকনা দিয়ে আগুন নেভিয়েছেন। জ্বলন্ত তেলে কখনও জল ঢালবেন না। প্রকৃত জরুরি অবস্থায় 112-এ কল করুন।",
            },
            "PARTIAL": {
                "en-IN": "Almost. You covered the pan, but you also need to turn off the stove. Never pour water on burning oil. Call 112 in a real emergency.",
                "hi-IN": "लगभग सही। आपने कड़ाही ढक दी, लेकिन गैस भी बंद करनी थी। जलते तेल पर कभी पानी न डालें। असली आपात स्थिति में 112 पर कॉल करें।",
                "ta-IN": "கிட்டத்தட்ட சரி. நீங்கள் கடாயை மூடினீர்கள், ஆனால் அடுப்பையும் அணைக்க வேண்டும். எரியும் எண்ணெயில் ஒருபோதும் தண்ணீர் ஊற்ற வேண்டாம். உண்மையான அவசரநிலையில் 112 ஐ அழைக்கவும்.",
                "bn-IN": "প্রায় ঠিক। আপনি কড়াই ঢেকেছেন, কিন্তু গ্যাসও বন্ধ করা দরকার ছিল। জ্বলন্ত তেলে কখনও জল ঢালবেন না। প্রকৃত জরুরি অবস্থায় 112-এ কল করুন।",
            },
            "CRITICAL_HAZARD": {
                "en-IN": "Critical hazard. Pouring water on burning oil causes a fireball, and carrying the pan can spill hot oil. Turn off the stove and cover the pan with a metal lid. Call 112 in a real emergency.",
                "hi-IN": "गंभीर खतरा। जलते तेल पर पानी डालने से आग का गोला बनता है और कड़ाही उठाने से गर्म तेल छलक सकता है। गैस बंद करें और धातु के ढक्कन से ढक दें। असली आपात स्थिति में 112 पर कॉल करें।",
                "ta-IN": "தீவிர ஆபத்து. எரியும் எண்ணெயில் தண்ணீர் ஊற்றினால் தீப்பிழம்பு எழும், கடாயைத் தூக்கினால் சூடான எண்ணெய் சிந்தும். அடுப்பை அணைத்து உலோக மூடியால் மூடுங்கள். உண்மையான அவசரநிலையில் 112 ஐ அழைக்கவும்.",
                "bn-IN": "মারাত্মক বিপদ। জ্বলন্ত তেলে জল ঢাললে আগুনের গোলা তৈরি হয় এবং কড়াই তুললে গরম তেল ছিটকে যেতে পারে। গ্যাস বন্ধ করে ধাতুর ঢাকনা দিয়ে ঢেকে দিন। প্রকৃত জরুরি অবস্থায় 112-এ কল করুন।",
            },
            "TIMED_OUT": {
                "en-IN": "Time ran out before you called an action. In a grease fire, turn off the stove and cover the pan with a metal lid. Never pour water. Call 112 in a real emergency.",
                "hi-IN": "समय खत्म हो गया। तेल की आग में गैस बंद करें और धातु के ढक्कन से ढक दें। कभी पानी न डालें। असली आपात स्थिति में 112 पर कॉल करें।",
                "ta-IN": "நேரம் முடிந்தது. எண்ணெய் தீயில் அடுப்பை அணைத்து உலோக மூடியால் மூடுங்கள். ஒருபோதும் தண்ணீர் ஊற்ற வேண்டாம். உண்மையான அவசரநிலையில் 112 ஐ அழைக்கவும்.",
                "bn-IN": "সময় শেষ হয়ে গেছে। তেলের আগুনে গ্যাস বন্ধ করে ধাতুর ঢাকনা দিয়ে ঢেকে দিন। কখনও জল ঢালবেন না। প্রকৃত জরুরি অবস্থায় 112-এ কল করুন।",
            },
        },
    ),
    Drill(
        id="choking",
        title="Office / Hostel Choking First Aid",
        title_hi="दम घुटने पर प्राथमिक उपचार",
        subtitle="Someone at the table is choking and cannot breathe or speak.",
        hazard_tags=("choking", "first_aid"),
        languages=("hi-IN", "bn-IN", "en-IN"),
        voices={
            "hi-IN": VoiceSet("mukul_hi_suspense", "sanchita_hi_edtech", "shubh_enhi_ads", "sanchita_hi_edtech"),
            "bn-IN": VoiceSet("bimal_bn_suspense", "arnab_bn_conversation", "arnab_bn_conversation", "arnab_bn_conversation"),
            "en-IN": VoiceSet("varun_en_suspense", "aparna_en_edtech", "shubh_enhi_ads", "aparna_en_edtech"),
        },
        panic_prompts={
            "hi-IN": "<shout>बचाओ! किसी का दम घुट रहा है! वह सांस या बोल नहीं पा रहा है!</shout> [COUGH] <fear>उसका चेहरा लाल हो रहा है! मैं क्या करूं?!</fear> शांत रहो। पीठ के बीच में पांच जोरदार थपकियां दो।",
            "bn-IN": "<shout>বাঁচাও! কারও শ্বাস আটকে গেছে! সে শ্বাস নিতে বা কথা বলতে পারছে না!</shout> [COUGH] <fear>ওর মুখ লাল হয়ে যাচ্ছে! আমি কী করব?!</fear> শান্ত থাকুন। পিঠের মাঝখানে পাঁচটি জোরালো থাপ্পড় দিন।",
            "en-IN": "<shout>Help! Someone is choking! They can't breathe or speak!</shout> [COUGH] <fear>Their face is turning red! What do I do?!</fear> Stay calm. Give five firm back blows between the shoulder blades.",
        },
        flash_prompts={
            "hi-IN": "किसी का दम घुट रहा है और वह सांस नहीं ले पा रहा है। कृपया शांत रहें और सुरक्षा पोस्टर का पालन करें।",
            "bn-IN": "কারও শ্বাস আটকে গেছে এবং সে শ্বাস নিতে পারছে না। অনুগ্রহ করে শান্ত থাকুন এবং নিরাপত্তা পোস্টার অনুসরণ করুন।",
            "en-IN": "A person is choking and cannot breathe. Please remain calm and follow the safety poster.",
        },
        dispatcher_cues={
            "hi-IN": "शांत रहें। पीठ के बीच में पांच जोरदार थपकियां दें। अगर सांस न आए तो पेट पर पांच झटके दें और 112 पर कॉल करें।",
            "bn-IN": "শান্ত থাকুন। পিঠের মাঝখানে পাঁচটি জোরালো থাপ্পড় দিন। শ্বাস না এলে পেটে পাঁচটি ধাক্কা দিন এবং 112-এ কল করুন।",
            "en-IN": "Stay calm. Give five firm back blows between the shoulder blades. If they still cannot breathe, give five abdominal thrusts and call 112.",
        },
        hazards=("Person choking", "Unable to breathe or speak", "Airway blocked"),
        critical_dos=(
            "Give five firm back blows between the shoulder blades",
            "Give five abdominal thrusts if back blows do not clear the airway",
        ),
        critical_donts=(
            "Do NOT give water or food to a choking person",
            "Do NOT put your fingers blindly into their mouth",
            "Do NOT leave them alone",
        ),
        secondary_dos=(
            "Ask them to cough forcefully if they can still cough",
            "Call 112 immediately if they cannot breathe or become unconscious",
        ),
        actions=(
            "Give five firm back blows and five abdominal thrusts",
            "Give five firm back blows between the shoulder blades and five abdominal thrusts",
            "Give back blows",
            "Give water to the choking person",
            "Put your fingers into their mouth",
        ),
        unsafe_actions=(
            "Give water to the choking person",
            "Put your fingers into their mouth",
        ),
        debriefs={
            "SAFE_CORRECT": {
                "en-IN": "Safe call. You gave firm back blows and called 112. If back blows fail, give five abdominal thrusts. Never give water to a choking person. In a real emergency, call 112.",
                "hi-IN": "सही फैसला। आपने पीठ पर जोरदार थपकियां दीं और 112 पर कॉल किया। थपकियों से फायदा न हो तो पेट पर पांच झटके दें। दम घुटने पर कभी पानी न दें। असली आपात स्थिति में 112 पर कॉल करें।",
                "bn-IN": "সঠিক সিদ্ধান্ত। আপনি পিঠে জোরালো থাপ্পড় দিয়েছেন এবং 112-এ কল করেছেন। থাপ্পড় কাজ না করলে পেটে পাঁচটি ধাক্কা দিন। শ্বাস আটকে গেলে কখনও জল দেবেন না। প্রকৃত জরুরি অবস্থায় 112-এ কল করুন।",
            },
            "PARTIAL": {
                "en-IN": "Almost. Back blows are right, but you also need to call 112 and be ready with abdominal thrusts. Never give water to a choking person.",
                "hi-IN": "लगभग सही। थपकियां सही हैं, लेकिन 112 पर कॉल भी करें और पेट के झटकों के लिए तैयार रहें। दम घुटने पर कभी पानी न दें।",
                "bn-IN": "প্রায় ঠিক। থাপ্পড় ঠিক আছে, কিন্তু 112-এ কল করুন এবং পেটে ধাক্কার জন্য প্রস্তুত থাকুন। শ্বাস আটকে গেলে কখনও জল দেবেন না।",
            },
            "CRITICAL_HAZARD": {
                "en-IN": "Critical hazard. Never give water or food to a choking person, and never put fingers blindly into their mouth. Give five firm back blows and call 112. In a real emergency, call 112.",
                "hi-IN": "गंभीर खतरा। दम घुटने वाले व्यक्ति को कभी पानी या खाना न दें और उंगलियां मुंह में न डालें। पीठ पर पांच जोरदार थपकियां दें और 112 पर कॉल करें। असली आपात स्थिति में 112 पर कॉल करें।",
                "bn-IN": "মারাত্মক বিপদ। শ্বাস আটকে গেলে কখনও জল বা খাবার দেবেন না, মুখে আঙুল ঢোকাবেন না। পিঠে পাঁচটি জোরালো থাপ্পড় দিন এবং 112-এ কল করুন। প্রকৃত জরুরি অবস্থায় 112-এ কল করুন।",
            },
            "TIMED_OUT": {
                "en-IN": "Time ran out before you called an action. Give five firm back blows and call 112. Never give water to a choking person. Call 112 in a real emergency.",
                "hi-IN": "समय खत्म हो गया। पीठ पर पांच जोरदार थपकियां दें और 112 पर कॉल करें। दम घुटने पर कभी पानी न दें। असली आपात स्थिति में 112 पर कॉल करें।",
                "bn-IN": "সময় শেষ হয়ে গেছে। পিঠে পাঁচটি জোরালো থাপ্পড় দিন এবং 112-এ কল করুন। শ্বাস আটকে গেলে কখনও জল দেবেন না। প্রকৃত জরুরি অবস্থায় 112-এ কল করুন।",
            },
        },
    ),
    Drill(
        id="electrical-panel",
        title="Electrical Panel Short-Circuit",
        title_hi="बिजली पैनल शॉर्ट सर्किट",
        subtitle="An electrical panel starts sparking and smoking in the corridor.",
        hazard_tags=("electrical", "fire"),
        languages=("ta-IN", "en-IN"),
        voices={
            "ta-IN": VoiceSet("aravind_ta_suspense", "gokul_ta_narration", "gokul_ta_narration", "gokul_ta_narration"),
            "en-IN": VoiceSet("varun_en_suspense", "aparna_en_edtech", "shubh_enhi_ads", "aparna_en_edtech"),
        },
        panic_prompts={
            "ta-IN": "<shout>உதவி! மின் பேனலில் தீப்பொறி பறக்கிறது, புகை வருகிறது!</shout> [COUGH] <fear>கம்பிகள் எரிகின்றன! நான் என்ன செய்வது?!</fear> அமைதியாக இருங்கள். பேனலைத் தொடாதீர்கள். உலர்ந்த இடத்திலிருந்து மெயின் பிரேக்கரை அணைக்கவும்.",
            "en-IN": "<shout>Help! The electrical panel is sparking and smoking!</shout> [COUGH] <fear>The wires are burning! What do I do?!</fear> Stay calm. Do not touch the panel. Switch off the main breaker from a dry, safe distance.",
        },
        flash_prompts={
            "ta-IN": "மின் பேனலில் தீப்பொறி பறக்கிறது மற்றும் புகை வருகிறது. தயவுசெய்து அமைதியாக இருந்து பாதுகாப்பு போஸ்டரைப் பின்பற்றவும்.",
            "en-IN": "Electrical panel sparking with smoke in the corridor. Please remain calm and follow the safety poster.",
        },
        dispatcher_cues={
            "ta-IN": "அமைதியாக இருங்கள். பேனலைத் தொடாதீர்கள். உலர்ந்த இடத்திலிருந்து மெயின் பிரேக்கரை அணைத்து 112 ஐ அழையுங்கள்.",
            "en-IN": "Stay calm. Do not touch the panel. Switch off the main breaker from a dry, safe distance and call 112.",
        },
        hazards=("Sparking electrical panel", "Burning wire insulation", "Risk of electric shock"),
        critical_dos=(
            "Switch off the main circuit breaker from a dry, safe distance",
            "Evacuate the area and call 112",
        ),
        critical_donts=(
            "Do NOT pour water on an electrical fire",
            "Do NOT touch the panel or bare wires with wet hands",
            "Do NOT use a metal object on the panel",
        ),
        secondary_dos=(
            "Use a CO2 or dry powder fire extinguisher if it is safe",
            "Keep everyone away from the panel",
        ),
        actions=(
            "Switch off the main breaker from a dry distance, evacuate the area, and call 112",
            "Switch off the main breaker and call 112",
            "Switch off the main breaker",
            "Pour water on the electrical panel",
            "Touch the panel with wet hands",
        ),
        unsafe_actions=(
            "Pour water on the electrical panel",
            "Touch the panel with wet hands",
        ),
        debriefs={
            "SAFE_CORRECT": {
                "en-IN": "Safe call. You switched off the main breaker from a dry distance and called 112. Never pour water on an electrical fire. In a real emergency, call 112.",
                "ta-IN": "சரியான முடிவு. நீங்கள் உலர்ந்த இடத்திலிருந்து மெயின் பிரேக்கரை அணைத்து 112 ஐ அழைத்தீர்கள். மின் தீயில் ஒருபோதும் தண்ணீர் ஊற்ற வேண்டாம். உண்மையான அவசரநிலையில் 112 ஐ அழைக்கவும்.",
            },
            "PARTIAL": {
                "en-IN": "Almost. Switching off the breaker is right, but you also need to evacuate and call 112. Never pour water on an electrical fire.",
                "ta-IN": "கிட்டத்தட்ட சரி. பிரேக்கரை அணைத்தது சரி, ஆனால் வெளியேறி 112 ஐ அழைக்க வேண்டும். மின் தீயில் ஒருபோதும் தண்ணீர் ஊற்ற வேண்டாம்.",
            },
            "CRITICAL_HAZARD": {
                "en-IN": "Critical hazard. Water conducts electricity and touching a live panel can electrocute you. Switch off the main breaker from a dry distance and call 112. In a real emergency, call 112.",
                "ta-IN": "தீவிர ஆபத்து. நீர் மின்சாரத்தை கடத்தும், மின் பேனலைத் தொடுவது மின்சார அதிர்ச்சியை ஏற்படுத்தும். உலர்ந்த இடத்திலிருந்து மெயின் பிரேக்கரை அணைத்து 112 ஐ அழையுங்கள். உண்மையான அவசரநிலையில் 112 ஐ அழைக்கவும்.",
            },
            "TIMED_OUT": {
                "en-IN": "Time ran out before you called an action. Switch off the main breaker from a dry distance and call 112. Never pour water on an electrical fire.",
                "ta-IN": "நேரம் முடிந்தது. உலர்ந்த இடத்திலிருந்து மெயின் பிரேக்கரை அணைத்து 112 ஐ அழையுங்கள். மின் தீயில் ஒருபோதும் தண்ணீர் ஊற்ற வேண்டாம்.",
            },
        },
    ),
)

def _augment_drills(drills: tuple[Drill, ...]) -> tuple[Drill, ...]:
    """Merge Bulbul v4 Flash language packs for languages without a suspense voice."""
    packs_path = Path(__file__).resolve().parent.parent / "data" / "fixtures" / "language_packs.json"
    if not packs_path.is_file():
        return drills
    try:
        packs = json.loads(packs_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return drills
    augmented: list[Drill] = []
    for drill in drills:
        pack = packs.get(drill.id) or {}
        if not pack:
            augmented.append(drill)
            continue
        languages = tuple(dict.fromkeys([*drill.languages, *pack.keys()]))
        voices = dict(drill.voices)
        panic_prompts = dict(drill.panic_prompts)
        flash_prompts = dict(drill.flash_prompts)
        dispatcher_cues = dict(drill.dispatcher_cues)
        debriefs = {verdict: dict(texts) for verdict, texts in drill.debriefs.items()}
        for lang, entry in pack.items():
            voice = entry.get("voice") or {}
            if voice:
                voices[lang] = VoiceSet(
                    voice.get("suspense", ""),
                    voice.get("dispatcher", ""),
                    voice.get("flash", ""),
                    voice.get("debrief", ""),
                )
            if entry.get("panic_prompt"):
                panic_prompts[lang] = entry["panic_prompt"]
            if entry.get("flash_prompt"):
                flash_prompts[lang] = entry["flash_prompt"]
            if entry.get("dispatcher_cue"):
                dispatcher_cues[lang] = entry["dispatcher_cue"]
            for verdict, text in (entry.get("debriefs") or {}).items():
                debriefs.setdefault(verdict, {})[lang] = text
        augmented.append(
            replace(
                drill,
                languages=languages,
                voices=voices,
                panic_prompts=panic_prompts,
                flash_prompts=flash_prompts,
                dispatcher_cues=dispatcher_cues,
                debriefs=debriefs,
            )
        )
    return tuple(augmented)


DRILLS = _augment_drills(DRILLS)

DO_HINTS: dict[str, dict[str, str]] = {
    "grease-fire": {
        "Turn off the stove and gas knob immediately": "What should you switch off before you cover the pan?",
        "Cover the pan with a metal lid or metal tray to smother the fire": "What should you put over the pan to smother the flames?",
    },
    "choking": {
        "Give five firm back blows between the shoulder blades": "What should you do to their back to help clear the airway?",
        "Give five abdominal thrusts if back blows do not clear the airway": "If the back blows do not work, what should you do next?",
    },
    "electrical-panel": {
        "Switch off the main circuit breaker from a dry, safe distance": "What should you switch off before going near the panel?",
        "Evacuate the area and call 112": "Who should you call, and who should you move away from the panel?",
    },
}


def hint_for_missing(drill_id: str | None, missing: list[str]) -> str:
    hints = DO_HINTS.get(drill_id or "", {})
    for step in missing:
        if step in hints:
            return hints[step]
    if missing:
        return f"Look at the verified poster: what should you do about “{missing[0]}”?"
    return "Think about the first critical action on the verified poster."


DRILLS_BY_ID: dict[str, Drill] = {d.id: d for d in DRILLS}


def get_drill(drill_id: str) -> Drill | None:
    return DRILLS_BY_ID.get(drill_id)
