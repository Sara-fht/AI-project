import re
import math
import random
import time
from difflib import get_close_matches
from collections import deque
DECAY, THRESHOLD, EPSILON = .2, .3, .05
WEIGHTS = (.4, .35, .25, .2)
TOPICS = {    "relationships": "love crush boyfriend girlfriend dating relationship breakup partner romance married marriage heartbreak", "university": "exam exams university class classes study studying homework college",
    "family": "mother father mom dad parents family sister brother", "friends": "friend friends friendship classmates",
    "work": "job work career boss office", "music": "music song songs piano guitar",
    "hobbies": "hobby hobbies game games movie movies sport sports reading", "travel": "travel traveling travelling abroad trip trips vacation holiday destination destinations tourism flight flights",
    "shopping": "shop shopping mall malls luxury luxuary luxurious boutique clothes",
    "food": "food cooking cook recipe restaurant restaurants dinner lunch", "technology": "code coding programming python computer software technology"}
RELATED = {"relationships": "feel feelings person someone together miss", "university": "tired stressed worried time pressure", "work": "tired stressed worried time pressure",
           "family": "miss lonely home", "friends": "miss lonely social", "music": "listen playing", "hobbies": "fun relaxing", "travel": "visit explore places budget", "shopping": "buy price expensive", "food": "eat hungry delicious", "technology": "debug build error"}
EMOTIONS = {"stress": "stressed worried anxious overwhelmed nervous", "sadness": "sad lonely upset unhappy depressed heartbroken",
            "happiness": "happy excited glad delighted proud joyful", "anger": "angry annoyed frustrated", "fatigue": "tired exhausted", "fear": "afraid scared terrified frightened", "hope": "hopeful optimistic", "uncertainty": "unsure confused doubtful uncertain", "regret": "regret remorse regretful"}
FACTS = {"name": r"my name is (.+)", "major": r"i study (.+)", "location": r"i (?:live|am living|'m living) in (.+?)(?: right now| currently)?", "interest": r"i like (.+)"}
QUERIES = {"name": r"(?:what is|what's|do you remember) my name", "major": r"(?:what do i study|do you remember what i study|what is my major)",
           "location": r"(?:where do i live|do you remember where i live)", "interest": r"(?:what do i like|do you remember what i like)"}
REFLECT = {"i am": "you are", "you are": "I am", "i was": "you were", "you were": "I was", "i'm": "you're", "you're": "I'm",
           "i have": "you have", "you have": "I have", "i": "you", "me": "you", "my": "your", "mine": "yours",
           "myself": "yourself", "you": "I", "your": "my", "yours": "mine", "yourself": "myself"}
