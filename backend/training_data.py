"""Training-only augmentation. Neither validation set is used to create these rows."""
from pathlib import Path
import random
import re

DATA = Path(__file__).resolve().parent / "data"
LEVELS = {"H":"High","M":"Medium","L":"Low"}
TONES = {"-":"Negative","0":"Neutral","+":"Positive"}

def records(name):
    category = None
    for raw in (DATA / name).read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.startswith("#"):
            continue
        if raw.startswith("["):
            category = raw.strip("[]")
        else:
            yield category, raw.split("|")

def labeled(name):
    return [dict(text=text,category=cat,priority=LEVELS[level],sentiment=TONES[tone])
            for cat,(level,tone,text) in records(name)]

# Independent issue cores by urgency. The wording of tone and context varies across topics.
CONTEXT = {
    "H": ["We need this fixed urgently.", "Please respond immediately.", "We are completely blocked.",
          "This affects all users.", "It is critical to today's operations.", "I need help right away.",
          "Can you escalate this now?", "We cannot continue.", "There is a deadline in an hour.",
          "This is an emergency.", "Our whole business is affected.", "Please treat this as high priority."],
    "M": ["Can you look into this?", "I need some help.", "Please check and let me know.",
          "Could an agent assist me?", "Can someone follow up?", "I have already contacted support.",
          "This started yesterday.", "Please review my request.", "Could you help resolve this?",
          "I would like an update.", "Can you check the details?", "I need help with the next step."],
    "L": ["Just curious.", "A quick question.", "There is no rush.", "For future reference.",
          "This is only for information.", "Whenever you have time.", "I'm planning ahead.",
          "Just checking.", "I am new here.", "I would like to learn more.",
          "I'm looking for general information.", "I was wondering about something."]
}
NEGATIVE = ["I am very disappointed.", "This is frustrating.", "I am worried.", "This is unacceptable.",
            "I'm really unhappy about this.", "This has been a terrible experience.", "I'm annoyed.",
            "I am fed up with these problems.", "This is very upsetting.", "What a mess!",
            "I am angry about the delay.", "I hate having to ask again.", "This is awful.",
            "I am not happy with the service.", "I'm tired of waiting.", "This has been painful.",
            "This is confusing.", "The experience has been horrible."]
POSITIVE = ["Thanks for your excellent support!", "Your team is wonderful.", "I love the service.",
            "I really appreciate the help.", "Many thanks for the quick response.", "Great job so far!",
            "It has been a pleasure working with you.", "I am happy with the result.", "Very helpful staff.",
            "Thank you for making this easy.", "The experience was fantastic.", "I'm impressed with your work.",
            "The support was brilliant.", "Thank you so much!", "I am really pleased with this service."]
GREETING = ["Hi team,", "Hello,", "Hi,", "Good morning,", "Dear support,", "Hi there,", "Hello team,", "Hi support,"]
SCHEDULE = {"H":"--------0000", "M":"------00000+", "L":"-000000+++++"}
SYNONYMS = [
    ("help","assistance"),("profile","account"),("delivery","shipping"),
    ("shipment","parcel"),("package","parcel"),("application","app"),
    ("company","business"),("feature","functionality"),("representative","agent"),
    ("purchase","order"),("payment","transaction"),("bill","invoice"),
    ("login","sign-in"),("urgent","time-sensitive"),("team","group"),
    ("issue","problem"),("time","moment"),("need","require"),("mobile","cell"),
    ("subscription","membership"),("software","program"),("wrong","incorrect"),
    ("completely","totally"),("website","site"),("latest","newest")
]

def training_variants():
    rng = random.Random(215)
    rows = []
    seen = set()
    for cat,(level,core) in records("scenarios.txt"):
        if core[-1] not in ".?!":
            core += "."
        contexts = rng.sample(CONTEXT[level],12)
        for i, tone in enumerate(SCHEDULE[level]):
            message = core
            if i % 2:
                for src,dst in SYNONYMS:
                    if rng.random() < .55:
                        message = re.sub(r"\b"+src+r"\b",dst,message,flags=re.I)
            parts = [message]
            if i % 3 != 0:
                parts.append(contexts[i])
            if tone == "-":
                parts.append(rng.choice(NEGATIVE))
            elif tone == "+":
                parts.append(rng.choice(POSITIVE))
            rng.shuffle(parts)
            if i%4 == 1:
                parts.insert(0,rng.choice(GREETING))
            text = " ".join(parts)
            if text.casefold() in seen:
                text += " " + contexts[i]
            seen.add(text.casefold())
            rows.append(dict(text=text,category=cat,priority=LEVELS[level],sentiment=TONES[tone]))
    return rows
