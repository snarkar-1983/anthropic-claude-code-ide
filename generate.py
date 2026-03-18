#!/usr/bin/env python3
"""LinkedIn Post Generator powered by Claude API."""

import anthropic
import json
import random
import argparse
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Topics
# ---------------------------------------------------------------------------

TOPICS = [
    ("ai_ml_trends",      "AI/ML Trends",              "The latest breakthroughs in artificial intelligence and machine learning"),
    ("generative_ai",     "Generative AI",             "LLMs, AI agents, copilots, and the future of content creation"),
    ("ai_business",       "AI in Business",            "Real-world AI use cases transforming industries and creating competitive advantages"),
    ("startups",          "Startups & Innovation",     "Building the next generation of tech companies and products"),
    ("ai_productivity",   "AI Productivity",           "Using AI tools to work smarter, automate repetitive work, and do more"),
    ("tech_trends",       "Tech Trends",               "SaaS, automation, no-code tools, and the future of software"),
    ("career_growth",     "Career Growth in Tech",     "Navigating and advancing your career in the tech industry"),
    ("lessons_learned",   "Lessons Learned",           "Personal insights and hard-won wisdom from working in tech"),
    ("future_of_work",    "Future of Work",            "How AI and technology are reshaping where, how, and why we work"),
    ("data_engineering",  "Data Science & Engineering","Data pipelines, analytics, and turning data into decisions"),
]

# ---------------------------------------------------------------------------
# Tones
# ---------------------------------------------------------------------------

TONES = {
    "thought_leadership": "Authoritative and forward-thinking — share bold predictions and industry insights that challenge conventional wisdom",
    "storytelling":       "Narrative-driven and personal — open with a scene or moment, then unpack the lesson learned",
    "educational":        "Clear and structured — teach one actionable concept the reader can apply immediately",
}

# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

HISTORY_FILE = Path(__file__).parent / "post_history.json"


def load_history() -> list[dict]:
    if HISTORY_FILE.exists():
        with open(HISTORY_FILE) as f:
            return json.load(f)
    return []


def save_to_history(post: str, topic_name: str, tone_key: str) -> None:
    history = load_history()
    history.append({
        "timestamp": datetime.now().isoformat(),
        "topic":     topic_name,
        "tone":      tone_key,
        "post":      post,
    })
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)


def recent_topic_names(n: int = 3) -> list[str]:
    return [h["topic"] for h in load_history()[-n:]]


# ---------------------------------------------------------------------------
# Prompt construction
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
You are a LinkedIn content strategist who writes for senior tech professionals and founders.

Your posts always:
- Open with a single-line hook: a bold claim, surprising stat, or provocative question
- Flow through 3–5 short paragraphs OR a clean bullet list (never both in one post)
- Land one clear, memorable takeaway the reader will remember tomorrow
- End with an optional call-to-action (a question inviting replies works well)
- Stay between 150–300 words — the sweet spot for LinkedIn engagement
- Close with 3–5 relevant hashtags on their own line