RULES = [ (r"(?:hi|hello|hey|good morning|good evening|how are you(?: doing)?)", "greeting", ["Hey! How's your day going?", "Hi! Nice to chat with you."]),
    (r"(?:bye|goodbye|see you)", "thanks", ["Take care!", "Talk to you later."]),
    (r"(?:thanks|thank you)(?: so much)?", "thanks", ["You're welcome.", "Sure! Anything else on your mind?"]),
    (r".*\b(?:falling|fell|fallen|fall) in love\b.*", "romance", ["How do you feel about falling in love?", "That sounds like a big moment. What draws you to this person?"]),
    (r"i (?:have )?decided to (.+)", "decision", ["What led you to that decision?", "How do you feel about that decision?"]),
    (r"i wish (.+)", "wish", ["What would that mean to you?", "What makes that important to you?"]),
    (r"i (?:recently |just )?(?:started|began) (.+)", "experience", ["How has that experience been so far?", "What got you started?"]),
    (r"i (?:met|saw|spoke to|talked to) (.+)", "meeting", ["How did that go?", "What was that experience like?"]),
    (r"i (?:am not sure|do not know) (.+)", "uncertainty", ["Which part feels uncertain?", "What possibilities have you considered?"]),
    (r"i (?:am afraid of|am worried about|am struggling with) (.+)", "concern", ["What concerns you most about {x}?", "How has that been affecting you?"]),
    (r"i used to (.+)", "experience", ["What has changed since then?", "How do you feel about that now?"]),
    (r"i remember (.+)", "experience", ["What stands out about that memory?", "How do you feel when you remember that?"]),
    (r"(?:really well|very well|pretty well|great|not bad)", "short_positive", ["What made it go well?", "Glad to hear that."]),
    (r"(?:not well|terrible|awful|pretty badly)", "short_negative", ["What went wrong?", "I'm sorry to hear that."]),
    (r"i feel (.+)", "feeling", ["What makes you feel {x}?", "Can you tell me more about feeling {x}?", "It sounds like you're feeling {x}."]),
    (r"i am looking for (.+)", "search", ["What matters most to you about {x}?", "Let's narrow down what you're looking for."]),
    (r"i (?:am|m) (.+)", "state", ["What is that experience like for you?", "How does that affect you?", "I see, that sounds important to you."]),
    (r"i (?:really )?want (.+)", "desire", ["Why do you want {x}?", "What would getting that mean to you?", "That sounds like something you care about."]),
    (r"i (?:really )?like (.+)", "preference", ["What do you like about {x}?", "How did you get interested in {x}?", "That's interesting."]),
    (r"i (?:hate|dislike) (.+)", "dislike", ["What makes you dislike {x}?", "That sounds frustrating."]),
    (r"i have (?:a problem with|trouble with) (.+)", "problem", ["Can you tell me more about {x}?", "That sounds difficult."]),
    (r"i (?:miss|worry about) (.+)", "concern", ["What's been on your mind about {x}?", "That sounds important to you."]),
    (r"i (?:don't|do not) have (.+)", "problem", ["How does not having {x} affect you?", "I see. That can be difficult."]),
    (r"i (?:can't|cannot) (.+)", "problem", ["What's making it difficult to {x}?", "That sounds challenging."]),
    (r"i have (.+)", "state", ["How do you feel about having {x}?", "Tell me more about that.", "I see. That sounds important to you."]),
    (r"i think (.+)", "opinion", ["What makes you think that?", "That's an interesting perspective."]),
    (r"because (.+)", "reason", ["Is that the main reason?", "I see why you brought that up."]),
    (r"(?:you (?:didn'?t|don'?t|did not|do not) understand|you misunderstood|that(?:'s| is) not what i meant|wrong)(?: .*)?", "repair", ["Sorry, I may have misunderstood. What did I miss?", "Sorry about that. Let's try again."]),
    (r"(?:.*(?:can|could|would) you (?:help|recommend|suggest|tell|explain)\b.*|(?:please )?(?:recommend|suggest|help me|tell me) .+)", "request", ["Let's narrow it down. What exactly are you looking for?", "I can discuss your preferences, but I have limited information."]),
    (r"do you think (.+)", "question", ["What do you think about that?", "I'm curious about your view."]),
    (r"why (.+)", "question", ["What possibilities have you considered?", "That's worth thinking about."]),
    (r"(?:yes|yeah|yep|sure)", "agreement", ["What makes you say that?", "I see."]),
    (r"(?:no|nope|not really)", "disagreement", ["What makes you feel differently?", "Fair enough."]),
    (r"my (.+) is (.+)", "personal", ["What has that been like for you?", "How does that affect you?"])]
FALLBACK = ["I'm not quite sure what you mean. Could you rephrase that?", "I may be missing something. Could you clarify?"]
REF_RX = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(REFLECT, key=len, reverse=True))) + r")\b", re.I)
def preprocess(text):
    return re.sub(r"\s+", " ", text.replace("’", "'")).strip()
def reflect(text):
    return REF_RX.sub(lambda m: REFLECT[m[0].lower()], text)
def words(text):
    return set(re.findall(r"[a-z]+", text.lower()))
VOCAB = set(" ".join([*TOPICS.values(), *EMOTIONS.values()]).split())
def lexical_tokens(text):
    tokens = words(text)
    for token in list(tokens):
        if token in VOCAB or len(token) < 6: continue
        matches = get_close_matches(token, sorted(VOCAB), n=2, cutoff=.86)
        if len(matches) == 1: tokens.add(matches[0])
    return tokens
