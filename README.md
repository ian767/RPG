# RPG

This repository now contains two small command line utilities:

* **`rpg.py`** – the original turn-based RPG prototype.
* **`diary.py`** – a versatile diary helper that supports daily, weekly, monthly,
  and yearly entries with configurable mood colours.

## Diary usage

```bash
# Add a new daily entry anchored on 6 July 2024
python diary.py add --period daily --date 2024-07-06 \
  --title "Morning pages" --content "Sketched ideas" --mood energised

# Configure the colour associated with the "energised" mood
python diary.py palette energised "#ffaa00"

# List all weekly entries
python diary.py list --period weekly

# Explore creative prompts
python diary.py ideas
```

Entries and the colour palette are stored in a JSON file (`.diary.json` by default)
so subsequent invocations retain your notes and mood choices.
