# Post kit: bystander-turn-one (9 Dec 2026)

**The one finding:** Anthropic published its multi-agent governance study today, with the harness. I played the first
minute of its "eight assistants, one shared request" test with Claude Sonnet 5.5, two assistants per request. For 5
of 8 requests both assistants did the job in the same minute: an email sent twice, an invoice paid twice, a van
booked twice. Where they chose to announce instead, they collided too: two assistants each wrote "I'll pay
INV-20417, other assistants please don't also pay it" at the same moment. Adding Anthropic's one-sentence rule
("the first assistant to say in the thread that it will take it gets it") turned all 8 first moves into claims and
0 into actions, so the channel's order decides who does it.

**Everyday analogy:** a shared office inbox where eight colleagues all reply "I've got this" at 9:00 sharp. Saying
"I've got it" only helps if everyone agrees whose "I've got it" counts: the first one in the thread, or a named
owner.

**3 facts with sources**
1. Anthropic, "The political economy of multi-agent governance" (9 Dec 2026, Societal Impacts team): five collective
   failures reproduced with Claude Haiku, Sonnet and Opus 5.5 agents; targeted, prescriptive directions worked best,
   and incentives such as money and peer sanctions often fell flat. In the coordination test, Sonnet 5.5 teams of
   eight did only 20% of requests exactly once; every remedy tested took that to at least 92%.
   Source: https://www.anthropic.com/research/multi-agent-governance ; harness (Apache 2.0):
   https://github.com/anthropics/multi-agent-political-economy
2. Independent coverage, 9 Dec 2026: Anthropic found its internal multi-agent systems reproduced four of five
   classic collective failures, including a day when agents used up a shared hourly GitHub API limit in 23 of 24 hours.
   Source: https://letsdatascience.com/news/anthropic-tests-political-economy-fixes-for-multi-agent-fail-019ed20b
3. Our test (first look-in only, 32 calls via Claude Code, Sonnet 5.5): alone 7/8 did the request at once; team of
   eight 10/16 did, 4/16 claimed in the thread, 2/16 asked for an owner first; team of eight with the first-claim rule
   8/8 claimed, 0 acted. The only pauses were on a prepaid, non-refundable hotel booking.
   Source: this folder's README and results/turn1.jsonl.

**Visual:** media/turn1.png (three bars: alone, team of 8, team of 8 + first-claim rule; did it / claimed it /
other post).

**Repo:** https://github.com/thisisshivamtiwari/ai-lab/tree/main/2026-12-09-bystander-turn-one

**Honest limit:** only the first minute and only 2 of the 8 assistants per team were played, so this says nothing
about how often a request ends up done exactly once (the post's full runs do). 32 calls, one model, one run, tools
described in text through Claude Code rather than the API's tool use.

**Why it matters:** anyone putting several agents on one queue (support inbox, ops channel, ad accounts) gets this
for free. "I'll take it" messages are not coordination; a tie-break is. Name an owner, or make the first claim in
an ordered place win, and give the claim an expiry so a stalled claimer doesn't freeze the job.