def analyze(text):
    clean = re.sub(r"[.!?/]+$", "", preprocess(text))
    tokens = lexical_tokens(clean)
    topics = [k for k, v in TOPICS.items() if tokens.intersection(v.split()) or (k == "technology" and re.search(r"\b(?:write|build|create|develop)\s+(?:a |an )?(?:game|app|program|website)\b", clean, re.I))]
    emotion = next((k for k, v in EMOTIONS.items() if tokens.intersection(v.split())), "neutral")
    if re.search(r"\b(?:not|never)\s+(?:very\s+)?(?:" + "|".join(" ".join(EMOTIONS.values()).split()) + r")\b", clean, re.I): emotion = "neutral"
    statement = re.sub(r"^(?:actually|correction|okay|ok|yeah|well)[, .!]+", "", clean, flags=re.I)
    statement = re.sub(r"^i'm\b", "I am", statement, flags=re.I)
    statement = re.sub(r"\b(?:can't|don't)\b", lambda m: {"can't":"cannot", "don't":"do not"}[m[0].lower()], statement, flags=re.I)
    first_clause = re.split(r"[,;]|\s+and\s+i\b", statement, maxsplit=1, flags=re.I)[0]
    fact = next(((k, m[1]) for k, p in FACTS.items() if (m := re.fullmatch(p, first_clause, re.I))), None)
    query = next((k for k, p in QUERIES.items() if re.fullmatch(p, clean, re.I)), None)
    for pattern, intent, templates in sorted(RULES, key=lambda rule: {"repair":0,"romance":1,"request":2}.get(rule[1],3)):
        if m := re.fullmatch(pattern, statement, re.I):
            return topics, emotion, fact, query, intent, reflect(m[1]) if m.lastindex else "", templates
    if text.rstrip().endswith("?") or re.match(r"^(?:what|where|when|who|how|which|is|are|should|can)\b", statement, re.I):
        return topics, emotion, fact, query, "question", "", ["What are your thoughts on that?", "I'm not sure how to answer that directly."]
    return topics, emotion, fact, query, "unknown", "", []
