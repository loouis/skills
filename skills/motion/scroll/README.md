# Scroll Skills

Skills for sections that move with the scroll: a pinned stage you scroll through, with everything on it placed from the scroll position on every frame rather than on a timer.

<!-- skills:start -->
| Skill | Use it for |
| --- | --- |
| [Scroll Card Stack](scroll-card-stack) | Pinned stack of cards with words that move and fade with the scroll |
<!-- skills:end -->

## Use a skill

Copy the complete skill folder into your agent's skills directory, or run `python3 install.py` from the repo root for Claude Code. Then describe the section and give the agent the items:

```text
Use $scroll-card-stack to show our six services as a stack of cards that changes as you scroll, with each name and line beside the card.
```

In Claude Code you can also just describe it ("a sticky section where cards stack up as you scroll and the text changes with them") or type `/scroll-card-stack`.
