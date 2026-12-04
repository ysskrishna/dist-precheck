# Launch kit: dist-precheck 0.2.0 (drafts only; nothing posted)

## Where
1. New repo github.com/ysskrishna/dist-precheck + GitHub Marketplace listing (same flow as changelog-release-action, 18 Nov).
2. PyPI `dist-precheck` (free and allowed by its own name check, re-checked 22 Nov).
3. discuss.python.org → Packaging category: the post below (you post it, if you want).
4. Listings (awesome-python packaging sections, etc.) → Distribution Scout (project: dist-precheck).

## 3-sentence pitch
A free `/simple/<name>/` page doesn't mean PyPI will let you register the name: it also refuses stdlib module names and anything "too similar to an existing project", and you only find out with a `400` at upload time. dist-precheck runs Warehouse's own rules locally (the same ultranormalize comparison against all 947k projects, plus the stdlib list) and checks your built wheel and sdist for the archive problems PyPI started rejecting this month. It caught 25 of 25 names PyPI really refused in Oct–Dec (five of them reported on 1–4 Dec, e.g. promptdeck vs prompt-deck and video-digest vs videodigest) and raised 0 false alarms on the 40 newest accepted projects, and it suggests free names that pass the same rule.

## Discuss draft (Packaging category)
Title: A pre-upload check for "too similar to an existing project" (and the Nov 2026 archive rules)
Body: I kept seeing release PRs titled "rename the PyPI distribution to …-py" after a 400 at upload (RedStar → py-wsgi-redstar, agentframe → agentframe-py, puremath → puremaths, all in November). The name was 404 on /simple/ every time; it failed Warehouse's ultranormalize check against red-star, agent-frame and pure-math. I wrote a small stdlib-only CLI/Action that applies the same rules before upload: `pipx run dist-precheck name <name>`, and on `dist/*` it also checks the archive rules from the 18 Nov blog post. On 25 names PyPI refused it flags all 25 (incl. promptdeck, video-digest and exi from this week); on the 40 newest accepted projects it flags none. Feedback welcome, especially on rules I've missed (I can't see admin-prohibited names or pending publisher names). https://github.com/ysskrishna/dist-precheck

## X post draft
PyPI said "too similar to an existing project" to RedStar (red-star exists), puremath (pure-math) and agentframe (agent-frame) in November, and all three were 404 on /simple/. dist-precheck runs PyPI's own name rule locally before you upload: pipx run dist-precheck name <name>. 25/25 real refusals caught, 0/40 false alarms, and it suggests a free name.

## Reply draft (optional, 22 Nov): Masooma-Ali/TokenCut#22 is a merged PR, so no reply there. No open thread asks for this today; the Discuss post is the launch.
