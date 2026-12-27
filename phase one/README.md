# MIMIC — Memory-Integrated Rule-Based Chatbot

**MINDLAB — Module 1: What Is Intelligence?**

| Project information | Details |
|---|---|
| Student | Sara Fereshteh Hekmat |
| University | Shiraz University |
| Department | Mathematics & Computer Science |
| Course | Artificial Intelligence |
| Instructor | Dr. Alireza Kazemi |
| Term | Fall 2026 |
| Project type | Individual project |

## 1. Quick start

Requires Python 3.11 or later. No external packages, language models, internet connection or API keys are needed.

Save the supplied chatbot source as `mimic.py`, then run:

```bash
python mimic.py
```

Enter English messages at the `You:` prompt. Type `/quit` or `/exit` to finish. Session memory is cleared on exit.

For reproducible programmatic testing, with artificial delays and typos disabled:

```python
from mimic import Mimic

bot = Mimic(seed=42, delay=False, typos=False)
print(bot.respond("I live in Shiraz"))
print(bot.respond("Where do I live?"))
```

`mimic` is the local source file, not an external library.

## 2. Overview and architecture

MIMIC is an English-language ELIZA-style chatbot that investigates how symbolic rules, explicit memory and response-ranking heuristics can imitate conversational behavior without semantic language understanding or a trained model.

```text
User message
    ↓
Normalization and lexical / structural analysis
    ↓
Topic, emotion, intent and personal-fact detection
    ↓
Retrieval of earlier context
    ↓
Candidate generation and weighted response selection
    ↓
Humanization → Memory update → Optional delay → Reply
```

The implementation combines regular expressions, variable-slot extraction, pronoun reflection, topic-specific prompts, personal-fact recall, exponential memory decay, repetition control and randomized selection among near-best responses.

## 3. Input analysis

Whitespace and apostrophes are normalized; trailing punctuation is removed for matching. Structural rules use case-insensitive regular expressions, such as `r"i feel (.+)"`, which capture arbitrary text after a known sentence structure. Captured text can be reflected (e.g., `my` becomes `your`) and inserted into response templates. Repair, romance and request rules receive priority over general rules.

The lexical layer detects 11 predefined topics and nine emotion categories. Approximate spelling matching uses `difflib.get_close_matches` for unknown tokens of at least six characters, with cutoff 0.86; a suggestion is added only when exactly one match is returned. Original captured text is preserved. Simple negation patterns suppress emotion detection in some cases. These techniques reduce dependence on exact sentence matching but do not eliminate reliance on predefined vocabulary and rules.

## 4. Memory architecture and mathematical model

| Memory | Contents |
|---|---|
| Recent dialogue | Last five exchanges, including original and displayed replies, base replies and topic labels |
| Personal facts | Name, field of study, location and interest; new recognized values overwrite old ones |
| Topic memory | Mention frequency, last explicit mention turn and most recent non-neutral emotion |

Topic retrieval occurs before the current turn updates memory. For topic $i$ at turn $t$, define frequency $f_i$, last mention turn $\tau_i$, and age $\Delta_i=t-\tau_i$. The retrieval score is

$$
R_i(t)=f_i e^{-\lambda(t-\tau_i)}C_i(t),\qquad \lambda=0.20.
$$

The context compatibility $C_i(t)$ is assigned as follows:

- **1.0:** the topic is explicitly detected in the current message.
- **0.5:** no explicit topic is detected, but a related word is present, or a reference word (`it`, `that`, `them`) connects to the immediately preceding history entry's topic.
- **0:** otherwise.

The highest-scoring topic is retrieved only if its score is at least $\theta=0.30$. Decay affects retrieval strength, not the stored frequency or existence of a record. A later mention can reactivate a topic. The stored emotion is not a separate numerical retrieval feature.

For fixed frequency and compatibility, the exponential half-life is

$$
t_{1/2}=\frac{\ln 2}{\lambda}\approx3.47\text{ turns}.
$$

The memory contribution to a response is normalized using