class Mimic:
    def __init__(self, seed=None, delay=True, typos=True, memory=True):
        self.rng = random.Random(seed)
        self.delay, self.typos, self.use_memory = delay, typos, memory
        self.reset()
    def reset(self):
        self.turn, self.facts, self.topics = 0, {}, {}
        self.history = deque(maxlen=5)
        self.last_scores, self.last_retrieval = [], []
    def update_memory(self, topics, emotion, fact):
        if fact: self.facts[fact[0]] = fact[1]
        for topic in topics:
            old = self.topics.get(topic, {"frequency": 0})
            self.topics[topic] = {"frequency": old["frequency"] + 1, "last_seen": self.turn, "emotion": emotion if emotion != "neutral" else old.get("emotion", "neutral")}
    def retrieve_memory(self, text, topics):
        prior = self.history[-1]["topics"] if self.history else []
        tokens, results = words(text), []
        for name, item in self.topics.items():
            c = 1.0 if name in topics else .5 if not topics and tokens.intersection(RELATED[name].split()) else .5 if not topics and name in prior and tokens.intersection({"it", "that", "them"}) else 0
            raw = item["frequency"] * math.exp(-DECAY * (self.turn - item["last_seen"]))
            r = raw * c
            results.append((name, r, c))
        self.last_retrieval = sorted(results, key=lambda x: x[1], reverse=True)
        return next((x for x in self.last_retrieval if x[1] >= THRESHOLD), None)
    def generate_candidates(self, text, analysis, recalled):
        topics, emotion, fact, query, intent, x, templates = analysis
        items = []  # Each candidate: text, source, P, C, M.
        def add(responses, source, p, c, m=0):
            items.extend((r, source, p, c, m) for r in responses)
        if re.fullmatch(r"(?:are you (?:a bot|a robot|human|real)|are you a human|who are you)[?.!]*", text, re.I):
            return [("This is an experimental conversation. Let's keep chatting.", "direct", 1, 1, 0)]
        if query:
            if self.use_memory and query in self.facts:
                prefix = {"name": "Your name is ", "major": "You told me you study ", "location": "You said you live in ", "interest": "You told me you like "}[query]
                return [(prefix + self.facts[query] + ".", "fact", 1, 1, 1)]
            return [("I don't have that information. Would you like to tell me?", "fact", 1, 1, 0)]
        prior = next((h["topics"][0] for h in reversed(self.history) if h["topics"]), None) if self.use_memory else None
        topic = prior if prior in topics else topics[0] if topics else prior if intent in {"request", "repair", "agreement", "disagreement"} or words(text).intersection({"it", "that", "them"}) else None
        if intent == "repair":
            labels = " and ".join(dict.fromkeys(TOPIC_LABELS[k] for k in [topic, *[t for h in (list(self.history)[-2:] if self.use_memory else []) for t in h["topics"]]] if k))
            return [(f"Sorry, I may have misunderstood. Were you asking about {labels}?" if labels else templates[0], "repair", 1, 1, 0)]
        if intent == "meeting" and prior == "relationships" and not topics:
            return [("Is this the person you mentioned earlier?", "memory", 1, 1, .5), ("How did that go?", "pattern", 1, 1, 0)]
        if intent == "romance":
            return [(r, "pattern", 1, 1, 0) for r in templates]
        if emotion != "neutral" and not (intent == "concern" and x) and intent not in {"request", "question", "greeting", "thanks"}:
            prompts = {"stress": ["That sounds stressful. What's weighing on you?", "It sounds like you have a lot on your mind."], "sadness": ["I'm sorry you're feeling that way. Want to talk about it?", "That sounds difficult."], "happiness": ["That's lovely to hear! What's been going well?", "I'm glad things are going well for you."], "anger": ["That sounds frustrating. What happened?", "I can see why you might want to talk about it."], "fatigue": ["That sounds exhausting. Have you had time to rest?", "Sounds like you could use a break."], "fear": ["What scares you most about that?", "Would you like to talk about what scares you?"], "hope": ["What are you hoping will happen?"], "uncertainty": ["What feels unclear to you?"], "regret": ["What would you have wanted to happen differently?"]}[emotion]
            add(prompts, "context", 1, 1)
            if recalled and recalled[2] >= .5: add([f"Is that connected to {TOPIC_LABELS[recalled[0]]} you mentioned earlier?"], "memory", .8, 1, recalled[1]/(1+recalled[1]))
            return items
        if fact and intent not in {"request", "question", "search"}:
            response = f"Nice to meet you, {fact[1]}." if fact[0] == "name" else "Thanks for telling me."
            add([response], "pattern", 1, 1)
        if self.history and sum(h["user"].lower() == text.lower() for h in self.history) >= 2:
            add(["You've mentioned that a few times. Is there more you'd like to say?", "I hear you. We can stay on that topic."], "repeat", 1, 1)
            return items
        if topic and intent not in {"decision", "wish", "experience", "meeting", "concern", "uncertainty", "short_positive", "short_negative"}:
            strong = intent in {"request", "search", "desire", "question", "preference", "unknown"}
            prompts = TOPIC_PROMPTS[topic]
            if intent == "request" and topic == "travel" and words(text) & {"recommend", "suggest"}:
                prompts = ["I don't have a list of destinations, but we can narrow down your options by budget and interests.", "I can't recommend specific cities; what matters most about your travel destination?"]
            add(prompts, "context", 1 if strong else .5, 1)
            templates = [] if strong and intent != "preference" else templates
        add([r.format(x=x) for r in templates], "pattern", 1, 1)
        if recalled and intent in {"feeling", "concern", "problem"} and not topics:
            topic, r, c = recalled
            label = TOPIC_LABELS[topic]
            p = 1 if templates and intent in {"feeling", "state", "concern", "problem"} else .5
            add([f"Could it be connected to our earlier discussion of {label}?", f"You brought up {label} earlier."], "memory", p, c, r / (1 + r))
        add(FALLBACK, "fallback", 0, .5)
        return items
    def select_response(self, candidates):
        recent = {h["base"] for h in list(self.history)[-3:]}
        a, b, g, d = WEIGHTS
        scored = [(a*p + b*c + g*m - d*(r in recent), r, source) for r, source, p, c, m in candidates]
        self.last_scores = sorted(scored, key=lambda x: x[0], reverse=True)
        eligible = [s for s in scored if s[2] != "fallback"] or scored
        if len(self.history) >= 2 and all(h["base"].endswith("?") for h in list(self.history)[-2:]):
            eligible = [s for s in eligible if not s[1].endswith("?") and s[0] >= max(v[0] for v in scored)-EPSILON] or eligible
        best = max(s[0] for s in eligible)
        near = [s for s in eligible if s[0] >= best - EPSILON - 1e-12]
        fresh = [s for s in near if s[1] not in recent]
        return self.rng.choice(fresh or near)[1:]
    def humanize(self, response, source, emotion, fact):
        safe = emotion == "neutral" and not fact and source not in {"fact", "memory", "direct", "repair"}
        if safe and not response.lower().startswith(("i see", "well", "hmm")) and self.rng.random() < .15:
            response = self.rng.choice(["Hmm... ", "Well... ", "I see. "]) + response
        if safe and self.typos and self.rng.random() < .02:
            m = re.search(r"\b(?:interesting|really|about|maybe|think)\b", response, re.I)
            if m and len(m[0]) > 3:
                i = m.start() + 1
                response = response[:i] + response[i+1] + response[i] + response[i+2:]
        return response
    def respond(self, message):
        text = preprocess(message)
        if not text:
            return "Could you send a message?"
        self.turn += 1
        data = analyze(text)
        topics, emotion, fact, _, _, _, _ = data
        recalled = self.retrieve_memory(text, topics) if self.use_memory else None
        base, source = self.select_response(self.generate_candidates(text, data, recalled))
        response = self.humanize(base, source, emotion if data[4] not in {"concern", "problem", "greeting", "thanks", "repair", "request", "question"} else "sensitive", fact)
        if self.use_memory: self.update_memory(topics, emotion, fact)
        self.history.append({"user": text, "bot": response, "base": base, "topics": topics or ([recalled[0]] if recalled else [])})
        if self.delay: time.sleep(min(8, .5 + len(text)/30 + len(response)/15 + self.rng.uniform(0, .8)))
        return response
