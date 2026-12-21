# Scroll Skills

Use scroll position to reveal a section beneath the previous one or to stack cards on a pinned stage. Each effect retraces its motion when you scroll back.

<!-- skills:start -->
| Skill | Use it for |
| --- | --- |
| [Scroll Card Stack](scroll-card-stack) | Pinned stack of cards with words that move and fade with the scroll |
| [Scroll Section Reveal](scroll-section-reveal) | Reveal the next section under a moving edge as you scroll |
<!-- skills:end -->

## Use a skill

For a reveal between sections, try this prompt.

```text
Use $scroll-section-reveal to uncover the credits below the photo as I scroll. Keep my existing typography.
```

Copy the complete skill folder into your agent's skills directory, or run `python3 install.py` from the repo root for Claude Code. Then describe the section and give the agent the items:

```text
Use $scroll-card-stack to show our six services as a stack of cards that changes as you scroll, with each name and line beside the card.
```

In Claude Code you can also just describe it ("a sticky section where cards stack up as you scroll and the text changes with them") or type `/scroll-card-stack`.