Hard rules:
- No emojis at the start of every bullet
- No hollow phrases: "In today's fast-paced world", "Let's unpack this", "Game-changer"
- No corporate jargon or motivational fluff
- No more than 5 hashtags
- Write like a smart human, not a content bot\
"""


def build_user_prompt(
    topic_name: str,
    topic_description: str,
    tone_key: str,
    tone_description: str,
    avoid: list[str],
    anecdote: str,
    variation_hint: str,
) -> str:
    lines = [
        f"Write a LinkedIn post about: {topic_name}",
        f"Topic context: {topic_description}",
        f"Tone: {tone_key.replace('_', ' ').title()} — {tone_description}",
    ]
    if avoid:
        lines.append(f"\nAvoid themes overlapping too much with these recent posts: {', '.join(avoid)}")
    if anecdote:
        lines.append(f"\nWeave in this personal angle or anecdote: {anecdote}")
    if variation_hint:
        lines.append(f"\n{variation_hint}")
    lines.append("\nOutput ONLY the post text. No preamble, no explanation, no surrounding quotes.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def generate(
    topic_key:  str | None = None,
    tone_key:   str | None = None,
    anecdote:   str = "",
    variations: int = 1,
) -> tuple[list[str], str, str]:
    """Return (posts, topic_name, tone_key)."""

    # Resolve topic
    if topic_key:
        match = next((t for t in TOPICS if t[0] == topic_key), None)
        if not match:
            raise ValueError(
                f"Unknown topic '{topic_key}'. Valid keys: {[t[0] for t in TOPICS]}"
            )
        topic = match
    else:
        recent = recent_topic_names()
        pool = [t for t in TOPICS if t[1] not in recent] or TOPICS
        topic = random.choice(pool)

    # Resolve tone
    if tone_key:
        if tone_key not in TONES:
            raise ValueError(
                f"Unknown tone '{tone_key}'. Valid keys: {list(TONES.keys())}"
            )
    else:
        tone_key = random.choice(list(TONES.keys()))

    tone_description = TONES[tone_key]
    avoid = recent_topic_names(3) if not topic_key else []
    client = anthropic.Anthropic()
    posts: list[str] = []

    for i in range(variations):
        hint = (
            f"This is variation #{i+1} of {variations}. "
            "Make the angle and structure distinctly different from the other variations."
        ) if variations > 1 else ""

        prompt = build_user_prompt(
            topic[1], topic[2], tone_key, tone_description, avoid, anecdote, hint
        )

        with client.messages.stream(
            model="claude-opus-4-6",
            max_tokens=1024,
            thinking={"type": "adaptive"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            message = stream.get_final_message()

        text = next(b.text for b in message.content if b.type == "text")
        posts.append(text.strip())

    # Persist first post to history (avoid repetition on future runs)
    save_to_history(posts[0], topic[1], tone_key)
    return posts, topic[1], tone_key


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def print_topics() -> None:
    print("\nAvailable topics:")
    for key, name, desc in TOPICS:
        print(f"  {key:<22}  {name}")
        print(f"  {'':22}  {desc}\n")


def print_tones() -> None:
    print("\nAvailable tones:")
    for key, desc in TONES.items():
        print(f"  {key:<22}  {desc}\n")


def print_history() -> None:
    history = load_history()
    if not history:
        print("No posts saved yet.")
        return
    print("\nLast 10 generated posts:")
    for h in history[-10:]:
        ts = h["timestamp"][:10]
        print(f"  [{ts}]  {h['topic']:30}  ({h['tone']})")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="generate",
        description="Generate ready-to-post LinkedIn content with Claude",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python generate.py\n"
            "  python generate.py --topic generative_ai --tone storytelling\n"
            "  python generate.py -n 3 --anecdote 'I almost quit after my first failed demo'\n"
            "  python generate.py --list-topics\n"
        ),
    )
    parser.add_argument("--topic",       "-t", metavar="KEY",  help="Topic key (random if omitted)")
    parser.add_argument("--tone",               metavar="KEY",  help="Tone key (random if omitted)")
    parser.add_argument("--anecdote",    "-a", metavar="TEXT", help="Personal angle or story to weave in")
    parser.add_argument("--variations",  "-n", metavar="N",    type=int, default=1, choices=[1, 2, 3],
                        help="Number of different variations to generate (1–3, default 1)")
    parser.add_argument("--list-topics",  action="store_true", help="Show all topics and exit")
    parser.add_argument("--list-tones",   action="store_true", help="Show all tone styles and exit")
    parser.add_argument("--history",      action="store_true", help="Show recent post history and exit")
    args = parser.parse_args()

    if args.list_topics:
        print_topics()
        return
    if args.list_tones:
        print_tones()
        return
    if args.history:
        print_history()
        return

    try:
        posts, topic_name, tone_key = generate(
            topic_key=args.topic,
            tone_key=args.tone,
            anecdote=args.anecdote or "",
            variations=args.variations,
        )
    except ValueError as exc:
        print(f"Error: {exc}")
        return

    sep = "=" * 62

    if args.variations == 1:
        print()
        print(posts[0])
    else:
        tone_label = tone_key.replace("_", " ").title()
        for i, post in enumerate(posts, 1):
            print(f"\n{sep}")
            print(f"  VARIATION {i}  ·  {topic_name}  ·  {tone_label}")
            print(sep)
            print()
            print(post)
        print()


if __name__ == "__main__":
    main()
