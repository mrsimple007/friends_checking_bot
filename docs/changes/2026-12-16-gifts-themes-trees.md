# Gifts, themed tests, friends' trees (2026-12-16)

## What
- **Themed tests** (`themes.py`): making a test starts with a theme: friends (the standard 15 questions), love, family or
  work and study, 15 questions each in uz/ru/en. My tests can switch between a person's own tests (newest 10).
- **Gifts** (`gifts.py`, `/gifts`): 12 gifts for 1-50 points, sent from a friend's tree. Everyone sees them in the tree's
  caption; only the recipient sees the note and the sender. Prices are in `gifts.CATALOG`. Season only.
- **Friends' trees** (`friend_trees.py`, `/friends`): trees the user has climbed, and trees of people who climbed theirs.
- Standard questions: the missing last option was added to questions 1 (en), 4 (ru), 12 and 13 (uz).

Gifts are shown in the caption, not drawn into the picture.

## Deploy
1. Run `migrations/2026-12-16_invites_letters_answers.sql` first if it has not been run.
2. Run `migrations/2026-12-16_gifts_themes.sql` BEFORE the new code starts: without it a love/family/work test fails to save
   after all 15 answers, and gifts show an error. Standard tests and trees keep working. Not yet run on any Postgres.
3. Restart the bot. On a test bot: make a love test, take it from a second account, send a gift with and without enough points.

## Rollback
Revert the code, then run the `_rollback.sql` file. It deletes all gifts (points are given back) and test themes.