$$
M_i=\frac{R_i}{1+R_i}.
$$

This maps nonnegative recall scores into $[0,1)$ and prevents large frequencies from dominating the response score. Explicitly recalled personal facts receive a fixed memory feature of 1; a special relationship-context response receives 0.5.

**Example:** For four earlier mentions, an age of two turns and indirect compatibility of 0.5:

$$
R=4e^{-0.2(2)}(0.5)\approx1.3406,\qquad M\approx0.5728.
$$

The score exceeds the recall threshold. These parameters are manually chosen heuristics, not learned or fitted cognitive parameters.

## 5. Response generation and selection

Candidates come from structural templates, topic and emotion prompts, remembered facts and topics, clarification, repetition handling and fallback replies. Some intents use special branches; recent-topic continuity can also operate independently of exponential retrieval.

For candidate $j$:

$$
S_j=0.40P_j+0.35C_j+0.25M_j-0.20D_j.
$$

| Symbol | Meaning |
|---|---|
| $P_j$ | Manually assigned pattern/source importance |
| $C_j$ | Contextual support |
| $M_j$ | Memory support |
| $D_j$ | 1 if the base reply occurs among the last three base replies; 0 otherwise |

For $P=C=1$, $M=0.5728$ and $D=0$, the score is 0.8932; repetition reduces it to 0.6932. Scores are heuristic rankings, not probabilities.

Fallbacks are excluded when non-fallback candidates exist. After two consecutive questions, a sufficiently competitive non-question response is preferred when available. The near-best set is

$$
\mathcal{N}=\{j:S_j\ge S_{\max}-\varepsilon\},\qquad \varepsilon=0.05.
$$

The maximum is taken over eligible candidates. Fresh base replies are preferred within this set, and one remaining candidate is chosen uniformly at random.

## 6. Human-like behavior and implementation

- Follow-up questions, acknowledgments and clarification after misunderstandings.
- Conditional filler phrases (`Hmm...`, `Well...`, `I see.`) with attempt probability 0.15.
- Conditional simulated typos with attempt probability 0.02, by swapping adjacent characters in selected words. The actual rate can be lower.
- Humanization is restricted for sensitive intents, emotional responses and important factual or memory replies.
- Simulated response delay, in seconds:

$$
d=\min\left(8,\ 0.5+\frac{|u|}{30}+\frac{|r|}{15}+U\right),\qquad U\sim\mathrm{Uniform}(0,0.8).
$$

Here $|u|$ and $|r|$ are normalized input and displayed reply lengths in characters. For lengths 30 and 45 and jitter 0.4, the delay is 4.9 seconds.

The source uses only `re`, `math`, `random`, `time`, `difflib` and `collections`. It contains 224 physical lines, slightly above the handbook's approximate 100–200-line target. The constructor supports `seed`, `delay`, `typos` and `memory`. Disabling memory disables topic/fact storage and retrieval but retains recent history for repetition and question checks. Diagnostic attributes `last_retrieval` and `last_scores` expose rankings.

For $T$ stored topics and $N$ response candidates, ranking costs approximately $O(T\log T)$ and $O(N\log N)$ respectively, apart from text matching and candidate construction. Regular-expression and fuzzy-matching costs depend on input and vocabulary size. History is bounded to five exchanges; topic and fact categories are fixed, although stored text lengths vary.

## 7. Evaluation

### 7.1 Scripted dialogue tests

The automated test suite contains 100 messages across ten dialogue sessions, covering travel, relationships, university, family, work, music, friends, food, technology and mixed topics. It uses seed 42 with delays and typos disabled. The recorded transcript was checked against a repeated execution during the earlier documentation review.

Selected observed examples:

| User message | Recorded reply |
|---|---|
| Where do I live? (after stating Iran) | You said you live in Iran. |
| What do I study? (after correcting mathematics to physics) | You told me you study physics. |
| I met someone yesterday (after discussing love) | Is this the person you mentioned earlier? |
| He never calls me | Hmm... I'm not quite sure what you mean. Could you rephrase that? |