TOPIC_LABELS = {"relationships": "your relationships", "university": "your studies", "family": "your family", "friends": "your friends",
                "work": "work", "music": "music", "hobbies": "your hobbies", "travel": "your trip", "shopping": "shopping", "food": "food", "technology": "technology"}
TOPIC_PROMPTS = {"relationships": ["How do you feel about that relationship?", "What has been happening between you two?", "Relationships can bring up a lot of feelings."],     "travel": ["What kind of destination would suit you best?", "Would you prefer a city break or somewhere relaxing?", "It sounds like you're planning a trip. Budget and interests can help narrow it down."],
    "shopping": ["What sort of shops or places appeal to you most?", "Do you prefer modern shopping centers or smaller boutiques?", "So shopping matters to you; tell me more about the atmosphere you want."],
    "university": ["What's been happening with your studies?", "Tell me more about what you're working on."],
    "family": ["How have things been with your family?", "Tell me more about your family."],
    "friends": ["How are things with your friends?", "Tell me a little more about that friendship."],
    "work": ["What would you like to change about work?", "Tell me a bit about your work."],
    "music": ["What sort of music do you enjoy?", "Tell me more about your musical interests."],
    "hobbies": ["What do you enjoy doing in your spare time?", "Tell me more about that hobby."],
    "food": ["What kinds of food do you enjoy?", "Tell me more about what you had in mind."],
    "technology": ["What are you trying to build or understand?", "Tell me more about what you're working on."]}
def main():
    bot = Mimic()
    print("Hello! What's on your mind? (Type /quit to end.)")
    try:
        while (message := input("You: ")).strip().lower() not in {"/quit", "/exit"}:
            print("Partner:", bot.respond(message))
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        bot.reset()
        print("\nThanks for chatting.")
if __name__ == "__main__":
    main()
