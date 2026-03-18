# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A CLI tool that generates ready-to-post LinkedIn content on AI/ML and tech topics using the Claude API (`claude-opus-4-6` with adaptive thinking + streaming).

## Setup

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_key
```

## Running the Tool

```bash
# One post, random topic & tone
python generate.py

# Specify topic and tone
python generate.py --topic generative_ai --tone storytelling

# Generate 3 variations to pick from
python generate.py -n 3

# Add a personal angle
python generate.py --anecdote "I almost quit after my first failed demo"

# Discover options
python generate.py --list-topics
python generate.py --list-tones
python generate.py --history
```

## Architecture

Single-file tool (`generate.py`) — no package structure needed.

- **Topics / Tones** — defined as module-level constants; easy to extend
- **History** — saved to `post_history.json` (auto-created); recent topics are avoided on random selection to prevent repetition
- **Generation** — `generate()` builds system + user prompts, calls `client.messages.stream()` with adaptive thinking, and extracts the `text` block from the final message
- **CLI** — `argparse` with `--topic`, `--tone`, `--anecdote`, `--variations` (`-n 1-3`), and info flags