These tests demonstrate particular behaviors and failures, not a measured general conversational accuracy or a comparison against baseline ELIZA.

### 7.2 Human blind test

The Module 1 protocol calls for at least six external participants, each chatting for three minutes with either the chatbot or a concealed human partner before guessing the partner's identity. The reported experiment involved six participants, three in each condition. The following anonymous labels are assigned for presentation; they do not imply chronological order. Individual durations and assignment procedure were not supplied. The student reported a shared cue for chatbot recognition; individual explanations for the human condition were not recorded.

| Participant | Actual partner | Guess | Correct? | Observed cue or possible explanation |
|---|---|---|---|---|
| P01 | MIMIC | Chatbot | Yes | Recurring generic clarification replies (shared reported cue) |
| P02 | MIMIC | Chatbot | Yes | Recurring generic clarification replies (shared reported cue) |
| P03 | MIMIC | Chatbot | Yes | Recurring generic clarification replies (shared reported cue) |
| P04 | Human | Chatbot | No | Short, structured replies (hypothesis) |
| P05 | Human | Human | Yes | Natural, topic-appropriate reactions (hypothesis) |
| P06 | Human | Human | Yes | Better contextual continuity (hypothesis) |

The explanations in the human condition are illustrative hypotheses, not recorded participant testimony. The chatbot cue was reported collectively, not separately for each participant.

**Confusion matrix** (rows: actual partner; columns: guessed partner):

| Actual / Predicted | Chatbot | Human | Total |
|---|---:|---:|---:|
| Chatbot | 3 | 0 | 3 |
| Human | 1 | 2 | 3 |
| Total | 4 | 2 | 6 |

| Metric | Calculation | Result |
|---|---|---:|
| Chatbot recognition rate | 3/3 | 100% |
| Human recognition rate | 2/3 | 66.7% |
| Chatbot mistaken for human | 0/3 | 0% |
| Human mistaken for chatbot | 1/3 | 33.3% |
| Overall identification accuracy | 5/6 | 83.3% |

### 7.3 Interpretation

All three chatbot participants correctly recognized MIMIC. Thus, none was fooled into believing the chatbot was human. One of the three human participants incorrectly identified the human partner as a chatbot. This illustrates that conversational identity judgments can be imperfect even for real humans.

The reported reason for recognizing MIMIC was the recurrence of generic clarification responses as conversations continued, particularly “I may be missing something. Could you clarify?” This exposed the limitations of its rule-based dialogue engine. Scripted tests also reveal weak pronoun resolution and failures to follow implied meaning. Short, structured replies could explain the human misclassification, while natural reactions and contextual continuity could explain correct human identification; these explanations remain unverified. With only six participants, the findings are descriptive and cannot establish population-level performance or the independent effect of memory, pauses or other design features.

## 8. Limitations and conclusion

MIMIC has no semantic understanding, general factual knowledge, trained language model or autonomous skill acquisition. Its topic and emotion recognition is vocabulary-dependent, its reference handling is limited, and personal-fact extraction can misinterpret complex statements. It can remember information without understanding it. The mathematical scores are transparent design heuristics rather than learned estimates.

The blind-test results show that these mechanisms did not make MIMIC indistinguishable from a human in the reported experiment. They nevertheless provide a concrete demonstration of the distinction between symbolic conversational behavior and genuine understanding, central to the MINDLAB assignment.

The runtime meets the no-language-model and no-AI-library constraints. The separate course requirement for students' own rules and code must also be respected: AI assistance should be documented accurately in `AI_LOG.md`, and the student should verify and independently understand the implementation. The README does not replace the other Module 1 deliverables.

## 9. Sources

- MINDLAB: *What Is Intelligence, and Can We Build It?*, Shiraz University, Fall 2026, course handbook, pp. 7, 19–20.
- MIMIC Python source, automated test script and recorded dialogue transcript.
- Human blind-test outcomes reported by the student (six participants).
